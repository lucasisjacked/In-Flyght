"""Phase 6: map the round-2 benchmark rows to FlyWire v783 neurons.

Nothing here is fitted or scored. It only turns the cell-type names written in
benchmark/round2/rows_part1.csv into lists of root IDs, so a later step can
freeze a split and run models on the rows.

Inputs
  benchmark/round2/rows_part1.csv            the extracted rows (only include == "yes" rows are mapped)
  benchmark/round2/mapping/entities.csv      one line per named group of neurons: how to find it in the annotation table
  benchmark/round2/mapping/rows_map.csv      one line per row: which entity is the stimulus, which is the readout
  data/neurons.parquet                       FlyWire v783 annotations (built by scripts/get_data.sh)
  benchmark/experiments.csv                  Phase 4 rows; some entity sets are reused from it (ids_from)

Entity columns (entities.csv)
  entity       key used in rows_map.csv
  field        annotation column (cell_type, hemibrain_type, cell_class, cell_sub_class, super_class, top_nt, side)
  pattern      regular expression, must match the whole value
  field2/pattern2   optional second condition (both must hold)
  ids_from     "<exp_id>:stim" or "<exp_id>:readout": take the ID list from a Phase 4 row instead of a query
  side         both (default), left or right
  confidence   high   = the paper's cell type is one annotated type (or one glomerulus's ORNs / PNs)
               medium = a class or lineage that contains the paper's cells plus others, or a set taken
                        from a population driver
  note         free text

Two short forms need no entity line: ORN:<glomerulus> (cell_type ORN_<glomerulus>) and
PN:<glomerulus> (cell_type <glomerulus>_*PN in class ALPN); both high confidence.

Row columns (rows_map.csv)
  row_id, stim_entity, readout_entity, usable (yes/no), confidence (optional cap: high/medium/unmapped),
  note (why a row is not usable, or what is uncertain)

A row is usable only if both entities resolve to at least one neuron and the two sets do not overlap.
Output: benchmark/round2/experiments_round2.csv (Phase 4 columns plus stim_n, readout_n, mapping_note, effect_size).

  python3 src/map_round2.py                     # write the table, print a summary
  python3 src/map_round2.py --probe cell_type 'LC1[0-9].*'      # count matches in the annotation table
"""
import argparse
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
NEURONS = ROOT / "data" / "neurons.parquet"
ROWS = ROOT / "benchmark" / "round2" / "rows_part1.csv"
ENTITIES = ROOT / "benchmark" / "round2" / "mapping" / "entities.csv"
ROWMAP = ROOT / "benchmark" / "round2" / "mapping" / "rows_map.csv"
PHASE4 = ROOT / "benchmark" / "experiments.csv"
OUT = ROOT / "benchmark" / "round2" / "experiments_round2.csv"

RANK = {"high": 2, "medium": 1, "unmapped": 0}
PHASE4_COLS = ["exp_id", "source_doi", "figure", "stim_cell_type", "stim_flywire_ids", "readout_cell_type",
               "readout_flywire_ids", "method", "outcome_sign", "outcome_size", "mapping_confidence", "notes",
               "usable", "calibration", "interaction", "group", "source_key"]


def match(n: pd.DataFrame, field: str, pattern: str) -> pd.Series:
    vals = n[field].astype("string").fillna("")
    return vals.str.fullmatch(pattern)


def resolve(ent: pd.Series, n: pd.DataFrame, p4: pd.DataFrame):
    """Return (list of root ids, confidence) for one entity line."""
    if isinstance(ent.get("ids_from"), str) and ent["ids_from"].strip():
        exp_id, which = ent["ids_from"].split(":")
        r = p4[p4.exp_id == exp_id]
        if r.empty:
            raise KeyError(f"ids_from {ent['ids_from']}: no such Phase 4 row")
        col = "stim_flywire_ids" if which == "stim" else "readout_flywire_ids"
        ids = [int(i) for i in str(r.iloc[0][col]).split(";") if i]
        return ids, ent["confidence"]
    m = match(n, ent["field"], ent["pattern"])
    if isinstance(ent.get("field2"), str) and ent["field2"].strip():
        m &= match(n, ent["field2"], ent["pattern2"])
    side = ent.get("side")
    if isinstance(side, str) and side in ("left", "right"):
        m &= n.side.astype("string") == side
    return n.loc[m, "root_id"].astype("int64").tolist(), ent["confidence"]


