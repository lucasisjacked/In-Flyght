"""The readout rule, balanced accuracy, and the comparison between models.

A model calls a row +1 if the readout rate rises by at least 2 Hz (p < 0.01
over trials), -1 if it falls by at least 2 Hz (p < 0.01), and 0 otherwise.

A model counts as better than Shiu's weights only if both hold: the 95%
bootstrap interval of the balanced-accuracy difference is above 0, and an exact
sign test gives p < 0.05. This rule was fixed before testing.

    python3 -m in_flyght.score              # the results table from the saved test predictions
    python3 -m in_flyght.score v2_test.csv  # balanced accuracy of a file written by predict
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
PREDICTIONS = ROOT / "benchmark" / "test_predictions.csv"
MIN_DELTA_HZ = 2.0
ALPHA = 0.01
CLASSES = (1, 0, -1)
FITTED = ("fit5", "fit5_low", "v1", "v2")


def classify(delta_trials) -> tuple[int, float, float]:
    """(+1 / 0 / -1, mean change in Hz, p) for per-trial differences stimulus - control."""
    d = np.asarray(delta_trials, dtype=float)
    m = float(d.mean())
    if np.all(d == 0):
        return 0, 0.0, 1.0
    sd = float(d.std(ddof=1)) if d.size > 1 else 0.0
    if sd <= 1e-9 * max(1.0, abs(m)):     # all differences equal: zero variance
        p = 0.0
    else:
        p = float(stats.ttest_1samp(d, 0.0).pvalue)    # paired t-test on the differences
    if m >= MIN_DELTA_HZ and p < ALPHA:
        return 1, m, p
    if m <= -MIN_DELTA_HZ and p < ALPHA:
        return -1, m, p
    return 0, m, p


def balanced_accuracy(y_true, y_pred) -> float:
    """Mean recall over the classes present in y_true."""
    y_true, y_pred = np.asarray(y_true), np.asarray(y_pred)
    rec = [np.mean(y_pred[y_true == c] == c) for c in CLASSES if np.any(y_true == c)]
    return float(np.mean(rec)) if rec else float("nan")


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
    lo, hi = np.percentile(diffs, [2.5, 97.5])
    return {"difference": balanced_accuracy(y, pa) - balanced_accuracy(y, pb), "low": float(lo), "high": float(hi)}


def sign_test(a: pd.DataFrame, b: pd.DataFrame):
    m = a[["exp_id", "outcome_sign", "pred_sign"]].merge(b[["exp_id", "pred_sign"]], on="exp_id", suffixes=("_a", "_b"))
    ra, rb = m.pred_sign_a == m.outcome_sign, m.pred_sign_b == m.outcome_sign
    only_a, only_b = int((ra & ~rb).sum()), int((rb & ~ra).sum())
    p = float(stats.binomtest(only_a, only_a + only_b, 0.5).pvalue) if only_a + only_b else 1.0
    return {"differ": int((m.pred_sign_a != m.pred_sign_b).sum()), "only_a": only_a, "only_b": only_b, "p": p}


def report(predictions: Path = PREDICTIONS):
    d = pd.read_csv(predictions)
    sets = (("all", d), ("first", d[d.source == "first"]), ("round2", d[d.source == "round2"]))
    print("balanced accuracy on the test rows")
    print(f"{'model':10s}" + "".join(f"{f'{name} ({len(x)})':>14s}" for name, x in sets))
    for m in ("shiu",) + FITTED:
        print(f"{m:10s}" + "".join(f"{balanced_accuracy(x.outcome_sign, x[f'pred_{m}']):14.3f}" for _, x in sets))
    print("\nagainst Shiu's weights, all rows")
    ref = d[["exp_id", "split_group", "outcome_sign", "pred_shiu"]].rename(columns={"pred_shiu": "pred_sign"})
    for m in FITTED:
        a = d[["exp_id", "split_group", "outcome_sign", f"pred_{m}"]].rename(columns={f"pred_{m}": "pred_sign"})
        bs, st = bootstrap_difference(a, ref), sign_test(a, ref)
        print(f"{m:10s} difference {bs['difference']:+.3f}, 95% interval {bs['low']:+.3f} to {bs['high']:+.3f}, "
              f"{st['differ']} calls differ, {st['only_a']} only {m} right, {st['only_b']} only Shiu right, p = {st['p']:.3f}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file", nargs="?", help="a CSV written by in_flyght.predict")
    a = ap.parse_args()
    if a.file is None:
        report()
        return
    d = pd.read_csv(a.file)
    print(f"balanced accuracy {balanced_accuracy(d.outcome_sign, d.pred_sign):.4f} over {len(d)} rows")


if __name__ == "__main__":
    main()
