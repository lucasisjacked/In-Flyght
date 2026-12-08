"""Phase 7: fit the Phase 7 knobs on train rows (CMA-ES, smooth score-matched loss).

Rules: results/phase7/protocol.md (written and committed before any Phase 7 score).

  python3 src/fit7.py --name v1_fold_franconville2018 --exclude franconville2018
  python3 src/fit7.py --name v1_final                       # all train rows

--exclude PAPER leaves one paper (`group` in benchmark/experiments.csv) out of the
fit and, after the fit, scores that paper's rows with the real rule (whole
brain, 30 scoring trials). Without --exclude the fit uses every train row and
the final model is scored on train. Test rows are never loaded here.

Loss = smooth_loss (src/loss7.py: class-balanced, paper-capped) + prior
(src/weights7.py, lambda) + RUNAWAY if any run passes its limit (Phase 5
amendment 1: max(5,000, 1.5 x its active count at Shiu's weights), same file).
Temperatures: stage 1 (first half of the generations) and stage 2 (second
half); the model is the best member of stage 2. CMA state is saved every
generation and the fit resumes from it.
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
from loss7 import row_weights, smooth_loss  # noqa: E402
from predict import FIT_SEEDS, SCORE_SEEDS, load_rows  # noqa: E402
from predict7 import Predictor7  # noqa: E402
from score import classify  # noqa: E402
from weights7 import ALL_NAMES, BOUNDS, LOG_SCALED, SHIU, prior  # noqa: E402

P5 = ROOT / "results" / "phase5"
P7 = ROOT / "results" / "phase7"
LAM = 0.01
RUNAWAY_PENALTY = 10.0
CAP = 0.5
POPSIZE = 10
MAX_GEN = 20
SIGMA0 = 0.15
CMA_SEED = 1
N_FIT_TRIALS = 5
SCORE_CHUNK = 8   # rows per scoring chunk; each finished chunk is saved so a restart loses at most one
STAGES = ((0.75, 0.5), (0.35, 0.25))        # (T_hz, T_t) for the first and second half of the generations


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
        if k in LOG_SCALED:
            th[k] = float(math.exp(math.log(lo) + xi * (math.log(hi) - math.log(lo))))
        else:
            th[k] = float(lo + xi * (hi - lo))
        th[k] = min(max(th[k], lo), hi)
    return th


def stage_of(gen: int, max_gen: int) -> int:
    return 0 if gen <= max_gen // 2 else 1


def fit(name: str, exclude: str | None, workers: int, max_gen: int = MAX_GEN, score: bool = True):
    import cma
    rows_all = load_rows("train")
    fit_rows = rows_all[rows_all.group != exclude].reset_index(drop=True) if exclude else rows_all
    held = rows_all[rows_all.group == exclude].reset_index(drop=True) if exclude else None
    if exclude:
        assert len(held), f"no train rows in paper {exclude}"
    circ = dict(pd.read_csv(P5 / "fit_circuits.csv").values)
    fit_circ = {e: circ[e] for e in fit_rows.exp_id}
    d = pd.read_csv(P5 / "fit_runaway_limits.csv")
    lim_repr = dict(zip(d.run, d.limit))
    outcomes = fit_rows.set_index("exp_id").outcome_sign
    weights = row_weights(outcomes.to_numpy(), fit_rows.set_index("exp_id").group.to_numpy(), CAP)
    state = P7 / "fit_state" / name
    state.mkdir(parents=True, exist_ok=True)
    es_path, log_path, res_path = state / "es.pkl", P7 / f"fit_log_{name}.csv", P7 / f"fit_result_{name}.json"
    x0 = to_unit(SHIU)
    if es_path.exists():
        es = pickle.load(open(es_path, "rb"))
        print(f"[fit7] {name}: resuming at generation {es.countiter}", flush=True)
    else:
        es = cma.CMAEvolutionStrategy(x0, SIGMA0, {"bounds": [0, 1], "popsize": POPSIZE, "seed": CMA_SEED,
                                                    "maxiter": max_gen, "verbose": -9})
        es.inject([x0], force=True)          # Shiu's own weights are evaluated in generation 1
        if log_path.exists():
            log_path.unlink()
    seeds = FIT_SEEDS[:N_FIT_TRIALS]
    with Predictor7(fit_rows, fit_circ, workers) as p:
        limits = p.nominal_limits(lim_repr)
        while not es.stop():
            t0 = time.time()
            gen = es.countiter + 1
            t_hz, t_t = STAGES[stage_of(gen, max_gen)]
            X = es.ask()
            thetas = [from_unit(x) for x in X]
            results = p.run(thetas, seeds, limits_by_exp=limits)
            losses, recs = [], []
            for k, (x, th, res) in enumerate(zip(X, thetas, results)):
                data, parts = smooth_loss(res, outcomes, weights, t_hz, t_t)
                pr = prior(th, LAM)
                runaway = bool(res.aborted.any())
                L = data + pr + (RUNAWAY_PENALTY if runaway else 0.0)
                losses.append(L)
                recs.append({"generation": gen, "member": k, "stage": stage_of(gen, max_gen) + 1, "loss": round(L, 5),
                             "data": round(data, 5), "prior": round(pr, 5), "runaway": runaway, **parts,
                             **{n: round(th[n], 5) for n in ALL_NAMES}, **{f"x_{n}": float(xi) for n, xi in zip(ALL_NAMES, x)}})
            es.tell(X, losses)
            old = pd.read_csv(log_path) if log_path.exists() else pd.DataFrame()
            pd.concat([old, pd.DataFrame(recs)], ignore_index=True).to_csv(log_path, index=False)
            pickle.dump(es, open(es_path, "wb"))
            print(f"[fit7] {name} generation {gen} (stage {stage_of(gen, max_gen) + 1}): {time.time() - t0:.0f} s; "
                  f"losses {min(losses):.4f}-{max(losses):.4f}", flush=True)
    log = pd.read_csv(log_path)
    last = log[log.stage == 2]
    best = last.loc[last.loss.idxmin()]
    theta = {k: float(best[k]) for k in ALL_NAMES}
    shiu_row = log[(log.generation == 1) & (log.member == 0)].iloc[0]
    out = {"name": name, "exclude": exclude, "theta": theta, "loss_stage2": float(best.loss),
           "from_generation": int(best.generation), "start_loss_stage1": float(shiu_row.loss),
           "generations": int(es.countiter), "evaluations": int(es.result.evaluations),
           "lambda": LAM, "cap": CAP, "popsize": POPSIZE, "sigma0": SIGMA0, "cma_seed": CMA_SEED,
           "n_fit_trials": N_FIT_TRIALS, "fit_seeds": list(seeds), "stages": STAGES,
           "n_fit_rows": int(len(fit_rows)), "bounds": {k: list(v) for k, v in BOUNDS.items()}}
    json.dump(out, open(res_path, "w"), indent=1)
    print(f"[fit7] {name} fitted: {json.dumps(theta)}", flush=True)
    if score:
        score_rows(name, theta, held if exclude else rows_all, "heldout" if exclude else "train", workers)
    else:
        print(f"[fit7] {name}: fit finished, in-sample train scoring skipped (--no-score)", flush=True)


def score_rows(name: str, theta: dict, rows: pd.DataFrame, side: str, workers: int):
    """Real rule, whole brain, 30 scoring trials; writes results/phase7/<name>_<side>.csv."""
    t0 = time.time()
    # Scoring takes up to ~90 min and the machine can restart: score in chunks of SCORE_CHUNK rows and
    # keep each finished chunk (results/phase7/score_partial/), keyed by theta and the row ids. A run
    # is defined by (circuit, seeds, theta), so chunking does not change any row's result.
    part_dir = P7 / "score_partial"
    part_dir.mkdir(exist_ok=True)
    tag = hashlib.md5((json.dumps(theta, sort_keys=True) + ",".join(rows.exp_id)).encode()).hexdigest()[:10]
    pieces = []
    for k, i in enumerate(range(0, len(rows), SCORE_CHUNK)):
        f = part_dir / f"{name}_{side}_{tag}_{k:03d}.pkl"
        if f.exists():
            pieces.append(pd.read_pickle(f))
            print(f"[fit7] {name}: scoring chunk {k} already done", flush=True)
            continue
        with Predictor7(rows.iloc[i:i + SCORE_CHUNK].reset_index(drop=True), "whole", workers) as p:
            piece = p.run([theta], SCORE_SEEDS)[0]
        piece.to_pickle(f)
        pieces.append(piece)
        print(f"[fit7] {name}: scored chunk {k} ({len(piece)} rows), {time.time() - t0:.0f} s so far", flush=True)
    res = pd.concat(pieces, ignore_index=True)
    out = rows[["exp_id", "group", "split_group", "outcome_sign", "stim_cell_type", "readout_cell_type"]].merge(res, on="exp_id")
    cls = [classify(x) for x in out.delta_hz]
    out["pred_sign"] = [c[0] for c in cls]
    out["mean_delta_hz"] = [round(c[1], 4) for c in cls]
    out["p"] = [c[2] for c in cls]
    for c in ("stim_hz", "ctrl_hz", "delta_hz"):
        out[c] = [";".join(f"{v:g}" for v in x) for x in out[c]]
    path = P7 / f"{name}_{side}.csv"
    out.to_csv(path, index=False)
    print(f"[fit7] scored {len(out)} {side} rows of {name} in {time.time() - t0:.0f} s -> {path.relative_to(ROOT)}", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True)
    ap.add_argument("--exclude", default=None, choices=[None, "franconville2018", "shiu2022", "shiu2024", "hampel2015"])
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--max-gen", type=int, default=MAX_GEN)
    ap.add_argument("--no-score", action="store_true", help="skip the in-sample train scoring after a final fit")
    a = ap.parse_args()
    fit(a.name, a.exclude, a.workers, a.max_gen, score=not a.no_score)


if __name__ == "__main__":
    main()
