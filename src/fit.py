"""Phase 5: fit the five weight-correction parameters on train rows (CMA-ES).

Rules: results/phase5/protocol.md, section 6.

  python3 src/fit.py --check-circuits   # step 2: per-row fitting circuit, needs baseline_train.csv
  python3 src/fit.py                    # step 3: the fit (resumes from results/phase5/fit_state/)

Loss (class-balanced): for each class the mean hinge over its train rows, then
the mean over classes. +1 rows relu(2 - D), -1 rows relu(D + 2), 0 rows
relu(|D| - 2), D = mean over the 10 fit trials of stimulus - control. Plus the
prior (src/weights.py, lambda = 0.5) and 1000 if any run passes its runaway
limit: max(5,000, 1.5 x its active-neuron count at Shiu's weights)
(amendment 1 to the protocol; the original rule was a flat 5,000).
"""
from __future__ import annotations

import argparse
import json
import pickle
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from predict import FIT_SEEDS, MAX_ACTIVE, SCORE_SEEDS, Predictor, load_rows  # noqa: E402
from score import classify  # noqa: E402
from weights import BOUNDS, BOUNDS_LOW, NAMES, SHIU, from_unit, prior, to_unit  # noqa: E402

P5 = ROOT / "results" / "phase5"
LAM = 0.5
RUNAWAY_PENALTY = 1000.0
RUNAWAY_FACTOR = 1.5      # amendment 1 (protocol section 6)
POPSIZE = 8
CMA_SEED = 1
# Fitted models named in the protocol (section 7 and amendment 2).
MODELS = {
    "fit5": dict(bounds=BOUNDS, start="shiu", sigma0=0.25, max_gen=40,
                 state=P5 / "fit_state", log=P5 / "fit_log.csv", result=P5 / "fit_result.json"),
    "fit5_low": dict(bounds=BOUNDS_LOW, start="fit5", sigma0=0.15, max_gen=25,
                     state=P5 / "fit_state_low", log=P5 / "fit_log_low.csv", result=P5 / "fit_result_low.json"),
}


def hinge(cls: int, d: float) -> float:
    if cls == 1:
        return max(0.0, 2.0 - d)
    if cls == -1:
        return max(0.0, d + 2.0)
    return max(0.0, abs(d) - 2.0)


def data_loss(res: pd.DataFrame, rows: pd.DataFrame) -> tuple[float, dict]:
    m = rows[["exp_id", "outcome_sign"]].merge(res, on="exp_id")
    m["d"] = [float(np.mean(x)) for x in m.delta_hz]
    m["h"] = [hinge(c, d) for c, d in zip(m.outcome_sign, m.d)]
    per_class = m.groupby("outcome_sign").h.mean()
    return float(per_class.mean()), {f"hinge_{int(c):+d}": round(float(v), 4) for c, v in per_class.items()}


def total_loss(res, rows, theta: dict):
    """res.aborted marks rows with a run past its runaway limit (amendment 1:
    max(5,000, 1.5 x that run's active count at Shiu's weights)); the run
    stops at the limit."""
    dl, parts = data_loss(res, rows)
    pr = prior(theta, LAM)
    runaway = bool(res.aborted.any())
    return dl + pr + (RUNAWAY_PENALTY if runaway else 0.0), {"data": round(dl, 4), "prior": round(pr, 4),
                                                            "runaway": runaway, **parts}


def check_circuits(workers: int):
    """Protocol 6: per train row, the smallest L in {4, 5} whose class at Shiu's
    weights equals the whole-brain class (30 scoring trials); else whole brain."""
    base = pd.read_csv(P5 / "baseline_train.csv")
    whole = dict(zip(base.exp_id, base.pred_sign))
    rows = load_rows("train")
    choice = {}
    detail = []
    remaining = rows
    for L in ("L4", "L5"):
        if remaining.empty:
            break
        t0 = time.time()
        with Predictor(remaining, L, workers) as p:
            res = p.run([None], SCORE_SEEDS)[0]
        for r in res.itertuples():
            c, m, pv = classify(r.delta_hz)
            detail.append({"exp_id": r.exp_id, "circuit": L, "class": c, "mean_delta_hz": round(m, 3),
                           "whole_class": whole[r.exp_id], "match": c == whole[r.exp_id]})
            if c == whole[r.exp_id]:
                choice[r.exp_id] = L
        remaining = remaining[~remaining.exp_id.isin(choice)]
        print(f"[fit] circuit check {L}: {len(res)} rows run in {time.time() - t0:.0f} s; "
              f"{sum(v == L for v in choice.values())} match the whole brain", flush=True)
    for e in remaining.exp_id:
        choice[e] = "whole"
    out = pd.DataFrame({"exp_id": list(choice), "circuit": list(choice.values())}).sort_values("exp_id")
    out.to_csv(P5 / "fit_circuits.csv", index=False)
    pd.DataFrame(detail).to_csv(P5 / "fit_circuits_check.csv", index=False)
    print(f"[fit] fitting circuits: {out.circuit.value_counts().to_dict()}; wrote results/phase5/fit_circuits.csv")


