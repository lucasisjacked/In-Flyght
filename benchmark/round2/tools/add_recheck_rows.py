#!/usr/bin/env python3
"""Add rows from a second read of a paper to rows_part1.csv, without touching old rows.

Usage: python3 add_recheck_rows.py <recheck_dir> [--dry-run]

Uses compare_recheck.py's matching: a row is added when its figure panel is not covered by
an old row ("NEW PANEL"), when no old row on that panel has the same readout ("NEW READOUT"),
or when its sign differs from every old row on that panel and readout ("SIGN DIFFERS", only
for papers with up to 40 old rows, since the match is rough and large tables give false hits;
skipped when include = no).  Added rows get row_id <paper_key>_R01..., and notes start with
"RECHECK:".  Old rows are never changed or removed.  Part 2 from the second read is not merged.
"""
import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from compare_recheck import R2, panels, words  # noqa: E402
from merge_batches import P1, read_csv, write_csv  # noqa: E402


def main():
    folder = sys.argv[1]
    dry = "--dry-run" in sys.argv
    rows = read_csv(os.path.join(R2, "rows_part1.csv"))
    log = read_csv(os.path.join(R2, "papers_checked.csv"))
    by_key = {}
    for r in rows:
        by_key.setdefault(r["paper_key"], []).append(r)
    ix = {o["key"]: o for o in json.load(open("/home/user/work/index.json"))}
    total = 0
    for fn in sorted(os.listdir(folder)):
        if not fn.endswith(".json") or fn.endswith("_p2.json"):
            continue
        d = json.load(open(os.path.join(folder, fn), encoding="utf-8"))
        key = d["paper_key"]
        if any(r["row_id"].startswith(key + "_R") for r in by_key.get(key, [])):
            print(f"{key}: already has recheck rows, skipped")
            continue
        olds = list(by_key.get(key, []))
        old_panels = set()
        for o in olds:
            old_panels |= panels(o["figure_panel"])
        com = d.get("common", {})
        doi = ix[key]["doi"] if key in ix and ix[key]["doi"] else ""
        n_add = 0
        for r in d.get("rows", []):
            r = {**com, **r}
            r.setdefault("include", "yes")
            r.setdefault("interaction", "no")
            r.setdefault("exclude_reason", "")
            p = panels(r.get("figure_panel", ""))
            add = False
            if not p & old_panels:
                add = True
            else:
                same = [o for o in olds if panels(o["figure_panel"]) & p
                        and words(o["readout_cell_type"]) & words(r.get("readout_cell_type", ""))]
                if not same:
                    add = True
                elif (all(o["outcome_sign"] != r.get("outcome_sign", "") for o in same)
                      and len(olds) <= 40 and r["include"] != "no"):
                    add = True
            if not add:
                continue
            n_add += 1
            r["row_id"] = f"{key}_R{n_add:02d}"
            r["paper_key"], r["source_doi"] = key, doi
            r["notes"] = "RECHECK: second read of the trimmed text. " + (r.get("notes") or "")
            rows.append({c: r.get(c, "") for c in P1})
        if n_add:
            print(f"{key}: +{n_add} rows")
            total += n_add
            for lg in log:
                if lg["paper_key"] == key and lg["decision"] in ("part2 only", "rejected"):
                    lg["decision"] = "rows"
                    lg["reason"] += f" [second read added {n_add} row(s)]"
                elif lg["paper_key"] == key:
                    lg["reason"] += f" [second read added {n_add} row(s)]"
    print("total added:", total)
    if not dry:
        write_csv(os.path.join(R2, "rows_part1.csv"), P1, rows)
        write_csv(os.path.join(R2, "papers_checked.csv"),
                  ["paper_key", "doi", "decision", "n_rows", "reason"], log)


if __name__ == "__main__":
    main()
