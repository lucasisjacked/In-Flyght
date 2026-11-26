"""Phase 5: model predictions for benchmark rows.

Each usable row becomes a stimulus run and a control run on the v783 brain
(rules in results/phase5/protocol.md):

  stimulus  Shiu-style Poisson input (kicks of w_syn * f_poi = 68.75 mV, no
            refractory period) at 150 Hz on the row's stimulated neurons.
            Interaction rows have two sets: sugar GRNs at the row's sugar rate
            (150 Hz for Shiu & Sterne 2022; 50 Hz = 50 mM and 200 Hz = 1 M for
            the Shiu 2024 sucrose rows) plus the other set at 150 Hz.
  control   the same run without the stimulus; for interaction rows, sugar alone.
  both      background drive on every neuron of the row's readout type
            (results/phase5/background_calibration.json), identical trains in
            both runs (src/sim_fast.py, Drive).

Readout per trial = mean firing rate over the readout neurons; delta per trial
= stimulus - control (same trial seed). Runs that several rows share (same
drives, same circuit) are simulated once.

Circuits: "whole" (whole brain) or "L<k>" (per row, the subcircuit of neurons on
paths of <= k connections from the stimulated to the readout neurons,
src/circuits.py; the row's control runs on the same subcircuit).

Weights come from src/weights.py (theta = None means Shiu's weights).

Usage (timing only, prints no readouts):
    python3 src/predict.py --timing --side train --circuit whole --trials 2
"""
from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import pickle
import sys
import time
from collections import OrderedDict
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from sim_fast import Drive, Network, load_network, run_counts  # noqa: E402

P5 = ROOT / "results" / "phase5"
CACHE = ROOT / "data" / "cache"
SCORE_SEEDS = tuple(5_000_000 + t for t in range(30))   # scoring: 30 trials
FIT_SEEDS = tuple(6_000_000 + t for t in range(10))     # fitting: 10 trials, separate seeds
STIM_HZ = 150.0
MAX_ACTIVE = 5000


def _ids(s) -> tuple:
    return tuple(sorted(int(i) for i in str(s).split(";") if i))


def _v630_map():
    m = {}
    for p in [ROOT / "results" / "phase1" / "id_map_v630_to_v783.csv",
              ROOT / "benchmark" / "mappings" / "id_map_v630_to_v783_benchmark.csv"]:
        d = pd.read_csv(p)
        m.update(dict(zip(d.v630_id.astype("int64"), d.v783_best.astype("int64"))))
    return m


def background_drive_params():
    c = json.load(open(P5 / "background_calibration.json"))
    return float(c["background_rate_hz"]), float(c["w_bg_mv"])


def load_rows(side: str | None = None) -> pd.DataFrame:
    """Usable benchmark rows with their run specs. side: 'train', 'test' or None (both)."""
    bench = pd.read_csv(ROOT / "benchmark" / "experiments.csv")
    split = pd.read_csv(ROOT / "benchmark" / "split.csv")[["exp_id", "side", "split_group"]]
    d = bench.merge(split, on="exp_id", how="left")
    assert d.side.notna().all()
    d = d[d.usable == "yes"].copy()
    if side:
        d = d[d.side == side].copy()
    sets = json.load(open(ROOT / "results" / "phase1" / "shiu_v630_sets.json"))
    m = _v630_map()
    sugar = {m.get(int(i), int(i)) for i in sets["neu_sugar"]}
    others = {k: {m.get(int(i), int(i)) for i in sets[k]} for k in ("neu_bitter", "neu_ir94e")}
    stim, ctrl = [], []
    for r in d.itertuples():
        s = _ids(r.stim_flywire_ids)
        if r.interaction:
            sug = tuple(sorted(set(s) & sugar))
            oth = tuple(sorted(set(s) - sugar))
            assert sug and oth, r.exp_id
            assert any(set(oth) == o for o in others.values()), f"{r.exp_id}: second set is not bitter or Ir94e"
            key = r.source_key
            rate = 50.0 if "50 mM" in key else 200.0 if "1 M" in key else STIM_HZ
            assert r.group == "shiu2022" or ("50 mM" in key or "1 M" in key), r.exp_id
            stim.append(((sug, rate), (oth, STIM_HZ)))
            ctrl.append(((sug, rate),))
        else:
            stim.append(((s, STIM_HZ),))
            ctrl.append(())
    d["stim"] = stim
    d["ctrl"] = ctrl
    d["readout"] = [_ids(x) for x in d.readout_flywire_ids]
    return d.reset_index(drop=True)


def unit_key(stim_specs, readout):
    """Identifies a row's circuit: every stimulated neuron and the readout neurons."""
    s = tuple(sorted({i for ids, _ in stim_specs for i in ids}))
    return (s, tuple(readout))


def run_key(specs, readout, circuit, unit):
    return (tuple(sorted(specs)), tuple(readout), circuit, unit if circuit != "whole" else None)


def runs_for(rows: pd.DataFrame, circuit):
    """{exp_id: (stim run key, control run key)} and the list of all run keys.
    circuit: one circuit name for every row, or {exp_id: circuit name}."""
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


# --- circuits -----------------------------------------------------------------
def circuit_file(circuit):
    return CACHE / f"phase5_circuits_{circuit}.pkl"


