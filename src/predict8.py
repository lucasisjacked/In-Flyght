"""Phase 7 version 2: predictions with the version 2 knobs (weights8 + stimulus rate per method class).

Copy of src/predict7.py with weights8, the extra stimulus class `other` (natural odor/taste, electrical
stimulation, current injection in round-2 rows) and `fixed` (calibration rows: rate not scaled).
The v1 docstring follows.


Same simulation rules as Phase 5 (results/phase5/protocol.md section 2), through
the same worker code in src/predict.py. What's new:

  * weights come from src/weights7.py (WeightModel7);
  * stimulus strength per stimulation method: the 150 Hz input rate of every
    optogenetic or taste row is multiplied by a factor, one per method class
    (f_opto_imaging, f_opto_behavior, f_taste). For two-input rows only the
    second set is scaled; the sugar rate stays at its calibrated value, and
    the control run is unchanged.

At the default theta (all knobs at Shiu's values) a run is exactly a Phase 5
run (checked in scripts/phase7_checks.py: same key, same weights object).
"""
from __future__ import annotations

import multiprocessing as mp
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import predict as P  # noqa: E402
from predict import _G, _task, build_circuits, load_rows, run_key, runs_for, unit_key  # noqa: E402,F401
from sim_fast import load_network  # noqa: E402
from weights8 import METHOD_NAMES, NAMES, SHIU, WeightModel8  # noqa: E402

FACTOR_OF = {"opto_imaging": "f_opto_imaging", "opto_behavior": "f_opto_behavior", "taste": "f_taste", "other": "f_other", "fixed": None}


def method_class(method: str, source: str = "phase4", calibration: bool = False) -> str:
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
    """(weight key for the workers, factors). The weight key is None when every
    weight knob is at Shiu's value, which keeps the exact Shiu weights."""
    th = {**SHIU, **theta}
    w = tuple(sorted((k, float(th[k])) for k in NAMES if th[k] != SHIU[k]))
    return (w if w else None), {k: float(th[k]) for k in METHOD_NAMES}


def scaled_specs(stim, interaction: bool, factor: float):
    if factor == 1.0:
        return stim
    if interaction:
        return (stim[0],) + tuple((ids, hz * factor) for ids, hz in stim[1:])
    return tuple((ids, hz * factor) for ids, hz in stim)


class Predictor8:
    """Runs benchmark rows with version 2 knobs. One instance (one worker pool) per fit."""

    def __init__(self, rows: pd.DataFrame, circuit="whole", workers: int = 4):
        self.rows = rows.reset_index(drop=True)
        self.circuit = circuit
        self.pairs, keys = runs_for(self.rows, circuit)
        units = {}
        for k in keys:
            if k[3] is not None:
                units.setdefault(k[2], set()).add(k[3])
        net = load_network("783")
        _G["net"], _G["wm"], _G["struct"] = net, WeightModel8(net), {}      # before _init_state and the fork
        P._init_state({c: sorted(u) for c, u in units.items()})
        self.cls = {r.exp_id: method_class(r.method, getattr(r, "source", "phase4"), bool(getattr(r, "calibration", False))) for r in self.rows.itertuples()}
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

    def row_keys(self, factors: dict):
        """{exp_id: (stim run key, control run key)} at these stimulus factors."""
        out = {}
        for r in self.rows.itertuples():
            c = self.circuit[r.exp_id] if isinstance(self.circuit, dict) else self.circuit
            u = unit_key(r.stim, r.readout)
            fk = FACTOR_OF[self.cls[r.exp_id]]
            f = 1.0 if fk is None else factors[fk]
            ks = run_key(scaled_specs(r.stim, bool(r.interaction), f), r.readout, c, u)
            kc = run_key(r.ctrl, r.readout, c, u)
            out[r.exp_id] = (ks, kc)
        return out

    def nominal_limits(self, limits_by_repr: dict) -> dict:
        """{exp_id: limit} from per-run limits stored at the nominal (Phase 5) keys."""
        lim = {}
        for e, (ks, kc) in self.pairs.items():
            lim[e] = max(int(limits_by_repr[repr(ks)]), int(limits_by_repr[repr(kc)]))
        return lim

    def run(self, thetas: list, seeds, limits_by_exp: dict | None = None):
        """thetas: list of dicts. Returns one DataFrame per theta with exp_id,
        stim_hz, ctrl_hz, delta_hz (per-trial arrays), n_active_max, aborted."""
        parts = [split_theta(t) for t in thetas]
        tasks, seen = [], {}
        per_theta = []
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
        tasks = [tasks[i] for i in order]
        it = self.pool.imap_unordered(_task, tasks) if self.pool else map(_task, tasks)
        res = {}
        for key, w, rates, n_active, aborted, sec in it:
            res[(key, w)] = (rates, n_active, aborted)
            self.cost[key] = sec
        out = []
        for (wkey, _), rk in zip(parts, per_theta):
            recs = []
            for r in self.rows.itertuples():
                ks, kc = rk[r.exp_id]
                rs, na_s, ab_s = res[(ks, wkey)]
                rc, na_c, ab_c = res[(kc, wkey)]
                recs.append({"exp_id": r.exp_id, "stim_hz": rs, "ctrl_hz": rc, "delta_hz": rs - rc,
                             "n_active_max": int(max(na_s.max(), na_c.max())),
                             "aborted": bool(ab_s.any() or ab_c.any())})
            out.append(pd.DataFrame(recs))
        return out
