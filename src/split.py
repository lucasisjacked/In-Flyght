"""Phase 4, step 5: train/test split of the benchmark.

Rule (fixed before any fitting, and without looking at any model output):
- Rows are grouped so related experiments land on the same side:
    franconville2018: by stimulated cell type (all pairs that activate the same type)
    shiu2022:         by recorded neuron (sugar/water/bitter/optogenetic rows for one neuron)
    hampel2015:       whole paper is one group (one small circuit)
    shiu2024:         Fig. 2 screen rows: one group per stimulated cell type;
                      the other rows: one group per figure (Fig. 3 sucrose
                      interaction rows; Fig. 5 aBN1 rows). Changed 2026-11-26,
                      before freezing, when the 106 screen rows were added
                      (a single group would have put all of them on one side).
- Within each paper, groups are shuffled with a fixed seed and assigned to the
  test set until about 30% of that paper's usable rows are held out. Papers
  that are a single group go to train or test by the same random draw,
  weighted so that the overall held-out share stays near 30%.
- Seed choice, fixed in advance and using only outcome labels (never model
  output): seeds 0, 1, 2, ... are tried in order and the first one is kept
  whose split holds out 25-35% of usable rows and 25-40% of the usable rows
  of each outcome class (+1, 0, -1). This keeps every class scorable on the
  test set and leaves most of each class for fitting. (The 40% upper bound
  was added 2026-11-26, before freezing: without it seed 0 put 10 of the 14
  -1 rows in test, leaving 4 to fit on. Only label counts were looked at.)
- Rows flagged calibration=True (the kind of result Shiu et al. used to pick
  w_syn) always go to train.
- Every row gets a side, including rows not yet usable; scoring uses only
  usable == "yes" rows.

`python3 src/split.py` writes benchmark/split_proposed.csv. The split is frozen
only by `python3 src/split.py --freeze`, which writes benchmark/split.csv with
the date, after Lucas's spot check. Never re-freeze after fitting has started.
"""
import argparse
import datetime as dt
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
BENCH = ROOT / "benchmark" / "experiments.csv"
TEST_SHARE = 0.30


def group_key(r):
    if r.group == "franconville2018":
        return f"franconville2018|stim={r.stim_cell_type.split(' (')[0]}"
    if r.group == "shiu2022":
        return f"shiu2022|readout={r.readout_cell_type}"
    if r.group == "shiu2024":
        if r.source_key.startswith("shiu2024_screen:"):
            return f"shiu2024|screen|stim={r.stim_cell_type}"
        return f"shiu2024|figure={r.figure.split()[1].rstrip(',')[0]}"   # 'Fig. 3d' -> '3'
    return r.group


def make_split(df, seed):
    rng = np.random.default_rng(seed)
    df = df.copy()
    df["split_group"] = [group_key(r) for r in df.itertuples()]
    df["side"] = "train"
    usable = df.usable == "yes"
    for paper, d in df.groupby("group"):
        groups = d.split_group.unique()
        n_use = int((d.usable == "yes").sum())
        if len(groups) == 1:
            # single-group paper: test with probability TEST_SHARE
            if rng.random() < TEST_SHARE:
                df.loc[d.index, "side"] = "test"
            continue
        order = rng.permutation(groups)
        held = 0
        for g in order:
            idx = d.index[d.split_group == g]
            g_use = int(usable[idx].sum())
            if held + g_use > TEST_SHARE * n_use * 1.15 and held > 0:
                continue
            df.loc[idx, "side"] = "test"
            held += g_use
            if held >= TEST_SHARE * n_use:
                break
    df.loc[df.calibration.astype(bool), "side"] = "train"
    return df


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--freeze", action="store_true")
    a = ap.parse_args()
    bench = pd.read_csv(BENCH)
    for seed in range(1000):
        df = make_split(bench, seed)
        u = df[df.usable == "yes"]
        share = (u.side == "test").mean()
        per_class = u.groupby("outcome_sign").side.apply(lambda x: (x == "test").mean())
        if 0.25 <= share <= 0.35 and (per_class >= 0.25).all() and (per_class <= 0.40).all():
            break
    else:
        raise SystemExit("no seed in 0-999 meets the stratification rule")
    print(f"seed {seed}: test share {share:.2f}; per-class test share {per_class.round(2).to_dict()}")
    cols = ["exp_id", "group", "split_group", "side", "usable", "calibration", "outcome_sign"]
    u = df[df.usable == "yes"]
    print(u.groupby(["group", "side"]).size().unstack(fill_value=0).to_string())
    print(f"usable rows: {len(u)}; test share {(u.side == 'test').mean():.2f}; "
          f"test outcome signs {u[u.side == 'test'].outcome_sign.value_counts().to_dict()}; "
          f"train outcome signs {u[u.side == 'train'].outcome_sign.value_counts().to_dict()}")
    if a.freeze:
        out = ROOT / "benchmark" / "split.csv"
        if out.exists():
            raise SystemExit("benchmark/split.csv already exists: the split is frozen and must not change")
        df[cols].assign(frozen_on=dt.date.today().isoformat(), seed=seed).to_csv(out, index=False)
        print("FROZE", out)
    else:
        df[cols].to_csv(ROOT / "benchmark" / "split_proposed.csv", index=False)
        print("wrote benchmark/split_proposed.csv (proposal, not frozen)")


if __name__ == "__main__":
    main()
