"""Benchmark rows with their stimulated and readout neurons.

Two sets: `first` (benchmark/experiments.csv, split in split.csv) and `round2`
(experiments_round2.csv, split in split_round2.csv). The splits were fixed
before any model was fitted.
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
BENCH = ROOT / "benchmark"
STIM_HZ = 150.0


def _ids(s) -> tuple:
    return tuple(sorted(int(i) for i in str(s).split(";") if i))


def _v630_map():
    m = {}
    for name in ("id_map_v630_to_v783.csv", "id_map_v630_to_v783_benchmark.csv"):
        d = pd.read_csv(BENCH / name)
        m.update(dict(zip(d.v630_id.astype("int64"), d.v783_best.astype("int64"))))
    return m


def _first(side: str) -> pd.DataFrame:
    bench = pd.read_csv(BENCH / "experiments.csv")
    split = pd.read_csv(BENCH / "split.csv")[["exp_id", "side", "split_group"]]
    d = bench.merge(split, on="exp_id", how="left")
    assert d.side.notna().all()
    d = d[(d.usable == "yes") & (d.side == side)].copy()
    sets = json.load(open(BENCH / "shiu_v630_sets.json"))
    m = _v630_map()
    sugar = {m.get(int(i), int(i)) for i in sets["neu_sugar"]}
    others = {k: {m.get(int(i), int(i)) for i in sets[k]} for k in ("neu_bitter", "neu_ir94e")}
    stim, ctrl = [], []
    for r in d.itertuples():
        s = _ids(r.stim_flywire_ids)
        if r.interaction:   # sugar neurons plus bitter or Ir94e neurons; the control is sugar alone
            sug = tuple(sorted(set(s) & sugar))
            oth = tuple(sorted(set(s) - sugar))
            assert sug and oth, r.exp_id
            assert any(set(oth) == o for o in others.values()), f"{r.exp_id}: second set is not bitter or Ir94e"
            key = r.source_key
            rate = 50.0 if "50 mM" in key else 200.0 if "1 M" in key else STIM_HZ
            assert r.group == "shiu2022" or ("50 mM" in key or "1 M" in key), r.exp_id
            stim.append(((sug, rate), (oth, STIM_HZ)))
            ctrl.append(((sug, rate),))
        else:
            stim.append(((s, STIM_HZ),))
            ctrl.append(())
    d["stim"] = stim
    d["ctrl"] = ctrl
    d["readout"] = [_ids(x) for x in d.readout_flywire_ids]
    d["source"] = "first"
    d["calibration"] = d.calibration.astype(bool)
    return d.reset_index(drop=True)


def _round2(side: str) -> pd.DataFrame:
    r = pd.read_csv(BENCH / "experiments_round2.csv")
    s = pd.read_csv(BENCH / "split_round2.csv")[["exp_id", "side", "split_group"]]
    d = r.merge(s, on="exp_id")
    d = d[(d.usable == "yes") & (d.side == side)].copy()
    d["outcome_sign"] = d.outcome_sign.astype(int)
    d["calibration"] = d.calibration.astype(bool)
    d["interaction"] = False          # every round-2 row is one stimulated set
    d["stim"] = [((_ids(x), STIM_HZ),) for x in d.stim_flywire_ids]
    d["ctrl"] = [() for _ in range(len(d))]
    d["readout"] = [_ids(x) for x in d.readout_flywire_ids]
    d["source"] = "round2"
    return d.reset_index(drop=True)


def load_rows(side: str, which: str = "all") -> pd.DataFrame:
    """side: 'train' or 'test'. which: 'first', 'round2' or 'all'."""
    assert side in ("train", "test") and which in ("first", "round2", "all")
    parts = []
    if which in ("first", "all"):
        parts.append(_first(side))
    if which in ("round2", "all"):
        parts.append(_round2(side))
    d = pd.concat(parts, ignore_index=True)
    assert d.outcome_sign.isin([1, 0, -1]).all() and d.exp_id.is_unique
    return d
