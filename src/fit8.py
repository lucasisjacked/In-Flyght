"""Phase 7 version 2: fit the version 2 knobs on train rows (Phase 4 train + round-2 train).

  python3 src/fit8.py --name v2_fold1 --fold 1     # paper-level fold 1's rows held out, scored after the fit
  python3 src/fit8.py --name v2g_fold1 --fold 1 --scheme group   # group-level fold 1 (results/phase7/v2/folds_group.csv)
  python3 src/fit8.py --name v2_final              # all 194 train rows

Rules: results/phase7/protocol_v2.md (committed before any fit). Train rows only: src/data8.py
refuses test rows. What differs from src/fit7.py:
  * 194 rows (Phase 4 train + round-2 train), folds from results/phase7/v2/folds.csv;
  * knobs from src/weights8.py (v1 knobs, tighter excitation bounds, 4 class knobs, f_other);
  * whole-brain canaries: a few training rows are also run on the whole brain (1 trial) with the
    same limit rule as the fit circuits; a canary that passes its limit costs 5 / (number of canaries);
  * prior lambda 0.1;
  * final choice: the top members of the second stage are re-evaluated with new trials (fit rows and
    canaries) next to Shiu's own weights; the best re-evaluated one is the model, and if none beats
    Shiu's re-evaluated loss by MARGIN the model is Shiu's weights.
CMA state is saved every generation and the fit resumes from it.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import pickle
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from data8 import load_rows8  # noqa: E402
from loss7 import row_weights, smooth_loss  # noqa: E402
from predict import FIT_SEEDS, SCORE_SEEDS  # noqa: E402
from predict8 import Predictor8  # noqa: E402
from score import classify  # noqa: E402
from weights8 import ALL_NAMES, BOUNDS, LOG_SCALED, SHIU, prior  # noqa: E402

P5 = ROOT / "results" / "phase5"
P7 = ROOT / "results" / "phase7"
V2 = P7 / "v2"
LAM = 0.1
RUNAWAY_PENALTY = 10.0       # a fit-circuit run past its limit (as in v1)
CANARY_PENALTY = 5.0         # times the share of canaries past their limit
CAP = 0.5
POPSIZE = 10
MAX_GEN = 14
SIGMA0 = 0.10
CMA_SEED = 1
N_FIT_TRIALS = 5
N_CANARIES = 6
N_TOP = 4
MARGIN = 0.005
SCORE_CHUNK = 8
STAGES = ((0.75, 0.5), (0.35, 0.25))
# train rows left out of the fit loss only (they stay train rows, scored when held out): the four most expensive
# fit rows (each 2-4 core-seconds per trial at Shiu's weights, 31% of the total) and the one row whose only
# faithful circuit is the whole brain
LEFT_OUT_OF_FIT = ("Bidaye_2020_Neuron_005", "Bidaye_2020_Neuron_F02", "Bidaye_2020_Neuron_F03",
                   "PMCHTML_3A_Coates_2017_J_Neurosci_PMC5546105_001", "Inada_2017_Neuron_004")


def to_unit(theta: dict) -> np.ndarray:
    th = {**SHIU, **theta}
    out = []
    for k in ALL_NAMES:
        lo, hi = BOUNDS[k]
        if k in LOG_SCALED:
            lo, hi, x = math.log(lo), math.log(hi), math.log(th[k])
        else:
            x = th[k]
        out.append((x - lo) / (hi - lo))
    return np.array(out)


def from_unit(x) -> dict:
    th = {}
    for k, xi in zip(ALL_NAMES, np.clip(np.asarray(x, dtype=float), 0.0, 1.0)):
        lo, hi = BOUNDS[k]
        v = math.exp(math.log(lo) + xi * (math.log(hi) - math.log(lo))) if k in LOG_SCALED else lo + xi * (hi - lo)
        th[k] = min(max(float(v), lo), hi)
    return th


def stage_of(gen: int, max_gen: int) -> int:
    return 0 if gen <= max_gen // 2 else 1


def setup(exclude_fold: int | None, scheme: str = "paper"):
    rows = load_rows8("train", "all")
    folds = pd.read_csv(V2 / ("folds.csv" if scheme == "paper" else "folds_group.csv"))[["exp_id", "fold"]]
    rows = rows.merge(folds, on="exp_id", how="left")
    assert rows.fold.notna().all()
    held = rows[rows.fold == exclude_fold].reset_index(drop=True) if exclude_fold else None
    fit_rows = rows[rows.fold != exclude_fold].reset_index(drop=True) if exclude_fold else rows
    circ = {**dict(pd.read_csv(P5 / "fit_circuits.csv").values), **dict(pd.read_csv(V2 / "fit_circuits_round2.csv").values)}
    # a row whose only faithful circuit is the whole brain costs about 12 times a subcircuit row per evaluation:
    # it stays a train row (scored when held out) but is left out of the fit loss (protocol_v2.md, Deviations)
    fit_rows = fit_rows[(fit_rows.exp_id.map(circ) != "whole") & ~fit_rows.exp_id.isin(LEFT_OUT_OF_FIT)].reset_index(drop=True)
    lim_repr = {**dict(pd.read_csv(P5 / "fit_runaway_limits.csv")[["run", "limit"]].values),
                **dict(pd.read_csv(V2 / "fit_runaway_limits_round2.csv")[["run", "limit"]].values)}
    can = pd.read_csv(V2 / "canaries.csv")
    can = can[can.exp_id.isin(fit_rows.exp_id)].head(N_CANARIES)       # canaries come from the fit rows only
    assert len(can) == N_CANARIES, "not enough canaries among the fit rows"
    can_rows = fit_rows.set_index("exp_id").loc[can.exp_id].reset_index()
    can_lim = {r.exp_id: max(5000, int(math.ceil(1.5 * r.shiu_active))) for r in can.itertuples()}
    return rows, fit_rows, held, {e: circ[e] for e in fit_rows.exp_id}, lim_repr, can_rows, can_lim


def evaluate(p, pc, thetas, seeds, can_seeds, limits, can_lim, outcomes, weights, t_hz, t_t, lam=LAM):
    """Loss of each theta: smooth loss on the fit rows + prior + runaway penalties."""
    results = p.run(thetas, seeds, limits_by_exp=limits)
    can_results = pc.run(thetas, can_seeds, limits_by_exp=can_lim)
    out = []
    for th, res, cres in zip(thetas, results, can_results):
        data, parts = smooth_loss(res, outcomes, weights, t_hz, t_t)
        pr = prior(th, lam)
        runaway = bool(res.aborted.any())
        frac = float(cres.aborted.mean())
        L = data + pr + (RUNAWAY_PENALTY if runaway else 0.0) + CANARY_PENALTY * frac
        out.append({"loss": L, "data": data, "prior": pr, "runaway": runaway, "canary_frac": frac, **parts})
    return out


def fit(name: str, fold: int | None, workers: int, max_gen: int = MAX_GEN, scheme: str = "paper"):
    import cma
    rows, fit_rows, held, fit_circ, lim_repr, can_rows, can_lim = setup(fold, scheme)
    outcomes = fit_rows.set_index("exp_id").outcome_sign
    weights = row_weights(outcomes.to_numpy(), fit_rows.set_index("exp_id").group.to_numpy(), CAP)
    state = V2 / "fit_state" / name
    state.mkdir(parents=True, exist_ok=True)
    es_path, log_path, res_path = state / "es.pkl", V2 / f"fit_log_{name}.csv", V2 / f"fit_result_{name}.json"
    x0 = to_unit(SHIU)
    if es_path.exists():
        es = pickle.load(open(es_path, "rb"))
        print(f"[fit8] {name}: resuming at generation {es.countiter}", flush=True)
    else:
        es = cma.CMAEvolutionStrategy(x0, SIGMA0, {"bounds": [0, 1], "popsize": POPSIZE, "seed": CMA_SEED,
                                                    "maxiter": max_gen, "verbose": -9})
        es.inject([x0], force=True)                       # Shiu's weights are evaluated in generation 1
        if log_path.exists():
            log_path.unlink()
    seeds = FIT_SEEDS[:N_FIT_TRIALS]
    with Predictor8(can_rows, "whole", workers) as pc, Predictor8(fit_rows, fit_circ, workers) as p:   # canary pool first
        limits = p.nominal_limits(lim_repr)
        while not es.stop():
            t0 = time.time()
            gen = es.countiter + 1
            t_hz, t_t = STAGES[stage_of(gen, max_gen)]
            X = es.ask()
            thetas = [from_unit(x) for x in X]
            ev = evaluate(p, pc, thetas, seeds, FIT_SEEDS[:1], limits, can_lim, outcomes, weights, t_hz, t_t)
            es.tell(X, [e["loss"] for e in ev])
            recs = [{"generation": gen, "member": k, "stage": stage_of(gen, max_gen) + 1, **{a: (round(b, 5) if isinstance(b, float) else b) for a, b in e.items()},
                     **{n: round(th[n], 5) for n in ALL_NAMES}, **{f"x_{n}": float(xi) for n, xi in zip(ALL_NAMES, x)}}
                    for k, (x, th, e) in enumerate(zip(X, thetas, ev))]
            old = pd.read_csv(log_path) if log_path.exists() else pd.DataFrame()
            pd.concat([old, pd.DataFrame(recs)], ignore_index=True).to_csv(log_path, index=False)
            pickle.dump(es, open(es_path, "wb"))
            print(f"[fit8] {name} generation {gen} (stage {stage_of(gen, max_gen) + 1}): {time.time() - t0:.0f} s; losses "
                  f"{min(e['loss'] for e in ev):.4f}-{max(e['loss'] for e in ev):.4f}; "
                  f"{sum(e['canary_frac'] > 0 for e in ev)} of {len(ev)} members had a canary run away", flush=True)
        # final choice: re-evaluate the best stage-2 members and Shiu's weights with fresh trials
        if not res_path.exists():
            log = pd.read_csv(log_path)
            last = log[log.stage == 2].sort_values("loss").drop_duplicates(ALL_NAMES[:6]).head(N_TOP)
            cands = [{k: float(row[k]) for k in ALL_NAMES} for _, row in last.iterrows()]
            t_hz, t_t = STAGES[1]
            ev = evaluate(p, pc, [dict(SHIU)] + cands, FIT_SEEDS[5:5 + N_FIT_TRIALS], FIT_SEEDS[5:7], limits, can_lim,
                          outcomes, weights, t_hz, t_t)
            re = pd.DataFrame([{"candidate": ("shiu" if i == 0 else f"top{i}"), **e} for i, e in enumerate(ev)])
            re.to_csv(V2 / f"reeval_{name}.csv", index=False)
            best = int(re.loss.iloc[1:].idxmin()) if len(re) > 1 else 0
            collapse = best == 0 or re.loss.iloc[best] > re.loss.iloc[0] - MARGIN
            theta = dict(SHIU) if collapse else cands[best - 1]
            out = {"name": name, "fold": fold, "scheme": scheme, "theta": theta, "collapsed_to_shiu": bool(collapse), "margin": MARGIN,
                   "reeval_loss": {r.candidate: round(r.loss, 5) for r in re.itertuples()},
                   "generations": int(es.countiter), "lambda": LAM, "cap": CAP, "popsize": POPSIZE, "sigma0": SIGMA0,
                   "cma_seed": CMA_SEED, "n_fit_trials": N_FIT_TRIALS, "n_canaries": N_CANARIES, "canaries": list(can_rows.exp_id),
                   "n_fit_rows": int(len(fit_rows)), "bounds": {k: list(v) for k, v in BOUNDS.items()}}
            json.dump(out, open(res_path, "w"), indent=1)
            print(f"[fit8] {name} chosen ({'Shiu: no candidate beat it' if collapse else 'a fitted candidate'}): {json.dumps(theta)}", flush=True)
    res = json.load(open(res_path))
    if held is not None:
        if res["collapsed_to_shiu"]:
            # the model is Shiu's weights: its held-out predictions are Shiu's whole-brain scores already made
            # (same seeds, same rule), so copy them instead of running the same simulations again
            shiu = pd.concat([pd.read_csv(P5 / "baseline_train.csv"), pd.read_csv(V2 / "baseline_round2_train.csv")], ignore_index=True)
            cols = ["exp_id", "group", "split_group", "outcome_sign", "stim_cell_type", "readout_cell_type", "stim_hz", "ctrl_hz",
                    "delta_hz", "n_active_max", "aborted", "pred_sign", "mean_delta_hz", "p"]
            shiu[shiu.exp_id.isin(held.exp_id)][cols].to_csv(V2 / f"{name}_heldout.csv", index=False)
            print(f"[fit8] {name}: collapsed to Shiu, copied {len(held)} held-out rows from Shiu's baseline scores", flush=True)
        else:
            score_rows(name, res["theta"], held, "heldout", workers)


def score_rows(name: str, theta: dict, rows: pd.DataFrame, side: str, workers: int):
    """Real rule, whole brain, 30 scoring trials; chunks of 8 rows saved in results/phase7/v2/score_partial/."""
    t0 = time.time()
    part_dir = V2 / "score_partial"
    part_dir.mkdir(exist_ok=True)
    tag = hashlib.md5((json.dumps(theta, sort_keys=True) + ",".join(rows.exp_id)).encode()).hexdigest()[:10]
    pieces = []
    for k, i in enumerate(range(0, len(rows), SCORE_CHUNK)):
        f = part_dir / f"{name}_{side}_{tag}_{k:03d}.pkl"
        if f.exists():
            pieces.append(pd.read_pickle(f))
            continue
        with Predictor8(rows.iloc[i:i + SCORE_CHUNK].reset_index(drop=True), "whole", workers) as p:
            piece = p.run([theta], SCORE_SEEDS)[0]
        piece.to_pickle(f)
        pieces.append(piece)
        print(f"[fit8] {name}: scored chunk {k} ({len(piece)} rows), {time.time() - t0:.0f} s so far", flush=True)
    res = pd.concat(pieces, ignore_index=True)
    out = rows[["exp_id", "group", "split_group", "outcome_sign", "stim_cell_type", "readout_cell_type"]].merge(res, on="exp_id")
    cls = [classify(x) for x in out.delta_hz]
    out["pred_sign"] = [c[0] for c in cls]
    out["mean_delta_hz"] = [round(c[1], 4) for c in cls]
    out["p"] = [c[2] for c in cls]
    for c in ("stim_hz", "ctrl_hz", "delta_hz"):
        out[c] = [";".join(f"{v:g}" for v in x) for x in out[c]]
    path = V2 / f"{name}_{side}.csv"
    out.to_csv(path, index=False)
    print(f"[fit8] scored {len(out)} {side} rows of {name} in {time.time() - t0:.0f} s -> {path.relative_to(ROOT)}", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True)
    ap.add_argument("--fold", type=int, default=None, choices=[None, 1, 2, 3])
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--max-gen", type=int, default=MAX_GEN)
    ap.add_argument("--scheme", default="paper", choices=["paper", "group"])
    a = ap.parse_args()
    fit(a.name, a.fold, a.workers, a.max_gen, a.scheme)


if __name__ == "__main__":
    main()
