"""Phase 6: train/test split for the round-2 rows (the Phase 7 training data).

Rule version 2 (2026-12-07, written before anything was frozen and before any
model saw these rows; uses labels and neuron sets only, never model output).
Version 1 grouped rows by paper only. The twin check on the 88 usable rows showed
that is not enough: the same experiment (same stimulated set, same readout set)
appears in several papers, and one of those rows also repeats a Phase 4 test row.

Rows are first bound into units, and a unit goes to one side as a whole:
1. Same paper stays together (as in Phase 4: one group per paper, except papers
   with more than 12 rows, which get one group per stimulated cell type).
2. Twins stay together across papers: two rows are twins when the stimulated sets
   and the readout sets each overlap with Jaccard index >= 0.8 (in practice the
   sets are identical).
3. Fallback so one block cannot swallow the split: if steps 1-2 build a block of
   more than 12 rows, the papers in that block are kept together only by rows that
   share the same stimulated set (same manipulation, same paper); step 2 still
   applies.
4. A unit with a twin in the Phase 4 split (benchmark/split.csv) goes to that
   twin's side. A unit holding a calibration row (sugar GRNs -> MN9: Shiu chose
   W_syn on that relation) goes to train, as in Phase 4.
5. The other units are assigned by seeded random order, adding units to test until
   about 30% of the rows are held out, never beyond 35% overall or 40% of any
   class (+1, 0, -1). Seeds 0..9999 are tried; a seed counts only if test holds
   25-35% of the rows and 25-40% of each class and no single paper supplies more
   than 40% of the test rows. Among those, the seed with the most papers on the
   test side wins (ties: lowest seed, then fewest rows from the largest paper).

What this does not remove: rows that share part of a circuit without being twins
(a pooled "all ORNs" set against one glomerulus's ORNs, for example) can still sit
on opposite sides. That is reported in STATUS.md, not hidden.

Input: benchmark/round2/experiments_round2.csv (Phase 4 columns plus stim/readout
FlyWire IDs). Only usable == "yes" rows are split.

  python3 src/split6.py benchmark/round2/experiments_round2.csv           # writes the proposal
  python3 src/split6.py benchmark/round2/experiments_round2.csv --freeze  # freezes it

Never re-freeze after any fit has used these rows. The proposal path writes
benchmark/split_round2_proposed.csv; the freeze path writes benchmark/split_round2.csv and
refuses if it exists.
"""
import argparse
import datetime as dt
import itertools
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
TEST_SHARE = 0.30
SHARE_RANGE = (0.25, 0.35)
CLASS_RANGE = (0.25, 0.40)
PAPER_CAP = 0.40          # one paper may supply at most this share of the test rows
BIG_PAPER = 12            # papers above this get one group per stimulated cell type
BIG_BLOCK = 12            # a block above this size loses its paper links (step 3)
TWIN_JACCARD = 0.8
N_SEEDS = 10000


def jaccard(a: frozenset, b: frozenset) -> float:
    return len(a & b) / len(a | b)


def load(path: Path) -> pd.DataFrame:
    d = pd.read_csv(path)
    d = d[(d.usable == "yes") & d.outcome_sign.notna()].copy()
    d["outcome_sign"] = d.outcome_sign.astype(int)
    d["calibration"] = d.calibration.astype(bool)
    d["S"] = d.stim_flywire_ids.map(lambda s: frozenset(str(s).split(";")))
    d["R"] = d.readout_flywire_ids.map(lambda s: frozenset(str(s).split(";")))
    d["stim_type"] = d.stim_cell_type.astype(str).str.split(" \\(").str[0].str[:60]
    n = d.groupby("group").exp_id.transform("size")
    d["split_group"] = np.where(n > BIG_PAPER, d.group + "|stim=" + d.stim_type, d.group)
    return d.reset_index(drop=True)


class Union:
    def __init__(self, n):
        self.p = list(range(n))

    def find(self, x):
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def join(self, a, b):
        self.p[self.find(a)] = self.find(b)


def build_units(d: pd.DataFrame) -> pd.Series:
    n = len(d)
    pairs = list(itertools.combinations(range(n), 2))
    twin = {(i, j) for i, j in pairs if jaccard(d.S[i], d.S[j]) >= TWIN_JACCARD and jaccard(d.R[i], d.R[j]) >= TWIN_JACCARD}
    same_stim = {(i, j) for i, j in pairs if d.group[i] == d.group[j] and jaccard(d.S[i], d.S[j]) >= TWIN_JACCARD}
    same_group = {(i, j) for i, j in pairs if d.split_group[i] == d.split_group[j]}

    def components(paper_edges):
        u = Union(n)
        for i, j in twin | paper_edges:
            u.join(i, j)
        return pd.Series([u.find(i) for i in range(n)])

    comp = components(same_group)
    size = comp.map(comp.value_counts())
    swallowed = set(d.group[size > BIG_BLOCK])           # papers inside an oversized block (step 3)
    if swallowed:
        keep = {(i, j) for i, j in same_group if d.group[i] not in swallowed}
        keep |= {(i, j) for i, j in same_stim if d.group[i] in swallowed}
        comp = components(keep)
        print(f"step 3: {len(swallowed)} papers lose paper-level links (block > {BIG_BLOCK} rows): {sorted(swallowed)}")
    return comp


