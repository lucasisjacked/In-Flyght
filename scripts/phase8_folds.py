"""Version 2 prep: 3 cross-validation folds over the 194 train rows, by paper (every paper's rows
stay in one fold). Rule (fixed before any v2 fit; uses papers, row counts and labels only):
papers sorted by (rows desc, name); each goes to the fold with the fewest rows so far, ties to the
fold with the fewest -1 rows, then the lowest fold number. Output: results/phase7/v2/folds.csv
  python3 scripts/phase8_folds.py               # paper folds -> folds.csv
  python3 scripts/phase8_folds.py --scheme group  # same rule with split groups (stimulated cell type for big papers) as the unit -> folds_group.csv"""
import sys
from pathlib import Path
import pandas as pd
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from data8 import load_rows8  # noqa: E402

import argparse
ap = argparse.ArgumentParser(); ap.add_argument("--scheme", default="paper", choices=["paper", "group"]); A = ap.parse_args()
d = load_rows8("train", "all")
KEY = "group" if A.scheme == "paper" else "split_group"
g = d.groupby(KEY).agg(n=("exp_id", "size"), neg=("outcome_sign", lambda s: int((s == -1).sum()))).reset_index()
g = g.sort_values(["n", KEY], ascending=[False, True])
size, neg, fold_of = {1: 0, 2: 0, 3: 0}, {1: 0, 2: 0, 3: 0}, {}
for r in g.itertuples():
    f = min(size, key=lambda k: (size[k], neg[k], k))
    fold_of[getattr(r, KEY)] = f; size[f] += r.n; neg[f] += r.neg
out = d[["exp_id", "group", "split_group", "outcome_sign", "source"]].assign(fold=d[KEY].map(fold_of))
out.to_csv(ROOT / "results/phase7/v2" / ("folds.csv" if A.scheme == "paper" else "folds_group.csv"), index=False)
print(out.groupby("fold").agg(rows=("exp_id", "size"), papers=("group", "nunique"), pos=("outcome_sign", lambda s: int((s == 1).sum())),
      zero=("outcome_sign", lambda s: int((s == 0).sum())), neg=("outcome_sign", lambda s: int((s == -1).sum()))).to_string())
for f in (1, 2, 3):
    print(f, "papers:", out[out.fold == f].group.nunique(), "groups:", out[out.fold == f].split_group.nunique())
