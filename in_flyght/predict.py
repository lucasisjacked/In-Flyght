"""Model predictions for benchmark rows.

Each row is a stimulus run and a control run on the v783 brain:

  stimulus  Shiu-style Poisson input at 150 Hz on the row's stimulated neurons.
            Rows that mix sugar neurons with bitter or Ir94e neurons use the
            sugar rate of that experiment (50, 150 or 200 Hz) plus 150 Hz.
  control   the same run without the stimulus (sugar alone for mixed rows).
  both      background input on the readout neurons (models/background.json),
            identical in the two runs, so inhibition can show up.

The answer is read from the change in the readout neurons' firing rate
(score.classify). Scoring uses 30 trials with fixed seeds.

    python3 -m in_flyght.predict v2 --side test --out v2_test.csv
"""
from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import os
import pickle
import time
from collections import OrderedDict
from pathlib import Path

import numpy as np
import pandas as pd

from .circuits import path_subcircuit, subnetwork_structure
from .data import load_rows
from .score import balanced_accuracy, classify
from .simulator import Drive, Network, load_network, run_counts
from .weights import V2, FiveKnobWeights, KnobWeights

ROOT = Path(__file__).resolve().parents[1]
MODELS = ROOT / "models"
CACHE = ROOT / "data" / "cache"
SCORE_SEEDS = tuple(5_000_000 + t for t in range(30))   # scoring: 30 trials
FIT_SEEDS = tuple(6_000_000 + t for t in range(10))     # fitting uses separate seeds
MODEL_NAMES = ("shiu", "fit5", "fit5_low", "v1", "v2")


def background_drive_params():
    c = json.load(open(MODELS / "background.json"))
    return float(c["background_rate_hz"]), float(c["w_bg_mv"])


def unit_key(stim_specs, readout):
    """Identifies a row's circuit: every stimulated neuron and the readout neurons."""
    s = tuple(sorted({i for ids, _ in stim_specs for i in ids}))
    return (s, tuple(readout))


def run_key(specs, readout, circuit, unit):
    return (tuple(sorted(specs)), tuple(readout), circuit, unit if circuit != "whole" else None)


def runs_for(rows: pd.DataFrame, circuit):
    """{exp_id: (stim run key, control run key)} and the list of all run keys.
    circuit: "whole", "L<k>", or {exp_id: circuit name}."""
    pairs, keys = {}, OrderedDict()
    for r in rows.itertuples():
        c = circuit[r.exp_id] if isinstance(circuit, dict) else circuit
        u = unit_key(r.stim, r.readout)
        ks = run_key(r.stim, r.readout, c, u)
        kc = run_key(r.ctrl, r.readout, c, u)
        pairs[r.exp_id] = (ks, kc)
        keys[ks] = None
        keys[kc] = None
    return pairs, list(keys)


def build_circuits(net: Network, units, circuit: str):
    """{unit: kept neuron indices} for subcircuit "L<k>", cached in data/cache/."""
    if circuit == "whole":
        return {}
    L = int(circuit[1:])
    path = CACHE / f"circuits_{circuit}.pkl"
    have = pickle.load(open(path, "rb")) if path.exists() else {}
    todo = [u for u in units if u not in have]
    for k, u in enumerate(todo):
        have[u] = path_subcircuit(net, net.idx(u[0]), net.idx(u[1]), L).astype(np.int32)
        if (k + 1) % 20 == 0:
            print(f"[predict] circuits {circuit}: {k + 1}/{len(todo)}", flush=True)
    if todo:
        CACHE.mkdir(parents=True, exist_ok=True)
        pickle.dump(have, open(path, "wb"))
    return {u: have[u] for u in units}


# --- worker state (inherited by fork) ----------------------------------------
_G = {}


def _init_state(weight_class, units_by_circuit: dict):
    if "net" not in _G:
        _G["net"] = load_network("783")
        _G["struct"] = {}
    if type(_G.get("wm")) is not weight_class:
        _G["wm"] = weight_class(_G["net"])
        _G["wcache"] = OrderedDict()
    for circuit, units in units_by_circuit.items():
        keep = build_circuits(_G["net"], units, circuit)
        for u, k in keep.items():
            if (circuit, u) not in _G["struct"]:
                _G["struct"][(circuit, u)] = subnetwork_structure(_G["net"], k)
    _G["bg"] = background_drive_params()


def _weights(theta):
    c = _G["wcache"]
    if theta in c:
        c.move_to_end(theta)
        return c[theta]
    w = _G["net"].weight if theta is None else _G["wm"].weights(dict(theta))
    c[theta] = w
    while len(c) > 2:
        c.popitem(last=False)
    return w


