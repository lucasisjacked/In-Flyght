"""Phase 5: readout rule, balanced accuracy, and the test-set lock.

Rules: results/phase5/protocol.md (sections 3, 4, 7, 8).

  python3 src/score.py --model shiu --side train      # Shiu baseline on train
  python3 src/score.py --model fit5 --side train      # fitted model on train
  python3 src/score.py --model fit5 --test            # once per model, ever
  python3 src/score.py --compare fit5 shiu            # test comparison (no new runs)

Every call that scores is logged to results/phase5/score_log.csv. A test call
needs benchmark/split.csv and a committed results/phase5/fit_result.json,
accepts only the model ids named in the protocol, and is refused if that model
already has a test entry (one that produced a score; a call that crashed
before producing one is logged as such and may be retried).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
P5 = ROOT / "results" / "phase5"
LOG = P5 / "score_log.csv"
SPLIT = ROOT / "benchmark" / "split.csv"
FIT_RESULT = P5 / "fit_result.json"
FIT_RESULT_LOW = P5 / "fit_result_low.json"
FIT_RESULTS = (FIT_RESULT, FIT_RESULT_LOW)
# amendment 3: shiu and fit5 need fit_result.json committed; fit5_low needs fit_result_low.json
NEEDS_COMMITTED = {"shiu": (FIT_RESULT,), "fit5": (FIT_RESULT,), "fit5_low": (FIT_RESULT_LOW,)}
TEST_MODELS = ("shiu", "fit5", "fit5_low")      # protocol section 7 + amendment 2; nothing else may be scored on test
MIN_DELTA_HZ = 2.0
ALPHA = 0.01
CLASSES = (1, 0, -1)


# --- readout rule ---------------------------------------------------------------
def classify(delta_trials) -> tuple[int, float, float]:
    """(+1 / 0 / -1, mean delta in Hz, p) for per-trial differences stimulus - control."""
    d = np.asarray(delta_trials, dtype=float)
    m = float(d.mean())
    if np.all(d == 0):
        return 0, 0.0, 1.0
    sd = float(d.std(ddof=1)) if d.size > 1 else 0.0
    if sd <= 1e-9 * max(1.0, abs(m)):     # all differences equal (up to rounding): zero variance
        p = 0.0
    else:
        p = float(stats.ttest_1samp(d, 0.0).pvalue)    # paired t-test on the differences
    if m >= MIN_DELTA_HZ and p < ALPHA:
        return 1, m, p
    if m <= -MIN_DELTA_HZ and p < ALPHA:
        return -1, m, p
    return 0, m, p


# --- scores ---------------------------------------------------------------------
def balanced_accuracy(y_true, y_pred) -> float:
    """Mean recall over the classes present in y_true."""
    y_true, y_pred = np.asarray(y_true), np.asarray(y_pred)
    rec = [np.mean(y_pred[y_true == c] == c) for c in CLASSES if np.any(y_true == c)]
    return float(np.mean(rec)) if rec else float("nan")


def confusion(y_true, y_pred) -> pd.DataFrame:
    m = pd.crosstab(pd.Series(y_true, name="outcome"), pd.Series(y_pred, name="predicted"))
    return m.reindex(index=list(CLASSES), columns=list(CLASSES), fill_value=0)


def summarize(pred: pd.DataFrame) -> dict:
    y, yh = pred.outcome_sign.to_numpy(), pred.pred_sign.to_numpy()
    out = {"n_rows": int(len(pred)), "balanced_accuracy": round(balanced_accuracy(y, yh), 4),
           "accuracy": round(float(np.mean(y == yh)), 4)}
    for c in CLASSES:
        sel = y == c
        out[f"recall_{c:+d}"] = round(float(np.mean(yh[sel] == c)), 4) if sel.any() else None
        out[f"n_{c:+d}"] = int(sel.sum())
    out["confusion"] = confusion(y, yh).to_dict()
    out["per_paper"] = {g: {"n": int(len(x)), "balanced_accuracy": round(balanced_accuracy(x.outcome_sign, x.pred_sign), 4),
                            "accuracy": round(float(np.mean(x.outcome_sign == x.pred_sign)), 4)}
                        for g, x in pred.groupby("group")}
    return out


def bootstrap_difference(a: pd.DataFrame, b: pd.DataFrame, n_boot: int = 10_000, seed: int = 0):
    """Balanced accuracy of a minus b, resampling split groups with replacement."""
    m = a[["exp_id", "split_group", "outcome_sign", "pred_sign"]].merge(
        b[["exp_id", "pred_sign"]], on="exp_id", suffixes=("_a", "_b"))
    groups = m.split_group.unique()
    by_group = {g: m.index[m.split_group == g].to_numpy() for g in groups}
    rng = np.random.default_rng(seed)
    y, pa, pb = m.outcome_sign.to_numpy(), m.pred_sign_a.to_numpy(), m.pred_sign_b.to_numpy()
    diffs = np.empty(n_boot)
    for k in range(n_boot):
        idx = np.concatenate([by_group[g] for g in rng.choice(groups, size=groups.size, replace=True)])
        diffs[k] = balanced_accuracy(y[idx], pa[idx]) - balanced_accuracy(y[idx], pb[idx])
    obs = balanced_accuracy(y, pa) - balanced_accuracy(y, pb)
    lo, hi = np.percentile(diffs, [2.5, 97.5])
    return {"difference": round(float(obs), 4), "ci95_low": round(float(lo), 4), "ci95_high": round(float(hi), 4),
            "n_boot": n_boot, "n_groups": int(groups.size)}


def sign_test(a: pd.DataFrame, b: pd.DataFrame):
    m = a[["exp_id", "outcome_sign", "pred_sign"]].merge(b[["exp_id", "pred_sign"]], on="exp_id", suffixes=("_a", "_b"))
    ra, rb = m.pred_sign_a == m.outcome_sign, m.pred_sign_b == m.outcome_sign
    only_a, only_b = int((ra & ~rb).sum()), int((rb & ~ra).sum())
    n_disagree = int((m.pred_sign_a != m.pred_sign_b).sum())
    p = float(stats.binomtest(only_a, only_a + only_b, 0.5).pvalue) if only_a + only_b else 1.0
    return {"rows_predictions_differ": n_disagree, "only_a_right": only_a, "only_b_right": only_b, "p_two_sided": round(p, 4)}


# --- logging and the test lock --------------------------------------------------
def _git(*args):
    try:
        return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    except Exception:
        return ""


def _log(entry: dict):
    P5.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(LOG) if LOG.exists() else pd.DataFrame()
    df = pd.concat([df, pd.DataFrame([entry])], ignore_index=True)
    df.to_csv(LOG, index=False)


def _set_status(call_id: str, status: str, ba=None):
    df = pd.read_csv(LOG)
    df.loc[df.call_id == call_id, "status"] = status
    if ba is not None:
        df.loc[df.call_id == call_id, "balanced_accuracy"] = ba
    df.to_csv(LOG, index=False)


def check_test_allowed(model: str, log_path: Path = None, split_path: Path = None, fit_results=None,
                       require_committed: bool = True):
    """Raises SystemExit if a test call for this model is not allowed."""
    log_path = log_path or LOG
    split_path = split_path or SPLIT
    fit_results = fit_results or NEEDS_COMMITTED.get(model, FIT_RESULTS)
    if not split_path.exists():
        raise SystemExit(f"test refused: {split_path} is missing (the split must be frozen)")
    if model not in TEST_MODELS:
        raise SystemExit(f"test refused: model '{model}' is not named in results/phase5/protocol.md ({TEST_MODELS})")
    if require_committed:
        for fit_result in fit_results:
            if not fit_result.exists():
                raise SystemExit(f"test refused: fitting is not finished ({fit_result.name} missing)")
            try:
                rel = str(fit_result.relative_to(ROOT))
            except ValueError:
                rel = str(fit_result)
            if not _git("ls-files", rel) or _git("status", "--porcelain", rel):
                raise SystemExit(f"test refused: {rel} must be committed, unchanged, before any test call")
    if log_path.exists():
        log = pd.read_csv(log_path)
        prev = log[(log.model == model) & (log.side == "test") & (log.status != "crashed_before_score")]
        if len(prev):
            raise SystemExit(f"test refused: model '{model}' was already scored on test ({prev.timestamp.iloc[0]})")


def model_theta(model: str):
    from weights import SHIU
    if model == "shiu":
        return None, dict(SHIU)
    if model in ("fit5", "fit5_low"):
        th = json.load(open(FIT_RESULT if model == "fit5" else FIT_RESULT_LOW))["theta"]
        return tuple(sorted(th.items())), th
    raise SystemExit(f"unknown model {model}")


def predict_and_classify(model: str, side: str, workers: int = 4) -> pd.DataFrame:
    from predict import Predictor, SCORE_SEEDS, load_rows
    rows = load_rows(side)
    key, _ = model_theta(model)
    with Predictor(rows, "whole", workers) as p:
        res = p.run([key], SCORE_SEEDS)[0]
    out = rows[["exp_id", "group", "split_group", "side", "outcome_sign", "stim_cell_type", "readout_cell_type"]].merge(res, on="exp_id")
    cls = [classify(d) for d in out.delta_hz]
    out["pred_sign"] = [c[0] for c in cls]
    out["mean_delta_hz"] = [round(c[1], 4) for c in cls]
    out["p"] = [c[2] for c in cls]
    out["stim_mean_hz"] = [round(float(np.mean(x)), 4) for x in out.stim_hz]
    out["ctrl_mean_hz"] = [round(float(np.mean(x)), 4) for x in out.ctrl_hz]
    for c in ("stim_hz", "ctrl_hz", "delta_hz"):
        out[c] = [";".join(f"{v:g}" for v in x) for x in out[c]]
    return out


def out_name(model: str, side: str) -> Path:
    if model == "shiu" and side == "train":
        return P5 / "baseline_train.csv"
    return P5 / f"{model}_{side}.csv"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model")
    ap.add_argument("--side", default="train", choices=["train"])
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--compare", nargs=2, metavar=("A", "B"))
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()

    if a.compare:
        A, B = (pd.read_csv(out_name(m, "test")) for m in a.compare)
        res = {"a": a.compare[0], "b": a.compare[1], "bootstrap": bootstrap_difference(A, B), "sign_test": sign_test(A, B)}
        bs, st = res["bootstrap"], res["sign_test"]
        res["improvement"] = bool(bs["ci95_low"] > 0 and st["p_two_sided"] < 0.05)
        json.dump(res, open(P5 / f"test_comparison_{a.compare[0]}_vs_{a.compare[1]}.json", "w"), indent=1)
        print(json.dumps(res, indent=1))
        return

    side = "test" if a.test else a.side
    if a.test:
        check_test_allowed(a.model)
    call_id = f"{a.model}-{side}-{dt.datetime.now().strftime('%Y%m%dT%H%M%S')}"
    _log({"call_id": call_id, "timestamp": dt.datetime.now().isoformat(timespec="seconds"), "model": a.model,
          "side": side, "git_head": _git("rev-parse", "HEAD"), "status": "crashed_before_score", "balanced_accuracy": None})
    pred = predict_and_classify(a.model, side, a.workers)
    path = out_name(a.model, side)
    pred.to_csv(path, index=False)
    s = summarize(pred)
    s.update(model=a.model, side=side, call_id=call_id)
    scores = P5 / ("test_scores.json" if a.test else "train_scores.json")
    allsc = json.load(open(scores)) if scores.exists() else {}
    allsc[a.model] = s
    json.dump(allsc, open(scores, "w"), indent=1)
    if a.test:
        tbl = P5 / "test_scores.csv"
        flat = {k: v for k, v in s.items() if k not in ("confusion", "per_paper")}
        old = pd.read_csv(tbl) if tbl.exists() else pd.DataFrame()
        pd.concat([old, pd.DataFrame([flat])], ignore_index=True).to_csv(tbl, index=False)
    _set_status(call_id, "scored", s["balanced_accuracy"])
    print(f"[score] {a.model} on {side}: balanced accuracy {s['balanced_accuracy']} over {s['n_rows']} rows; "
          f"recall +1 {s['recall_+1']}, 0 {s['recall_+0']}, -1 {s['recall_-1']}")
    print(confusion(pred.outcome_sign, pred.pred_sign).to_string())
    print(f"wrote {path.relative_to(ROOT)} and {scores.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