def runaway_limits(p: Predictor) -> dict:
    """Amendment 1 (protocol section 6): per run, max(5,000, 1.5 x its active
    count at Shiu's weights on its fitting circuit and the fit trials). Saved
    to results/phase5/fit_runaway_limits.csv; reused when the fit resumes."""
    path = P5 / "fit_runaway_limits.csv"
    if path.exists():
        d = pd.read_csv(path)
        saved = dict(zip(d.run, d.limit))
        lim = {k: int(saved[repr(k)]) for k in p.keys}
        print(f"[fit] runaway limits loaded: {sum(v > MAX_ACTIVE for v in lim.values())} runs above {MAX_ACTIVE}", flush=True)
        return lim
    t0 = time.time()
    p.run([None], FIT_SEEDS)
    lim, recs = {}, []
    for k in p.keys:
        shiu = p.last_active[(k, None)]
        lim[k] = max(MAX_ACTIVE, int(np.ceil(RUNAWAY_FACTOR * shiu)))
        recs.append({"run": repr(k), "circuit": k[2], "n_stim": sum(len(ids) for ids, _ in k[0]),
                     "readout_first_id": k[1][0], "shiu_active": shiu, "limit": lim[k]})
    pd.DataFrame(recs).to_csv(path, index=False)
    print(f"[fit] runaway limits from Shiu's weights ({time.time() - t0:.0f} s): "
          f"{sum(v > MAX_ACTIVE for v in lim.values())} of {len(lim)} runs above {MAX_ACTIVE}", flush=True)
    return lim


def fit(workers: int, model: str = "fit5"):
    import cma
    cfg = MODELS[model]
    bounds = cfg["bounds"]
    rows = load_rows("train")
    circ = dict(pd.read_csv(P5 / "fit_circuits.csv").values)
    assert set(circ) == set(rows.exp_id), "fit_circuits.csv does not cover the train rows"
    cfg["state"].mkdir(parents=True, exist_ok=True)
    es_path = cfg["state"] / "es.pkl"
    log_path = cfg["log"]
    if cfg["start"] == "shiu":
        start = dict(SHIU)
    else:   # warm start from another fitted model's best point (amendment 2)
        start = json.load(open(MODELS[cfg["start"]]["result"]))["theta"]
    x0 = to_unit(start, bounds)
    if es_path.exists():
        es = pickle.load(open(es_path, "rb"))
        print(f"[fit] {model}: resuming at generation {es.countiter}", flush=True)
    else:
        es = cma.CMAEvolutionStrategy(x0, cfg["sigma0"], {"bounds": [0, 1], "popsize": POPSIZE, "seed": CMA_SEED,
                                                          "maxiter": cfg["max_gen"], "verbose": -9})
        es.inject([x0], force=True)      # the start point is evaluated in the first generation
        if log_path.exists():
            log_path.unlink()
    with Predictor(rows, circ, workers) as p:
        limits = runaway_limits(p)
        while not es.stop():
            t0 = time.time()
            X = es.ask()
            thetas = [from_unit(x, bounds) for x in X]
            keys = [tuple(sorted(th.items())) for th in thetas]
            results = p.run(keys, FIT_SEEDS, max_active=limits)
            losses, recs = [], []
            for k, (x, th, res) in enumerate(zip(X, thetas, results)):
                L, parts = total_loss(res, rows, th)
                losses.append(L)
                recs.append({"generation": es.countiter + 1, "member": k, "loss": round(L, 4), **parts,
                             **{n: round(th[n], 5) for n in NAMES}, **{f"x_{n}": float(xi) for n, xi in zip(NAMES, x)}})
            es.tell(X, losses)
            old = pd.read_csv(log_path) if log_path.exists() else pd.DataFrame()
            pd.concat([old, pd.DataFrame(recs)], ignore_index=True).to_csv(log_path, index=False)
            pickle.dump(es, open(es_path, "wb"))
            best = from_unit(es.result.xbest, bounds)
            print(f"[fit] {model} generation {es.countiter}: {time.time() - t0:.0f} s; losses {min(losses):.3f}-{max(losses):.3f}; "
                  f"best so far {es.result.fbest:.4f} at " + ", ".join(f"{n} {best[n]:.3f}" for n in NAMES), flush=True)
    best = from_unit(es.result.xbest, bounds)
    log = pd.read_csv(log_path)
    start_row = log[(log.generation == 1) & (log.member == 0)].iloc[0]
    out = {"model": model, "theta": best, "loss": float(es.result.fbest), "x_unit": [float(v) for v in es.result.xbest],
           "generations": int(es.countiter), "evaluations": int(es.result.evaluations),
           "stop": {k: str(v) for k, v in es.stop().items()},
           "start": cfg["start"], "start_theta": start, "start_loss_on_fit_trials": float(start_row.loss),
           "bounds": {k: list(v) for k, v in bounds.items()},
           "lambda": LAM, "sigma0": cfg["sigma0"], "popsize": POPSIZE, "max_generations": cfg["max_gen"],
           "cma_seed": CMA_SEED, "fit_seeds": list(FIT_SEEDS), "circuits": pd.Series(circ).value_counts().to_dict()}
    json.dump(out, open(cfg["result"], "w"), indent=1)
    print(f"[fit] {model} done: {json.dumps(out)}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check-circuits", action="store_true")
    ap.add_argument("--model", default="fit5", choices=list(MODELS))
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    if a.check_circuits:
        check_circuits(a.workers)
    else:
        fit(a.workers, a.model)


if __name__ == "__main__":
    main()