def _network(theta, circuit, unit):
    base = _G["net"]
    w = _weights(theta)
    if circuit == "whole":
        return Network(base.version, base.n, base.root_ids, base.indptr, base.indices, w, base.index_of)
    keep, indptr, indices, edges = _G["struct"][(circuit, unit)]
    root_ids = base.root_ids[keep]
    return Network(base.version, keep.size, root_ids, indptr, indices, w[edges],
                   {int(r): i for i, r in enumerate(root_ids)})


def _task(args):
    key, theta, seeds, max_active = args
    specs, readout, circuit, unit = key
    t0 = time.time()
    net = _network(theta, circuit, unit)
    rate, kick = _G["bg"]
    drives = [Drive.stimulus(ids, hz) for ids, hz in specs] + [Drive.background(readout, rate, kick)]
    counts, n_active, aborted = run_counts(net, drives, list(seeds), list(readout), max_active=max_active)
    return key, theta, counts.mean(axis=1).astype(float), n_active, aborted, time.time() - t0


def _row_record(exp_id, stim_result, ctrl_result):
    rs, na_s, ab_s = stim_result
    rc, na_c, ab_c = ctrl_result
    return {"exp_id": exp_id, "stim_hz": rs, "ctrl_hz": rc, "delta_hz": rs - rc,
            "n_active_max": int(max(na_s.max(), na_c.max())), "aborted": bool(ab_s.any() or ab_c.any())}


class _Pool:
    def _start(self, rows, circuit, workers, weight_class):
        self.rows = rows.reset_index(drop=True)
        self.circuit = circuit
        self.pairs, self.keys = runs_for(self.rows, circuit)
        units = {}
        for k in self.keys:
            if k[3] is not None:
                units.setdefault(k[2], set()).add(k[3])
        _init_state(weight_class, {c: sorted(u) for c, u in units.items()})   # in the parent, before forking
        self.cost = {}
        self.pool = mp.get_context("fork").Pool(workers) if workers > 1 else None

    def _map(self, tasks):
        return self.pool.imap_unordered(_task, tasks) if self.pool else map(_task, tasks)

    def close(self):
        if self.pool:
            self.pool.close()
            self.pool.join()

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()


class Predictor(_Pool):
    """Runs rows with Shiu's weights or the five-knob weights. One instance per fit."""

    def __init__(self, rows: pd.DataFrame, circuit="whole", workers: int = 4):
        self._start(rows, circuit, workers, FiveKnobWeights)

    def run(self, thetas, seeds, max_active=None):
        """thetas: list of sorted (knob, value) tuples, or None for Shiu. max_active:
        None, one limit, or {run key: limit}. Returns one DataFrame per theta."""
        lim = (lambda k: max_active.get(k)) if isinstance(max_active, dict) else (lambda k: max_active)
        tasks = [(k, th, tuple(seeds), lim(k)) for th in thetas for k in self.keys]
        order = sorted(range(len(tasks)), key=lambda i: (thetas.index(tasks[i][1]), -self.cost.get(tasks[i][0], 1e9)))
        res = {}
        for key, th, rates, n_active, aborted, sec in self._map([tasks[i] for i in order]):
            res[(key, th)] = (rates, n_active, aborted)
            self.cost[key] = sec
        self.last_active = {(k, th): int(v[1].max()) for (k, th), v in res.items()}
        return [pd.DataFrame([_row_record(r.exp_id, res[(self.pairs[r.exp_id][0], th)], res[(self.pairs[r.exp_id][1], th)])
                              for r in self.rows.itertuples()]) for th in thetas]


# --- v1 and v2: weight knobs plus stimulus strength per method -----------------
_FACTOR_OF = {"opto_imaging": "f_opto_imaging", "opto_behavior": "f_opto_behavior", "taste": "f_taste",
              "other": "f_other", "fixed": None}


def method_class(method: str, source: str = "first", calibration: bool = False) -> str:
    """Which stimulus-rate factor applies to a row."""
    m = str(method).lower()
    if calibration:
        return "fixed"
    if source == "round2":
        drive = m.split(";")[0]
        if any(t in drive for t in ("optogenetic", "chrimson", "chr2", "p2x2", "trpa1")):
            return "opto_imaging"
        return "other"
    if m.startswith("taste stimulation"):
        return "taste"
    if "behavior" in m and "imaging" not in m:
        return "opto_behavior"
    return "opto_imaging"


def split_theta(theta: dict):
    """(weight key for the workers, stimulus factors). The weight key is None when
    every weight knob is at Shiu's value, which keeps the exact Shiu weights."""
    th = {**V2.default, **theta}
    w = tuple(sorted((k, float(th[k])) for k in V2.names if th[k] != V2.default[k]))
    return (w if w else None), {k: float(th[k]) for k in V2.method_names}


def scaled_specs(stim, interaction: bool, factor: float):
    if factor == 1.0:
        return stim
    if interaction:     # the sugar rate stays, only the second set is scaled
        return (stim[0],) + tuple((ids, hz * factor) for ids, hz in stim[1:])
    return tuple((ids, hz * factor) for ids, hz in stim)


