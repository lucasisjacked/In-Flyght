"""Phase 7: extra metrics for comparing models on the same rows.

These are SECONDARY to balanced accuracy, which stays the primary score (see
results/phase7/protocol.md, Amendment 1). They exist because balanced accuracy
throws information away: it counts only whether the thresholded call (+1 / 0 / -1)
is right, it ignores false calls inside a class, it treats +1 vs -1 the same as
+1 vs 0, and it depends on the 2 Hz / p < 0.01 cutoffs. With 4 held-out -1 rows,
one row moves it by about 8 points.

Input: per-row result tables as written by src/score.py and src/fit7.py, with at
least exp_id, split_group, outcome_sign, pred_sign, mean_delta_hz. When several
files are given the rows are restricted to exp_ids present in all of them.

  python3 src/metrics7.py results/phase5/baseline_train.csv results/phase5/fit5_train.csv \
      --names shiu fit5 --out results/phase7/secondary_metrics_train.csv

The first file is the reference; every later model gets its difference from it
with a 95% interval from resampling split groups (the same scheme as
src/score.py bootstrap_difference).

This tool refuses test-side rows. A test result is produced only by src/score.py
after Lucas gives explicit permission; adding these metrics to that path is a
separate, later step.

Metrics
  balanced_accuracy                 primary score (unchanged), for reference
  balanced_accuracy_alt_minus1_rule same, with a -1 call on a Fig. 2 screen row counted as 0
                                    (behavior alone cannot show inhibition there)
  accuracy, recall_+1/0/-1          plain accuracy and per-class recall
  macro_f1, mcc                     precision-aware: a model that calls -1 too often loses here
  quadratic_weighted_kappa          ordinal: +1 vs -1 costs 4x as much as +1 vs 0
  opposite_sign_errors              rows where the true +1 or -1 is called the other way (count)
  auc_macro, auc_+1_vs_rest, auc_-1_vs_rest, auc_0_vs_rest
                                    threshold-free: rank of the mean change in Hz (Delta for +1,
                                    -Delta for -1, -|Delta| for 0); independent of the 2 Hz and p cutoffs
  spearman_delta_vs_sign            rank correlation of mean Delta (Hz) with the true sign
  size correlation (separate table) within one paper, Spearman of mean Delta with the measured effect
                                    size, for papers with at least 8 sized rows and 3 distinct sizes
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from score import CLASSES, balanced_accuracy  # noqa: E402

SPLIT = ROOT / "benchmark" / "split.csv"
EXPERIMENTS = ROOT / "benchmark" / "experiments.csv"


# --- single-model metrics on arrays -----------------------------------------------
def _conf(y, yh):
    return np.array([[np.sum((y == i) & (yh == j)) for j in CLASSES] for i in CLASSES], dtype=float)


def macro_f1(y, yh) -> float:
    f = []
    for c in CLASSES:
        if not np.any(y == c):
            continue
        tp, pp, ap = np.sum((y == c) & (yh == c)), np.sum(yh == c), np.sum(y == c)
        prec, rec = (tp / pp if pp else 0.0), tp / ap
        f.append(0.0 if prec + rec == 0 else 2 * prec * rec / (prec + rec))
    return float(np.mean(f))


def mcc(y, yh) -> float:
    """Multiclass Matthews correlation coefficient."""
    c = _conf(y, yh)
    s, t, p, tr = c.sum(), c.sum(1), c.sum(0), np.trace(c)
    den = np.sqrt((s * s - np.sum(p * p)) * (s * s - np.sum(t * t)))
    return float((tr * s - np.sum(p * t)) / den) if den > 0 else 0.0


def quadratic_weighted_kappa(y, yh) -> float:
    c = _conf(y, yh)
    e = np.outer(c.sum(1), c.sum(0)) / c.sum()
    idx = np.array(CLASSES, dtype=float)
    w = (idx[:, None] - idx[None, :]) ** 2 / 4.0
    den = np.sum(w * e)
    return float(1 - np.sum(w * c) / den) if den > 0 else float("nan")


def auc_per_class(y, d) -> dict:
    """One-vs-rest ROC AUC from the mean change in Hz (rank based; ties get average ranks)."""
    score = {1: d, -1: -d, 0: -np.abs(d)}
    out = {}
    for c in CLASSES:
        pos = y == c
        n_pos, n_neg = int(pos.sum()), int((~pos).sum())
        if n_pos == 0 or n_neg == 0:
            out[c] = float("nan")
            continue
        r = stats.rankdata(score[c])
        out[c] = float((r[pos].sum() - n_pos * (n_pos + 1) / 2) / (n_pos * n_neg))
    return out


def spearman(a, b) -> float:
    if np.ptp(a) == 0 or np.ptp(b) == 0:
        return float("nan")
    return float(stats.spearmanr(a, b).statistic)


def metric_dict(y, yh, d, screen) -> dict:
    yb = yh.copy()
    yb[screen & (yb == -1)] = 0
    auc = auc_per_class(y, d)
    out = {
        "balanced_accuracy": balanced_accuracy(y, yh),
        "balanced_accuracy_alt_minus1_rule": balanced_accuracy(y, yb),
        "accuracy": float(np.mean(y == yh)),
    }
    for c in CLASSES:
        out[f"recall_{c:+d}"] = float(np.mean(yh[y == c] == c)) if np.any(y == c) else float("nan")
    out.update({
        "macro_f1": macro_f1(y, yh),
        "mcc": mcc(y, yh),
        "quadratic_weighted_kappa": quadratic_weighted_kappa(y, yh),
        "opposite_sign_errors": float(np.sum((y * yh) == -1)),
        "auc_macro": float(np.nanmean(list(auc.values()))) if not all(np.isnan(v) for v in auc.values()) else float("nan"),
        "auc_+1_vs_rest": auc[1], "auc_-1_vs_rest": auc[-1], "auc_0_vs_rest": auc[0],
        "spearman_delta_vs_sign": spearman(d, y),
    })
    return out


def size_correlations(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for g, x in df.dropna(subset=["outcome_size"]).groupby("group"):
        if len(x) >= 8 and x.outcome_size.nunique() >= 3:
            rows.append({"group": g, "n": len(x), "spearman_delta_vs_size": spearman(x.mean_delta_hz.to_numpy(), x.outcome_size.to_numpy())})
    return pd.DataFrame(rows, columns=["group", "n", "spearman_delta_vs_size"])


# --- loading ----------------------------------------------------------------------
def load(path: Path) -> pd.DataFrame:
    d = pd.read_csv(path)
    need = {"exp_id", "split_group", "group", "outcome_sign", "pred_sign", "mean_delta_hz"}
    if need - set(d.columns):
        sys.exit(f"{path}: missing columns {sorted(need - set(d.columns))}")
    e = pd.read_csv(EXPERIMENTS, usecols=["exp_id", "source_key", "outcome_size"])
    e["screen"] = e.source_key.astype(str).str.startswith("shiu2024_screen")
    d = d.drop(columns=[c for c in ("outcome_size", "screen") if c in d], errors="ignore")
    d = d.merge(e[["exp_id", "outcome_size", "screen"]], on="exp_id", how="left")
    d["screen"] = d.screen.fillna(False).astype(bool)
    return d


def refuse_test_rows(frames: dict):
    split = pd.read_csv(SPLIT)
    test_ids = set(split.loc[split.side == "test", "exp_id"])
    for name, d in frames.items():
        hit = sorted(set(d.exp_id) & test_ids)
        if hit:
            sys.exit(f"{name} contains {len(hit)} test-side rows (e.g. {hit[:3]}). This tool does not score the test set: "
                     "a test result comes only from src/score.py after Lucas's explicit permission.")


# --- paired comparison --------------------------------------------------------------
def bootstrap_differences(ref: pd.DataFrame, other: pd.DataFrame, n_boot: int, seed: int = 0) -> pd.DataFrame:
    m = ref.merge(other[["exp_id", "pred_sign", "mean_delta_hz"]], on="exp_id", suffixes=("", "_b"))
    groups = m.split_group.unique()
    by_group = {g: m.index[m.split_group == g].to_numpy() for g in groups}
    y = m.outcome_sign.to_numpy()
    scr = m.screen.to_numpy()
    ya, da = m.pred_sign.to_numpy(), m.mean_delta_hz.to_numpy()
    yb, db = m.pred_sign_b.to_numpy(), m.mean_delta_hz_b.to_numpy()
    obs_a, obs_b = metric_dict(y, ya, da, scr), metric_dict(y, yb, db, scr)
    rng = np.random.default_rng(seed)
    draws = {k: [] for k in obs_a}
    for _ in range(n_boot):
        idx = np.concatenate([by_group[g] for g in rng.choice(groups, size=groups.size, replace=True)])
        ra = metric_dict(y[idx], ya[idx].copy(), da[idx], scr[idx])
        rb = metric_dict(y[idx], yb[idx].copy(), db[idx], scr[idx])
        for k in draws:
            draws[k].append(ra[k] - rb[k])
    rows = []
    for k in obs_a:
        v = np.asarray(draws[k], dtype=float)
        ok = v[~np.isnan(v)]
        lo, hi = (np.percentile(ok, [2.5, 97.5]) if ok.size > n_boot * 0.5 else (float("nan"), float("nan")))
        rows.append({"metric": k, "reference_minus_other": obs_a[k] - obs_b[k], "ci95_low": lo, "ci95_high": hi})
    return pd.DataFrame(rows)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("files", nargs="+", type=Path)
    ap.add_argument("--names", nargs="+")
    ap.add_argument("--n-boot", type=int, default=2000)
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    names = a.names or [p.stem for p in a.files]
    if len(names) != len(a.files):
        sys.exit("--names needs one name per file")
    frames = {n: load(p) for n, p in zip(names, a.files)}
    refuse_test_rows(frames)
    common = set.intersection(*[set(d.exp_id) for d in frames.values()])
    frames = {n: d[d.exp_id.isin(common)].sort_values("exp_id").reset_index(drop=True) for n, d in frames.items()}
    print(f"{len(common)} rows common to {', '.join(names)}")

    table = pd.DataFrame({n: metric_dict(d.outcome_sign.to_numpy(), d.pred_sign.to_numpy().copy(), d.mean_delta_hz.to_numpy(), d.screen.to_numpy())
                          for n, d in frames.items()})
    print(table.round(3).to_string())
    for n, d in frames.items():
        sc = size_correlations(d)
        if len(sc):
            print(f"\neffect-size correlation, {n}:\n" + sc.round(3).to_string(index=False))
    first = names[0]
    diffs = []
    for n in names[1:]:
        df = bootstrap_differences(frames[first], frames[n], a.n_boot)
        df.insert(0, "other", n)
        diffs.append(df)
        print(f"\n{first} minus {n} (95% interval, {a.n_boot} resamples of split groups):\n" + df.drop(columns="other").round(3).to_string(index=False))
    if a.out:
        out = table.reset_index(names="metric")
        if diffs:
            out = out.merge(pd.concat(diffs), on="metric", how="left")
        out.to_csv(a.out, index=False)
        print(f"\nwrote {a.out}")


if __name__ == "__main__":
    main()