def short_form(key: str, n: pd.DataFrame):
    if key.startswith("ORN:"):
        g = key[4:]
        return n.loc[match(n, "cell_type", f"ORN_{re.escape(g)}"), "root_id"].astype("int64").tolist(), "high"
    if key.startswith("PN:"):
        g = key[3:]
        m = match(n, "cell_type", rf"{re.escape(g)}_\w*PN") & match(n, "cell_class", "ALPN")
        return n.loc[m, "root_id"].astype("int64").tolist(), "high"
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--probe", nargs=2, metavar=("FIELD", "REGEX"))
    a = ap.parse_args()
    n = pd.read_parquet(NEURONS)
    if a.probe:
        f, pat = a.probe
        m = match(n, f, pat)
        vc = n.loc[m, f].astype("string").value_counts()
        print(f"{int(m.sum())} neurons, {len(vc)} distinct {f} values")
        print(vc.head(60).to_string())
        return

    rows = pd.read_csv(ROWS)
    rows = rows[rows.include == "yes"].set_index("row_id", drop=False)
    ents = pd.read_csv(ENTITIES).set_index("entity", drop=False)
    rmap = pd.read_csv(ROWMAP)
    p4 = pd.read_csv(PHASE4)

    cache = {}

    def get(key):
        if key in cache:
            return cache[key]
        if not isinstance(key, str) or not key.strip() or key == "NONE":
            cache[key] = ([], "unmapped")
        elif (sf := short_form(key, n)) is not None:
            cache[key] = sf
        elif key in ents.index:
            cache[key] = resolve(ents.loc[key], n, p4)
        else:
            raise KeyError(f"entity not defined: {key}")
        return cache[key]

    missing = sorted(set(rows.index) - set(rmap.row_id))
    extra = sorted(set(rmap.row_id) - set(rows.index))
    if extra:
        sys.exit(f"rows_map.csv has row_ids that are not include == yes rows: {extra[:5]}")

    out = []
    for _, m in rmap.iterrows():
        r = rows.loc[m.row_id]
        s_ids, s_conf = get(m.stim_entity)
        t_ids, t_conf = get(m.readout_entity)
        conf = min((s_conf, t_conf), key=lambda c: RANK[c])
        cap = m.get("confidence")
        if isinstance(cap, str) and cap in RANK and RANK[cap] < RANK[conf]:
            conf = cap
        overlap = len(set(s_ids) & set(t_ids))
        note = [str(m.note)] if isinstance(m.note, str) and m.note.strip() else []
        usable = "yes"
        if m.usable == "no":
            usable = "no"
        if not s_ids or not t_ids:
            usable, conf = "no", "unmapped"
        if overlap:
            usable = "no"
            note.append(f"stimulus and readout sets share {overlap} neurons")
        if conf == "unmapped":
            usable = "no"
        out.append({
            "exp_id": m.row_id, "source_doi": r.source_doi,
            "figure": r.figure_panel, "stim_cell_type": r.stim_cell_type,
            "stim_flywire_ids": ";".join(map(str, s_ids)), "readout_cell_type": r.readout_cell_type,
            "readout_flywire_ids": ";".join(map(str, t_ids)),
            "method": f"{r.stim_method}; readout: {r.readout_method}",
            "outcome_sign": int(r.outcome_sign), "outcome_size": "", "effect_size": r.effect_size,
            "mapping_confidence": conf, "notes": r.evidence, "mapping_note": " | ".join(note),
            "usable": usable, "calibration": (m.stim_entity, m.readout_entity) == ("GRN_sugar", "MN9_E49"),
            "interaction": str(r.interaction).lower() == "yes", "group": r.paper_key,
            "source_key": f"{r.paper_key}:{m.stim_entity} -> {m.readout_entity}",
            "stim_n": len(s_ids), "readout_n": len(t_ids),
        })
    df = pd.DataFrame(out)
    df = df[PHASE4_COLS + ["effect_size", "mapping_note", "stim_n", "readout_n"]]
    tmp = OUT.with_suffix(".tmp")
    df.to_csv(tmp, index=False)
    tmp.replace(OUT)

    print(f"include == yes rows: {len(rows)}; in rows_map.csv: {len(rmap)}; not yet in rows_map.csv: {len(missing)}")
    print(f"usable: {df.usable.value_counts().to_dict()}")
    print(f"mapping_confidence (all mapped rows): {df.mapping_confidence.value_counts().to_dict()}")
    u = df[df.usable == "yes"]
    print(f"usable rows by sign: {u.outcome_sign.value_counts().sort_index().to_dict()}; by confidence: {u.mapping_confidence.value_counts().to_dict()}")
    print(f"usable rows by paper: {u.group.value_counts().to_dict()}")
    print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
