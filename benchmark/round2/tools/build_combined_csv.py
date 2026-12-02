#!/usr/bin/env python3
"""Build round2_all.csv: Part 1 benchmark rows, Part 2 parameters and the papers log in one file.

Run:  python3 -I build_combined_csv.py   (reads rows_part1.csv, part2_parameters.csv, papers_checked.csv)

record_type = benchmark_row | parameter | paper. Columns that do not apply to a record type are empty.
stim_flywire_ids, readout_flywire_ids and mapping_confidence are EMPTY on purpose: the FlyWire v783 mapping
has not been done (it comes after Lucas decides which `check` rows to keep). The names match the plan's table format.
"""
import csv
import os

R2 = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(R2, "round2_all.csv")
COLS = ["record_type", "record_id", "paper_key", "source_doi", "figure_or_table",
        "stim_cell_type", "stim_driver_or_ids", "stim_flywire_ids",
        "readout_cell_type", "readout_driver_or_ids", "readout_flywire_ids", "mapping_confidence",
        "stim_method", "stim_details", "readout_method",
        "outcome_sign", "effect_size", "effect_units", "evidence", "n_animals", "stats_reported",
        "flywire_names_given", "include", "exclude_reason", "interaction",
        "p2_cell_types", "p2_category", "p2_quantity", "p2_value", "p2_units", "p2_method", "p2_n",
        "paper_decision", "paper_n_rows", "paper_reason", "notes"]


def rd(name):
    with open(os.path.join(R2, name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


out = []
for r in rd("rows_part1.csv"):
    d = {k: r.get(k, "") for k in COLS}
    d.update(record_type="benchmark_row", record_id=r["row_id"], figure_or_table=r["figure_panel"])
    out.append(d)
for r in rd("part2_parameters.csv"):
    d = {k: "" for k in COLS}
    d.update(record_type="parameter", record_id=r["p2_id"], paper_key=r["paper_key"], source_doi=r["source_doi"],
             figure_or_table=r["figure_or_table"], p2_cell_types=r["cell_types"], p2_category=r["category"],
             p2_quantity=r["quantity"], p2_value=r["value"], p2_units=r["units"], p2_method=r["method"],
             p2_n=r["n"], notes=r["notes"])
    out.append(d)
for r in rd("papers_checked.csv"):
    d = {k: "" for k in COLS}
    d.update(record_type="paper", record_id=r["paper_key"], paper_key=r["paper_key"], source_doi=r["doi"],
             paper_decision=r["decision"], paper_n_rows=r["n_rows"], paper_reason=r["reason"])
    out.append(d)

tmp = OUT + ".tmp"
with open(tmp, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=COLS)
    w.writeheader()
    w.writerows(out)
os.replace(tmp, OUT)
from collections import Counter
print(dict(Counter(r["record_type"] for r in out)), "->", OUT)