class KnobPredictor(_Pool):
    """Runs rows with v1 or v2 knobs. One instance per fit."""

    def __init__(self, rows: pd.DataFrame, circuit="whole", workers: int = 4):
        self._start(rows, circuit, workers, KnobWeights)
        self.cls = {r.exp_id: method_class(r.method, r.source, bool(r.calibration)) for r in self.rows.itertuples()}

    def row_keys(self, factors: dict):
        out = {}
        for r in self.rows.itertuples():
            c = self.circuit[r.exp_id] if isinstance(self.circuit, dict) else self.circuit
            u = unit_key(r.stim, r.readout)
            fk = _FACTOR_OF[self.cls[r.exp_id]]
            f = 1.0 if fk is None else factors[fk]
            ks = run_key(scaled_specs(r.stim, bool(r.interaction), f), r.readout, c, u)
            kc = run_key(r.ctrl, r.readout, c, u)
            out[r.exp_id] = (ks, kc)
        return out

    def nominal_limits(self, limits_by_repr: dict) -> dict:
        """{exp_id: active-neuron limit} from the per-run limits stored at the unscaled keys."""
        return {e: max(int(limits_by_repr[repr(ks)]), int(limits_by_repr[repr(kc)]))
                for e, (ks, kc) in self.pairs.items()}

    def run(self, thetas: list, seeds, limits_by_exp: dict | None = None):
        """thetas: list of dicts. Returns one DataFrame per theta."""
        parts = [split_theta(t) for t in thetas]
        seen, per_theta = {}, []
        for wkey, factors in parts:
            rk = self.row_keys(factors)
            per_theta.append(rk)
            for e, (ks, kc) in rk.items():
                lim = None if limits_by_exp is None else limits_by_exp[e]
                for k in (ks, kc):
                    t = (k, wkey)
                    if t in seen:
                        if lim is not None:
                            seen[t] = max(seen[t], lim)
                    else:
                        seen[t] = lim
        tasks = [(k, w, tuple(seeds), lim) for (k, w), lim in seen.items()]
        order = sorted(range(len(tasks)), key=lambda i: -self.cost.get(tasks[i][0], 1e9))
        res = {}
        for key, w, rates, n_active, aborted, sec in self._map([tasks[i] for i in order]):
            res[(key, w)] = (rates, n_active, aborted)
            self.cost[key] = sec
        return [pd.DataFrame([_row_record(r.exp_id, res[(rk[r.exp_id][0], wkey)], res[(rk[r.exp_id][1], wkey)])
                              for r in self.rows.itertuples()]) for (wkey, _), rk in zip(parts, per_theta)]


# --- using a fitted model -------------------------------------------------------
def load_theta(model: str):
    """The fitted knob values of a model (None for Shiu's weights)."""
    if model == "shiu":
        return None
    return json.load(open(MODELS / f"{model}.json"))["theta"]


def predict(model: str, rows: pd.DataFrame, workers: int = 4, seeds=SCORE_SEEDS) -> pd.DataFrame:
    """Whole-brain predictions of one model: per row the call (+1, 0, -1) and the rate change."""
    theta = load_theta(model)
    if model in ("v1", "v2"):
        with KnobPredictor(rows, "whole", workers) as p:
            res = p.run([theta], seeds)[0]
    else:
        key = None if theta is None else tuple(sorted(theta.items()))
        with Predictor(rows, "whole", workers) as p:
            res = p.run([key], seeds)[0]
    out = rows[["exp_id", "source", "split_group", "outcome_sign", "stim_cell_type", "readout_cell_type"]].merge(res, on="exp_id")
    cls = [classify(d) for d in out.delta_hz]
    out["pred_sign"] = [c[0] for c in cls]
    out["mean_delta_hz"] = [round(c[1], 4) for c in cls]
    out["p"] = [c[2] for c in cls]
    for c in ("stim_hz", "ctrl_hz", "delta_hz"):
        out[c] = [";".join(f"{v:g}" for v in x) for x in out[c]]
    return out


def main():
    ap = argparse.ArgumentParser(description="Run a model on the benchmark (whole brain, 30 trials per run).")
    ap.add_argument("model", choices=MODEL_NAMES)
    ap.add_argument("--side", default="test", choices=["train", "test"])
    ap.add_argument("--workers", type=int, default=os.cpu_count() or 4)
    ap.add_argument("--out", help="CSV to write")
    a = ap.parse_args()
    out = predict(a.model, load_rows(a.side), a.workers)
    path = a.out or f"{a.model}_{a.side}.csv"
    out.to_csv(path, index=False)
    print(f"{a.model} on {a.side}: balanced accuracy {balanced_accuracy(out.outcome_sign, out.pred_sign):.4f} "
          f"over {len(out)} rows; wrote {path}")


if __name__ == "__main__":
    main()
