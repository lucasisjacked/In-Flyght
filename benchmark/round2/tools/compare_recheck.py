#!/usr/bin/env python3
"""Compare a second-pass read of a paper with the rows already in rows_part1.csv.

Usage: python3 compare_recheck.py <recheck_dir> [paper_key ...]

For each paper it prints
  * rows in the new read whose figure panel (e.g. 4B, S3) is not covered by any old row
  * rows whose panel is covered but whose readout and sign differ from every old row on that panel
so a person can decide which rows to add.  Nothing is written.
"""
import csv
import json
import os
import re
import sys

R2 = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def panels(s):
    """'Fig. 4B-D, S2A' -> {'4', '4b', '4c', '4d', 's2', 's2a'} (rough)."""
    out = set()
    for m in re.finditer(r"(S?\d+)\s*([A-Za-z](?:\s*[-–]\s*[A-Za-z])?)?", s or ""):
        fig, pan = m.group(1).lower(), (m.group(2) or "").replace(" ", "").lower()
        out.add(fig)
        if pan:
            if "-" in pan or "–" in pan:
                a, b = re.split("[-–]", pan)
                out.update(fig + chr(c) for c in range(ord(a), ord(b) + 1))
            else:
                out.add(fig + pan)
    return out


def words(s):
    return set(re.findall(r"[a-z0-9]{3,}", (s or "").lower()))


def main():
    folder = sys.argv[1]
    only = set(sys.argv[2:])
    old = {}
    for r in csv.DictReader(open(os.path.join(R2, "rows_part1.csv"), encoding="utf-8")):
        old.setdefault(r["paper_key"], []).append(r)
    n_new = n_conf = 0
    for fn in sorted(os.listdir(folder)):
        if not fn.endswith(".json") or fn.endswith("_p2.json"):
            continue
        d = json.load(open(os.path.join(folder, fn), encoding="utf-8"))
        key = d["paper_key"]
        if only and key not in only:
            continue
        com = d.get("common", {})
        olds = old.get(key, [])
        old_panels = set()
        for o in olds:
            old_panels |= panels(o["figure_panel"])
        print(f"\n== {key}: old rows {len(olds)}, new-read rows {len(d.get('rows', []))}, "
              f"new decision {d.get('decision')}")
        for i, r in enumerate(d.get("rows", []), 1):
            r = {**com, **r}
            p = panels(r.get("figure_panel", ""))
            tag = None
            if not p & old_panels:
                tag = "NEW PANEL"
                n_new += 1
            else:
                same = [o for o in olds if panels(o["figure_panel"]) & p
                        and words(o["readout_cell_type"]) & words(r.get("readout_cell_type", ""))]
                if not same:
                    tag = "NEW READOUT"
                    n_new += 1
                elif all(o["outcome_sign"] != r.get("outcome_sign", "") for o in same):
                    tag = "SIGN DIFFERS (old " + "/".join(o["outcome_sign"] for o in same) + ")"
                    n_conf += 1
            if tag:
                print(f"  [{tag}] row {i} {r.get('figure_panel')} | {r.get('stim_cell_type')} -> "
                      f"{r.get('readout_cell_type')} | sign {r.get('outcome_sign')} | "
                      f"include {r.get('include')} | {r.get('evidence', '')[:140]}")
    print(f"\nnew-looking rows: {n_new}; sign conflicts: {n_conf}")


if __name__ == "__main__":
    main()