def phase4_sides(d: pd.DataFrame) -> dict:
    """For every round-2 row with a Phase 4 twin: the side(s) of those twins."""
    p4 = pd.read_csv(ROOT / "benchmark" / "experiments.csv")
    sp = pd.read_csv(ROOT / "benchmark" / "split.csv")[["exp_id", "side"]]
    p4 = p4.merge(sp, on="exp_id")
    p4 = p4[p4.usable == "yes"]
    P = [(r.exp_id, r.side, frozenset(str(r.stim_flywire_ids).split(";")), frozenset(str(r.readout_flywire_ids).split(";"))) for r in p4.itertuples()]
    out = {}
    for i in range(len(d)):
        for eid, side, S, R in P:
            if jaccard(d.S[i], S) >= TWIN_JACCARD and jaccard(d.R[i], R) >= TWIN_JACCARD:
                out.setdefault(i, []).append((eid, side))
    return out


def search(units: pd.DataFrame, forced: dict, n_rows: int, class_n: dict):
    """units: index = unit id; columns rows, pos, zero, neg, papers (set). forced: unit id -> side."""
    cls = {1: "pos", 0: "zero", -1: "neg"}
    best = None
    max_rows = int(SHARE_RANGE[1] * n_rows)
    min_rows = int(np.ceil(SHARE_RANGE[0] * n_rows))
    cls_max = {c: int(np.floor(CLASS_RANGE[1] * class_n[c])) for c in class_n}
    cls_min = {c: int(np.ceil(CLASS_RANGE[0] * class_n[c])) for c in class_n}
    free = [u for u in units.index if u not in forced]
    forced_test = [u for u, s in forced.items() if s == "test"]
    for seed in range(N_SEEDS):
        rng = np.random.default_rng(seed)
        test = list(forced_test)
        cnt = {c: int(units.loc[test, cls[c]].sum()) for c in class_n}
        rows = int(units.loc[test, "rows"].sum())
        for u in rng.permutation(free):
            if rows >= TEST_SHARE * n_rows:
                break
            add = {c: int(units.loc[u, cls[c]]) for c in class_n}
            if rows + units.loc[u, "rows"] > max_rows or any(cnt[c] + add[c] > cls_max[c] for c in class_n):
                continue
            test.append(u)
            rows += int(units.loc[u, "rows"])
            for c in class_n:
                cnt[c] += add[c]
        if rows < min_rows or any(cnt[c] < cls_min[c] for c in class_n):
            continue
        by_paper = {}
        for u in test:
            for g, k in units.loc[u, "paper_rows"].items():
                by_paper[g] = by_paper.get(g, 0) + k
        if max(by_paper.values()) > PAPER_CAP * rows:
            continue
        key = (len(by_paper), -max(by_paper.values()))
        if best is None or key > best[0]:
            best = (key, seed, list(test), rows, dict(cnt), by_paper)
    return best


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("table")
    ap.add_argument("--freeze", action="store_true")
    a = ap.parse_args()
    d = load(Path(a.table))
    d["unit"] = build_units(d).to_numpy()
    n = len(d)
    # Phase 4 twins and calibration rows fix the side of a whole unit
    twins = phase4_sides(d)
    forced = {}
    for i, lst in twins.items():
        sides = {s for _, s in lst}
        u = d.unit[i]
        if len(sides) > 1 or (u in forced and forced[u] != next(iter(sides))):
            raise SystemExit(f"unit {u} has Phase 4 twins on both sides: {lst}")
        forced[u] = next(iter(sides))
        print(f"row {d.exp_id[i]} has Phase 4 twin(s) {lst} -> unit goes {forced[u]}")
    for u in d.unit[d.calibration].unique():
        if forced.get(u, "train") != "train":
            raise SystemExit(f"unit {u} holds a calibration row but has a test-side twin")
        forced[u] = "train"
        print(f"unit {u} holds calibration row(s) {list(d.exp_id[(d.unit == u) & d.calibration])} -> train")

    rows = []
    for u, x in d.groupby("unit"):
        rows.append({"unit": u, "rows": len(x), "pos": int((x.outcome_sign == 1).sum()), "zero": int((x.outcome_sign == 0).sum()),
                     "neg": int((x.outcome_sign == -1).sum()), "paper_rows": x.group.value_counts().to_dict()})
    units = pd.DataFrame(rows).set_index("unit")
    class_n = d.outcome_sign.value_counts().to_dict()
    print(f"{n} rows in {len(units)} units; largest unit {units.rows.max()} rows; forced: {forced}")
    best = search(units, forced, n, class_n)
    if best is None:
        raise SystemExit("no seed meets the constraints")
    _, seed, test_units, rows, cnt, by_paper = best
    d["side"] = np.where(d.unit.isin(test_units), "test", "train")
    d["split_unit"] = "u" + d.unit.astype(str)
    print(f"seed {seed}: test {rows}/{n} = {rows / n:.2f}; test class counts {cnt} of {class_n}")
    print("train", d[d.side == "train"].outcome_sign.value_counts().sort_index().to_dict(),
          "test", d[d.side == "test"].outcome_sign.value_counts().sort_index().to_dict())
    print(f"papers: {d.group.nunique()}; papers with test rows: {len(by_paper)}; largest paper share of test: {max(by_paper.values()) / rows:.2f}")
    print("test rows by paper:", dict(sorted(by_paper.items(), key=lambda kv: -kv[1])))
    cols = ["exp_id", "group", "split_group", "split_unit", "side", "outcome_sign"]
    if a.freeze:
        out = ROOT / "benchmark" / "split_round2.csv"
        if out.exists():
            raise SystemExit("benchmark/split_round2.csv already exists: frozen, must not change")
        d[cols].assign(usable="yes", calibration=d.calibration, frozen_on=dt.date.today().isoformat(), seed=seed, rule_version=2).to_csv(out, index=False)
        print("FROZE", out)
    else:
        d[cols].to_csv(ROOT / "benchmark" / "split_round2_proposed.csv", index=False)
        print("wrote benchmark/split_round2_proposed.csv (proposal, not frozen)")


if __name__ == "__main__":
    main()
