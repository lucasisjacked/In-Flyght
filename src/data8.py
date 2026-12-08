"""Phase 7 version 2: the training rows (Phase 4 train + round-2 train).

Train rows only. This module refuses to load any test row, of Phase 4 or of
round 2 (benchmark/split.csv and benchmark/split_round2.csv); a test call
needs Lucas's explicit permission and a dated protocol amendment first.

Round-2 rows are run like Phase 4 rows: 150 Hz Poisson input on the row's
stimulated neurons, background drive on the readout neurons, control = the same
run without the stimulus. The `interaction` flag of the round-2 table is
ignored (it was set by a text match, none of the rows is a sugar-plus-second-set
interaction in Phase 4's sense): every round-2 row is one stimulated set.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from predict import STIM_HZ, _ids, load_rows  # noqa: E402


def round2_train_rows() -> pd.DataFrame:
    r = pd.read_csv(ROOT / "benchmark" / "round2" / "experiments_round2.csv")
    s = pd.read_csv(ROOT / "benchmark" / "split_round2.csv")[["exp_id", "side", "split_group"]]
    d = r.merge(s, on="exp_id")
    d = d[(d.usable == "yes") & (d.side == "train")].copy()
    d["outcome_sign"] = d.outcome_sign.astype(int)
    d["calibration"] = d.calibration.astype(bool)
    d["interaction"] = False
    d["stim"] = [((_ids(x), STIM_HZ),) for x in d.stim_flywire_ids]
    d["ctrl"] = [() for _ in range(len(d))]
    d["readout"] = [_ids(x) for x in d.readout_flywire_ids]
    d["source"] = "round2"
    return d.reset_index(drop=True)


def load_rows8(side: str = "train", which: str = "all") -> pd.DataFrame:
    """which: 'phase4', 'round2' or 'all'. Only side='train' is allowed."""
    if side != "train":
        raise SystemExit("src/data8.py loads train rows only (no test rows, Phase 4 or round 2)")
    parts = []
    if which in ("phase4", "all"):
        p4 = load_rows("train")
        p4["source"] = "phase4"
        p4["calibration"] = p4.calibration.astype(bool)
        parts.append(p4)
    if which in ("round2", "all"):
        parts.append(round2_train_rows())
    d = pd.concat(parts, ignore_index=True)
    assert (d.outcome_sign.isin([1, 0, -1])).all()
    return d


if __name__ == "__main__":
    d = load_rows8()
    print(len(d), d.source.value_counts().to_dict(), d.outcome_sign.value_counts().sort_index().to_dict(),
          "papers:", d.group.nunique(), "calibration rows:", int(d.calibration.sum()))
