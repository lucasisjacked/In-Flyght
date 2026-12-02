"""Phase 6: train/test split for the round-2 rows (the Phase 7 training data).

Same rule as src/split.py (Phase 4), fixed before any model has seen these rows
and using only labels, never model output:
- Rows are grouped so related experiments land on the same side: one group per
  paper, except papers with more than 12 rows, which get one group per
  stimulated cell type (Jeanne 2018 is 40 rows from one stimulated PN class
  per glomerulus; a single group would put all of it on one side).
- Within a paper, groups are shuffled with a fixed seed and sent to test until
  about 30% of the paper's rows are held out. Single-group papers go to test
  with probability 0.30.
- Seeds 0, 1, 2, ... are tried in order; the first whose split holds out
  25-35% of the rows and 25-40% of the rows of each class (+1, 0, -1) is kept.
- The existing benchmark/split.csv (Phase 4 rows) is not touched. These rows
  get their own file, benchmark/split_round2.csv, once frozen.

Input: a CSV with the Phase 4 columns exp_id, group (paper), stim_cell_type,
outcome_sign, usable (only usable == "yes" rows are split). Dry run on the raw
extraction table (no FlyWire IDs yet):

  python3 src/split6.py --dry-run benchmark/round2/rows_part1.csv

Real run, on the mapped table (after mapping):

  python3 src/split6.py benchmark/round2/experiments_round2.csv           # writes the proposal
  python3 src/split6.py benchmark/round2/experiments_round2.csv --freeze  # freezes it

Never re-freeze after any fit has used these rows.
"""
import argparse
import datetime as dt
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
TEST_SHARE = 0.30
BIG_PAPER = 12


def load(path: Path, dry_run: bool) -> pd.DataFrame:
    d = pd.read_csv(path)
    if dry_run:      # raw extraction table: keep the `yes` rows, map its column names to Phase 4's
        d = d[d.include == "yes"].rename(columns={"row_id": "exp_id", "paper_key": "group"}).copy()
        d["usable"] = "yes"
    d = d[(d.usable == "yes") & d.outcome_sign.notna()].copy()
    d["outcome_sign"] = d.outcome_sign.astype(int)
    d["stim_type"] = d.stim_cell_type.astype(str).str.split(" \\(").str[0].str[:60]
    n = d.groupby("group").exp_id.transform("size")
    d["split_group"] = np.where(n > BIG_PAPER, d.group + "|stim=" + d.stim_type, d.group)
    return d.reset_index(drop=True)


def make_split(df: pd.DataFrame, seed: int) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    df = df.copy()
    df["side"] = "train"
    for _, d in df.groupby("group"):
        groups = d.split_group.unique()
        n = len(d)
        if len(groups) == 1:
            if rng.random() < TEST_SHARE:
                df.loc[d.index, "side"] = "test"
            continue
        held = 0
        for g in rng.permutation(groups):
            idx = d.index[d.split_group == g]
            if held + len(idx) > TEST_SHARE * n * 1.15 and held > 0:
                continue
            df.loc[idx, "side"] = "test"
            held += len(idx)
            if held >= TEST_SHARE * n:
                break
    return df


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("table")
    ap.add_argument("--dry-run", action="store_true", help="raw extraction table; never freezes")
    ap.add_argument("--freeze", action="store_true")
    a = ap.parse_args()
    if a.dry_run and a.freeze:
        raise SystemExit("--dry-run cannot freeze")
    df = load(Path(a.table), a.dry_run)
    for seed in range(1000):
        s = make_split(df, seed)
        share = (s.side == "test").mean()
        per_class = s.groupby("outcome_sign").side.apply(lambda x: (x == "test").mean())
        if 0.25 <= share <= 0.35 and len(per_class) == 3 and (per_class >= 0.25).all() and (per_class <= 0.40).all():
            break
    else:
        raise SystemExit("no seed in 0-999 meets the stratification rule")
    print(f"seed {seed}: {len(s)} rows, test share {share:.2f}; per-class test share {per_class.round(2).to_dict()}")
    print("train", s[s.side == "train"].outcome_sign.value_counts().sort_index().to_dict(),
          "test", s[s.side == "test"].outcome_sign.value_counts().sort_index().to_dict())
    print(f"papers: {s.group.nunique()}; papers with test rows: {s[s.side == 'test'].group.nunique()}")
    cols = ["exp_id", "group", "split_group", "side", "outcome_sign"]
    if a.dry_run:
        print("dry run: nothing written")
    elif a.freeze:
        out = ROOT / "benchmark" / "split_round2.csv"
        if out.exists():
            raise SystemExit("benchmark/split_round2.csv already exists: frozen, must not change")
        s[cols].assign(usable="yes", calibration=False, frozen_on=dt.date.today().isoformat(), seed=seed).to_csv(out, index=False)
        print("FROZE", out)
    else:
        s[cols].to_csv(ROOT / "benchmark" / "split_round2_proposed.csv", index=False)
        print("wrote benchmark/split_round2_proposed.csv (proposal, not frozen)")


if __name__ == "__main__":
    main()
