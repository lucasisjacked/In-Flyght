"""Fit the models with CMA-ES. Only train rows are ever loaded.

    python3 -m in_flyght.train fit5       # five knobs, hinge loss
    python3 -m in_flyght.train fit5_low   # five knobs, global weight may go lower
    python3 -m in_flyght.train v1         # 14 knobs, smooth loss
    python3 -m in_flyght.train v2         # 19 knobs, smooth loss, train rows of both sets

Fitting runs on precomputed subcircuits (models/training/): for each row, the
shortest path length whose answer matches the whole brain. A run whose number
of active neurons passes its limit (1.5 x the count at Shiu's weights, at least
5,000) is stopped and penalised. State is saved after every generation in
runs/<model>/, and a second call resumes from it.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import pickle
import time
from pathlib import Path

import numpy as np
import pandas as pd

from .data import load_rows
from .loss import row_weights, smooth_loss
from .predict import FIT_SEEDS, MODELS, KnobPredictor, Predictor
from .weights import FIT5, FIT5_LOW, V1, V2, KnobSpec, five_knob_prior, knob_prior

ROOT = Path(__file__).resolve().parents[1]
TRAINING = MODELS / "training"
CMA_SEED = 1


# --- knob values <-> optimizer coordinates in [0, 1] ---------------------------
def to_unit(spec: KnobSpec, theta: dict) -> np.ndarray:
    th = {**spec.default, **theta}
    out = []
    for k in spec.all_names:
        lo, hi = spec.bounds[k]
        if k in spec.log_scaled:
            lo, hi, x = math.log(lo), math.log(hi), math.log(th[k])
        else:
            x = th[k]
        out.append((x - lo) / (hi - lo))
    return np.array(out)


def from_unit(spec: KnobSpec, x) -> dict:
    th = {}
    for k, xi in zip(spec.all_names, np.clip(np.asarray(x, dtype=float), 0.0, 1.0)):
        lo, hi = spec.bounds[k]
        v = math.exp(math.log(lo) + xi * (math.log(hi) - math.log(lo))) if k in spec.log_scaled else lo + xi * (hi - lo)
        th[k] = min(max(float(v), lo), hi)
    return th


def _circuits(*names) -> dict:
    out = {}
    for n in names:
        out.update(dict(pd.read_csv(TRAINING / n).values))
    return out


def _limits(*names) -> dict:
    out = {}
    for n in names:
        out.update(dict(pd.read_csv(TRAINING / n)[["run", "limit"]].values))
    return out


def _start(folder: Path, x0, sigma0, popsize, max_gen):
    """A new CMA-ES run, or the saved one."""
    import cma
    folder.mkdir(parents=True, exist_ok=True)
    state, log = folder / "es.pkl", folder / "log.csv"
    if state.exists():
        es = pickle.load(open(state, "rb"))
        print(f"resuming at generation {es.countiter}", flush=True)
    else:
        es = cma.CMAEvolutionStrategy(x0, sigma0, {"bounds": [0, 1], "popsize": popsize, "seed": CMA_SEED,
                                                   "maxiter": max_gen, "verbose": -9})
        es.inject([x0], force=True)          # the starting point is evaluated in generation 1
        log.unlink(missing_ok=True)
    return es, state, log


def _save(es, state, log, records):
    records = [{k: (round(v, 5) if isinstance(v, float) else v) for k, v in r.items()} for r in records]
    old = pd.read_csv(log) if log.exists() else pd.DataFrame()
    pd.concat([old, pd.DataFrame(records)], ignore_index=True).to_csv(log, index=False)
    pickle.dump(es, open(state, "wb"))


def _write(folder: Path, out: dict):
    json.dump(out, open(folder / "model.json", "w"), indent=1)
    print(f"wrote {folder / 'model.json'}: {json.dumps(out['theta'])}")


# --- fit5 and fit5_low ----------------------------------------------------------
def hinge(cls: int, d: float) -> float:
    if cls == 1:
        return max(0.0, 2.0 - d)
    if cls == -1:
        return max(0.0, d + 2.0)
    return max(0.0, abs(d) - 2.0)


def five_knob_loss(res, rows, theta: dict, lam: float = 0.5):
    """Mean over classes of the mean hinge, plus the prior, plus 1000 for a runaway."""
    m = rows[["exp_id", "outcome_sign"]].merge(res, on="exp_id")
    m["h"] = [hinge(c, float(np.mean(x))) for c, x in zip(m.outcome_sign, m.delta_hz)]
    data = float(m.groupby("outcome_sign").h.mean().mean())
    return data + five_knob_prior(theta, lam) + (1000.0 if res.aborted.any() else 0.0)


def fit_five(name: str, workers: int, out: Path):
    spec, sigma0, max_gen = (FIT5, 0.25, 40) if name == "fit5" else (FIT5_LOW, 0.15, 25)
    # fit5_low starts from fit5's result
    start = dict(spec.default) if name == "fit5" else json.load(open(MODELS / "fit5.json"))["theta"]
    rows = load_rows("train", "first")
    circ = _circuits("fit_circuits.csv")
    saved = _limits("runaway_limits.csv")
    folder = out / name
    es, state, log = _start(folder, to_unit(spec, start), sigma0, 8, max_gen)
    with Predictor(rows, circ, workers) as p:
        limits = {k: int(saved[repr(k)]) for k in p.keys}
        while not es.stop():
            t0 = time.time()
            X = es.ask()
            thetas = [from_unit(spec, x) for x in X]
            results = p.run([tuple(sorted(th.items())) for th in thetas], FIT_SEEDS, max_active=limits)
            losses = [five_knob_loss(res, rows, th) for th, res in zip(thetas, results)]
            es.tell(X, losses)
            _save(es, state, log, [{"generation": es.countiter, "member": k, "loss": L, **th}
                                   for k, (th, L) in enumerate(zip(thetas, losses))])
            print(f"{name} generation {es.countiter}: {time.time() - t0:.0f} s, best loss {es.result.fbest:.4f}", flush=True)
    _write(folder, {"model": name, "theta": from_unit(spec, es.result.xbest), "loss": float(es.result.fbest)})


# --- v1 and v2 -------------------------------------------------------------------
STAGES = ((0.75, 0.5), (0.35, 0.25))        # (T_hz, T_t) for the first and second half of the generations
CAP = 0.5
N_FIT_TRIALS = 5
RUNAWAY_PENALTY = 10.0
# v2 only
CANARY_PENALTY = 5.0         # times the share of whole-brain check runs that pass their limit
N_CANARIES = 6
N_TOP = 4                    # best members re-evaluated with new trials at the end
MARGIN = 0.005               # a fitted candidate must beat Shiu by this much, or v2 is Shiu's weights
LEFT_OUT_OF_FIT = ("Bidaye_2020_Neuron_005", "Bidaye_2020_Neuron_F02", "Bidaye_2020_Neuron_F03",
                   "PMCHTML_3A_Coates_2017_J_Neurosci_PMC5546105_001", "Inada_2017_Neuron_004")   # too slow to fit on


def _stage(gen: int, max_gen: int) -> int:
    return 0 if gen <= max_gen // 2 else 1


def fit_v1(workers: int, out: Path, max_gen: int = 20, lam: float = 0.01):
    rows = load_rows("train", "first")
    circ = _circuits("fit_circuits.csv")
    outcomes = rows.set_index("exp_id").outcome_sign
    weights = row_weights(outcomes.to_numpy(), rows.set_index("exp_id").group.to_numpy(), CAP)
    folder = out / "v1"
    es, state, log = _start(folder, to_unit(V1, V1.default), 0.15, 10, max_gen)
    with KnobPredictor(rows, {e: circ[e] for e in rows.exp_id}, workers) as p:
        limits = p.nominal_limits(_limits("runaway_limits.csv"))
        while not es.stop():
            t0 = time.time()
            gen = es.countiter + 1
            t_hz, t_t = STAGES[_stage(gen, max_gen)]
            X = es.ask()
            thetas = [from_unit(V1, x) for x in X]
            results = p.run(thetas, FIT_SEEDS[:N_FIT_TRIALS], limits_by_exp=limits)
            losses = [smooth_loss(res, outcomes, weights, t_hz, t_t)[0] + knob_prior(V1, th, lam)
                      + (RUNAWAY_PENALTY if res.aborted.any() else 0.0) for th, res in zip(thetas, results)]
            es.tell(X, losses)
            _save(es, state, log, [{"generation": gen, "member": k, "stage": _stage(gen, max_gen) + 1, "loss": L, **th}
                                   for k, (th, L) in enumerate(zip(thetas, losses))])
            print(f"v1 generation {gen}: {time.time() - t0:.0f} s, losses {min(losses):.4f} to {max(losses):.4f}", flush=True)
    d = pd.read_csv(log)
    best = d[d.stage == 2].loc[lambda x: x.loss.idxmin()]
    _write(folder, {"model": "v1", "theta": {k: float(best[k]) for k in V1.all_names}, "loss": float(best.loss)})


def _v2_evaluate(p, pc, thetas, seeds, can_seeds, limits, can_lim, outcomes, weights, t_hz, t_t, lam):
    """Smooth loss on the fit rows + prior + runaway penalties, for each theta."""
    results = p.run(thetas, seeds, limits_by_exp=limits)
    can_results = pc.run(thetas, can_seeds, limits_by_exp=can_lim)
    return [smooth_loss(res, outcomes, weights, t_hz, t_t)[0] + knob_prior(V2, th, lam)
            + (RUNAWAY_PENALTY if res.aborted.any() else 0.0) + CANARY_PENALTY * float(cres.aborted.mean())
            for th, res, cres in zip(thetas, results, can_results)]


def v2_setup():
    """The fit rows, their circuits and limits, and the whole-brain check rows."""
    rows = load_rows("train")
    circ = _circuits("fit_circuits.csv", "fit_circuits_round2.csv")
    rows = rows[(rows.exp_id.map(circ) != "whole") & ~rows.exp_id.isin(LEFT_OUT_OF_FIT)].reset_index(drop=True)
    can = pd.read_csv(TRAINING / "canaries.csv")
    can = can[can.exp_id.isin(rows.exp_id)].head(N_CANARIES)
    can_rows = rows.set_index("exp_id").loc[can.exp_id].reset_index()
    can_lim = {r.exp_id: max(5000, int(math.ceil(1.5 * r.shiu_active))) for r in can.itertuples()}
    return rows, {e: circ[e] for e in rows.exp_id}, _limits("runaway_limits.csv", "runaway_limits_round2.csv"), can_rows, can_lim


def fit_v2(workers: int, out: Path, max_gen: int = 14, lam: float = 0.1):
    rows, circ, lim_repr, can_rows, can_lim = v2_setup()
    outcomes = rows.set_index("exp_id").outcome_sign
    weights = row_weights(outcomes.to_numpy(), rows.set_index("exp_id").group.to_numpy(), CAP)
    folder = out / "v2"
    es, state, log = _start(folder, to_unit(V2, V2.default), 0.10, 10, max_gen)
    with KnobPredictor(can_rows, "whole", workers) as pc, KnobPredictor(rows, circ, workers) as p:
        limits = p.nominal_limits(lim_repr)
        common = (limits, can_lim, outcomes, weights)
        while not es.stop():
            t0 = time.time()
            gen = es.countiter + 1
            t_hz, t_t = STAGES[_stage(gen, max_gen)]
            X = es.ask()
            thetas = [from_unit(V2, x) for x in X]
            losses = _v2_evaluate(p, pc, thetas, FIT_SEEDS[:N_FIT_TRIALS], FIT_SEEDS[:1], *common, t_hz, t_t, lam)
            es.tell(X, losses)
            _save(es, state, log, [{"generation": gen, "member": k, "stage": _stage(gen, max_gen) + 1, "loss": L, **th}
                                   for k, (th, L) in enumerate(zip(thetas, losses))])
            print(f"v2 generation {gen}: {time.time() - t0:.0f} s, losses {min(losses):.4f} to {max(losses):.4f}", flush=True)
        # final choice: the best second-stage members and Shiu's weights, on new trials
        d = pd.read_csv(log)
        top = d[d.stage == 2].sort_values("loss").drop_duplicates(list(V2.all_names[:6])).head(N_TOP)
        cands = [{k: float(row[k]) for k in V2.all_names} for _, row in top.iterrows()]
        t_hz, t_t = STAGES[1]
        again = _v2_evaluate(p, pc, [dict(V2.default)] + cands, FIT_SEEDS[5:5 + N_FIT_TRIALS], FIT_SEEDS[5:7],
                             *common, t_hz, t_t, lam)
    best = 1 + int(np.argmin(again[1:]))
    collapse = again[best] > again[0] - MARGIN
    theta = dict(V2.default) if collapse else cands[best - 1]
    _write(folder, {"model": "v2", "theta": theta, "collapsed_to_shiu": bool(collapse)})


def main():
    ap = argparse.ArgumentParser(description="Fit a model on the train rows.")
    ap.add_argument("model", choices=["fit5", "fit5_low", "v1", "v2"])
    ap.add_argument("--workers", type=int, default=os.cpu_count() or 4)
    ap.add_argument("--out", type=Path, default=ROOT / "runs")
    a = ap.parse_args()
    if a.model.startswith("fit5"):
        fit_five(a.model, a.workers, a.out)
    elif a.model == "v1":
        fit_v1(a.workers, a.out)
    else:
        fit_v2(a.workers, a.out)


if __name__ == "__main__":
    main()