def build_circuits(net: Network, units, circuit: str):
    """{unit: keep_idx} for subcircuit "L<k>", cached in data/cache/."""
    from circuits import path_subcircuit
    if circuit == "whole":
        return {}
    L = int(circuit[1:])
    path = circuit_file(circuit)
    have = pickle.load(open(path, "rb")) if path.exists() else {}
    todo = [u for u in units if u not in have]
    for k, u in enumerate(todo):
        S = net.idx(u[0])
        O = net.idx(u[1])
        have[u] = path_subcircuit(net, S, O, L).astype(np.int32)
        if (k + 1) % 20 == 0:
            print(f"[predict] circuits {circuit}: {k + 1}/{len(todo)}", flush=True)
    if todo:
        CACHE.mkdir(parents=True, exist_ok=True)
        pickle.dump(have, open(path, "wb"))
    return {u: have[u] for u in units}


# --- worker state (inherited by fork) ----------------------------------------
_G = {}


def _init_state(units_by_circuit: dict):
    from weights import WeightModel
    if "net" not in _G:
        _G["net"] = load_network("783")
        _G["wm"] = WeightModel(_G["net"])
        _G["struct"] = {}
    for circuit, units in units_by_circuit.items():
        if circuit == "whole":
            continue
        from circuits import subnetwork_structure
        keep = build_circuits(_G["net"], units, circuit)
        for u, k in keep.items():
            if (circuit, u) not in _G["struct"]:
                _G["struct"][(circuit, u)] = subnetwork_structure(_G["net"], k)
    _G.setdefault("wcache", OrderedDict())
    _G["bg"] = background_drive_params()


def _weights(theta):
    c = _G["wcache"]
    if theta in c:
        c.move_to_end(theta)
        return c[theta]
    from weights import SHIU
    th = dict(theta) if theta is not None else dict(SHIU)
    w = _G["net"].weight if theta is None else _G["wm"].weights(th)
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


class Predictor:
    """Runs benchmark rows. Keep one instance (one worker pool) for a whole fit."""

    def __init__(self, rows: pd.DataFrame, circuit="whole", workers: int = 4):
        """circuit: "whole", "L<k>", or {exp_id: circuit} (per-row circuits for fitting)."""
        self.rows = rows
        self.circuit = circuit
        self.pairs, self.keys = runs_for(rows, circuit)
        units = {}
        for k in self.keys:
            if k[3] is not None:
                units.setdefault(k[2], set()).add(k[3])
        _init_state({c: sorted(u) for c, u in units.items()})        # in the parent, before forking
        self.cost = {}
        self.workers = workers
        self.pool = mp.get_context("fork").Pool(workers) if workers > 1 else None

    def close(self):
        if self.pool:
            self.pool.close()
            self.pool.join()

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()

    def run(self, thetas, seeds, max_active=None):
        """thetas: list of parameter tuples (or None for Shiu). max_active: None,
        one limit for every run, or {run key: limit}. Returns one DataFrame per
        theta with per-row results."""
        lim = (lambda k: max_active.get(k)) if isinstance(max_active, dict) else (lambda k: max_active)
        tasks = [(k, th, tuple(seeds), lim(k)) for th in thetas for k in self.keys]
        # theta-major order, longest runs first within each theta (by past timing)
        order = sorted(range(len(tasks)), key=lambda i: (thetas.index(tasks[i][1]), -self.cost.get(tasks[i][0], 1e9)))
        tasks = [tasks[i] for i in order]
        it = self.pool.imap_unordered(_task, tasks) if self.pool else map(_task, tasks)
        res = {}
        for key, th, rates, n_active, aborted, sec in it:
            res[(key, th)] = (rates, n_active, aborted)
            self.cost[key] = sec
        self.last_active = {(k, th): int(v[1].max()) for (k, th), v in res.items()}
        out = []
        for th in thetas:
            recs = []
            for r in self.rows.itertuples():
                ks, kc = self.pairs[r.exp_id]
                rs, na_s, ab_s = res[(ks, th)]
                rc, na_c, ab_c = res[(kc, th)]
                recs.append({"exp_id": r.exp_id, "stim_hz": rs, "ctrl_hz": rc, "delta_hz": rs - rc,
                             "n_active_max": int(max(na_s.max(), na_c.max())),
                             "aborted": bool(ab_s.any() or ab_c.any())})
            out.append(pd.DataFrame(recs))
        return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--timing", action="store_true", help="time the runs; prints no readouts")
    ap.add_argument("--side", default="train")
    ap.add_argument("--circuit", default="whole")
    ap.add_argument("--trials", type=int, default=2)
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    if not a.timing:
        raise SystemExit("use src/score.py or src/fit.py; this entry point only times runs")
    rows = load_rows(a.side)
    t0 = time.time()
    with Predictor(rows, a.circuit, a.workers) as p:
        t_setup = time.time() - t0
        t0 = time.time()
        p.run([None], FIT_SEEDS[:a.trials])
        wall = time.time() - t0
        cost = pd.Series(p.cost)
    n_trials = a.trials
    print(f"[timing] {a.side} rows: {len(rows)}; runs: {len(p.keys)}; circuit {a.circuit}; setup {t_setup:.0f} s")
    print(f"[timing] {n_trials} trials per run: wall {wall:.1f} s with {a.workers} workers; "
          f"summed run time {cost.sum():.1f} s; per trial: median {cost.median() / n_trials:.2f} s, "
          f"max {cost.max() / n_trials:.2f} s")
    print(f"[timing] estimated wall time per objective evaluation at 10 trials: {wall * 10 / n_trials:.0f} s")


if __name__ == "__main__":
    main()
