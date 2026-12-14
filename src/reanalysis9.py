"""Phase 9: the one reanalysis fixed in results/phase9/protocol_reanalysis.md.

Reads only the saved per-row final-test files. Refuses to run unless the protocol and the permission
record are committed and unchanged. Every comparison named in the protocol is printed and saved.

  python3 -I src/reanalysis9.py        # writes results/phase9/reanalysis/
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
FT = ROOT / "results/phase7/final_test"
OUT = ROOT / "results/phase9/reanalysis"
GUARD = ["results/phase9/protocol_reanalysis.md", "results/phase9/reanalysis_permission.json"]
N_BOOT, N_FLIP = 10_000, 200_000
CLASSES = (1, 0, -1)


def guard():
    st = subprocess.run(["git", "status", "--porcelain", "--"] + GUARD, cwd=ROOT, capture_output=True, text=True).stdout
    tracked = subprocess.run(["git", "ls-files", "--error-unmatch"] + GUARD, cwd=ROOT, capture_output=True)
    if st.strip() or tracked.returncode != 0:
        sys.exit("protocol or permission record is not committed unchanged; refusing to run")


def score(y, dlt):
    u = np.sign(dlt) * np.log1p(np.abs(dlt))
    return np.where(y == 1, u, np.where(y == -1, -u, -np.abs(u)))


def weights(y):
    w = np.zeros(len(y))
    present = [c for c in CLASSES if (y == c).any()]
    for c in present:
        w[y == c] = 1.0 / ((y == c).sum() * len(present))
    return w


def compare(ref, mod, label, alt_screen=False):
    y = ref.outcome_sign.values
    dr, dm = ref.mean_delta_hz.values.copy(), mod.mean_delta_hz.values.copy()
    if alt_screen:
        sc = ref.screen.values.astype(bool)
        dr[sc & (dr < 0)] = 0.0
        dm[sc & (dm < 0)] = 0.0
    d = score(y, dm) - score(y, dr)
    w = weights(y)
    stat = float((w * d).sum())
    groups = ref.split_group.values
    ug, inv = np.unique(groups, return_inverse=True)
    G = np.bincount(inv, weights=w * d, minlength=len(ug))               # per-group contribution (for flips)
    rng = np.random.default_rng(0)
    # bootstrap over groups: resample rows of whole groups, recompute the class-balanced mean
    idx_by_g = [np.where(inv == g)[0] for g in range(len(ug))]
    boots = np.empty(N_BOOT)
    for b in range(N_BOOT):
        pick = rng.integers(0, len(ug), len(ug))
        rows = np.concatenate([idx_by_g[g] for g in pick])
        yb, db = y[rows], d[rows]
        boots[b] = (weights(yb) * db).sum()
    lo, hi = np.percentile(boots, [2.5, 97.5])
    flips = rng.choice([-1.0, 1.0], size=(N_FLIP, len(ug)))
    perm = np.abs(flips @ G)
    p = (1 + (perm >= abs(stat) - 1e-12).sum()) / (1 + N_FLIP)
    per_class = {str(c): round(float(d[y == c].mean()), 4) for c in CLASSES if (y == c).any()}
    return dict(comparison=label, rows=int(len(y)), stat=round(stat, 4), ci_lo=round(float(lo), 4), ci_hi=round(float(hi), 4),
                p_perm=round(float(p), 4), share_rows_better=round(float((d > 1e-9).mean()), 3),
                share_rows_worse=round(float((d < -1e-9).mean()), 3), unweighted_mean_d=round(float(d.mean()), 4),
                per_class_mean_d=per_class)


def main():
    guard()
    m = {k: pd.read_csv(FT / f"{k}_test.csv").set_index("exp_id") for k in ("shiu", "v2", "v1", "fit5", "fit5_low")}
    ids = m["shiu"].index
    for k in m:
        assert m[k].index.equals(ids) and (m[k].outcome_sign.values == m["shiu"].outcome_sign.values).all(), k
    ref = m["shiu"]
    rows = []
    for k in ("v2", "v1", "fit5", "fit5_low"):
        rows.append(compare(ref, m[k], f"{k} vs shiu, all 94"))
    for k in ("v2", "v1", "fit5", "fit5_low"):
        for ts in ("phase4", "round2"):
            sel = ref.test_set == ts
            rows.append(compare(ref[sel], m[k][sel], f"{k} vs shiu, {ts} only (descriptive)"))
        rows.append(compare(ref, m[k], f"{k} vs shiu, all 94, negative change on screen rows counted as 0 (descriptive)", alt_screen=True))
    d = pd.DataFrame(rows)
    sec = d.comparison.isin([f"{k} vs shiu, all 94" for k in ("v1", "fit5", "fit5_low")])
    order = d[sec].p_perm.sort_values().index
    holm, prev = {}, 0.0
    for r, i in enumerate(order):
        prev = max(prev, min(1.0, d.loc[i, "p_perm"] * (3 - r))); holm[i] = round(prev, 4)
    d["p_holm_secondary"] = pd.Series(holm)
    OUT.mkdir(parents=True, exist_ok=True)
    d.to_csv(OUT / "reanalysis_results.csv", index=False)
    (OUT / "reanalysis_results.json").write_text(json.dumps(rows, indent=1))
    pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 95)
    print(d.drop(columns=["per_class_mean_d"]).to_string(index=False))
    print(); print(d[["comparison", "per_class_mean_d"]].head(4).to_string(index=False))


if __name__ == "__main__":
    main()
