#!/usr/bin/env python3
"""Merge per-paper JSON output into the round-2 CSVs in this repo.

Usage:  python3 merge_batches.py <batch_out_dir> [--replace] [--keys key1,key2,...]

For every <key>.json (Part 1) and <key>_p2.json (Part 2) in the folder:
  * runs validate_one.py logic (must pass) and the DOI lookup from index.json
  * appends rows to benchmark/round2/rows_part1.csv, part2_parameters.csv and the
    paper log papers_checked.csv
Papers already in papers_checked.csv are skipped unless --replace is given (then their
old rows are removed first).  Nothing is written for a file that fails validation.
"""
import csv
import json
import os
import subprocess
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
R2 = os.path.dirname(HERE)
INDEX = "/home/user/work/index.json"
P1 = ["row_id", "paper_key", "source_doi", "figure_panel", "stim_cell_type", "stim_driver_or_ids",
      "readout_cell_type", "readout_driver_or_ids", "stim_method", "stim_details", "readout_method",
      "outcome_sign", "effect_size", "effect_units", "evidence", "n_animals", "stats_reported",
      "flywire_names_given", "include", "exclude_reason", "interaction", "notes"]
P2 = ["p2_id", "paper_key", "source_doi", "figure_or_table", "cell_types", "category", "quantity",
      "value", "units", "method", "n", "notes"]
LOG = ["paper_key", "doi", "decision", "n_rows", "reason"]


def read_csv(path):
    return list(csv.DictReader(open(path, encoding="utf-8"))) if os.path.exists(path) else []


def write_csv(path, cols, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)


def main():
    folder = sys.argv[1]
    replace = "--replace" in sys.argv
    only = None            # --keys a,b,c : merge only these papers (use for finished batches)
    if "--keys" in sys.argv:
        only = set(sys.argv[sys.argv.index("--keys") + 1].split(","))
    nfc = lambda s: unicodedata.normalize("NFC", s)
    ix = {nfc(o["key"]): o for o in json.load(open(INDEX))}
    p1_path, p2_path, log_path = (os.path.join(R2, n) for n in
                                  ("rows_part1.csv", "part2_parameters.csv", "papers_checked.csv"))
    p1, p2, log = read_csv(p1_path), read_csv(p2_path), read_csv(log_path)
    done = {r["paper_key"] for r in log}
    added = skipped = failed = 0
    for fn in sorted(os.listdir(folder)):
        if not fn.endswith(".json") or fn.endswith("_p2.json"):
            continue
        path = os.path.join(folder, fn)
        d = json.load(open(path, encoding="utf-8"))
        key = d["paper_key"]
        if only is not None and key not in only:
            continue
        if key in done and not replace:
            skipped += 1
            continue
        files = [path] + ([path[:-5] + "_p2.json"] if os.path.exists(path[:-5] + "_p2.json") else [])
        res = subprocess.run([sys.executable, "-I", os.path.join(HERE, "validate_one.py")] + files,
                             capture_output=True, text=True)
        if "FAILED" in res.stdout or "ERROR" in res.stdout:
            print("NOT MERGED (validation):", key)
            print(res.stdout)
            failed += 1
            continue
        doi = ix[nfc(key)]["doi"] if nfc(key) in ix and ix[nfc(key)]["doi"] else d.get("doi", "")
        p1 = [r for r in p1 if r["paper_key"] != key]
        p2 = [r for r in p2 if r["paper_key"] != key]
        log = [r for r in log if r["paper_key"] != key]
        com = d.get("common", {})
        for i, r in enumerate(d.get("rows", []), 1):
            r = {**com, **r}
            r.setdefault("include", "yes")
            r.setdefault("exclude_reason", "")
            r.setdefault("interaction", "no")
            r["row_id"], r["paper_key"], r["source_doi"] = f"{key}_{i:03d}", key, doi
            p1.append({c: r.get(c, "") for c in P1})
        if len(files) == 2:
            d2 = json.load(open(files[1], encoding="utf-8"))
            for i, r in enumerate(d2.get("rows", []), 1):
                r = {**d2.get("common", {}), **r}
                r["p2_id"], r["paper_key"], r["source_doi"] = f"{key}_p{i:02d}", key, doi
                p2.append({c: r.get(c, "") for c in P2})
        log.append(dict(paper_key=key, doi=doi, decision=d.get("decision", ""),
                        n_rows=str(len(d.get("rows", []))), reason=d.get("reason", "")))
        added += 1
    write_csv(p1_path, P1, p1)
    write_csv(p2_path, P2, p2)
    write_csv(log_path, LOG, log)
    print(f"merged {added}, skipped {skipped} (already logged), failed {failed}; "
          f"Part 1 rows {len(p1)}, Part 2 rows {len(p2)}, papers logged {len(log)}")


if __name__ == "__main__":
    main()
