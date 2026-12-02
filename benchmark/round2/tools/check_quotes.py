#!/usr/bin/env python3
"""Check that every quoted phrase in a row's evidence appears in the paper's text.

Usage (in Lucas's FlightCheck_papers folder, where text/ lives):
    python3 check_quotes.py <rows.csv or paper.json> [...] [--text-dir text]

For each row, every "double-quoted" phrase in `evidence` is looked up in
text/<paper_key>.txt (PMCHTML_ keys map to the PMC folder name). Matching
ignores case, spacing, punctuation and line-break hyphens, so a quote that
spans a column or line break still matches. Rows whose evidence has no quote
are listed as "no quote" (paraphrase only), not as failures.
Exit code 1 if any quote is not found.
"""
import csv
import json
import os
import re
import sys
import unicodedata


def squash(s):
    s = unicodedata.normalize("NFKC", s).lower()
    return "".join(ch for ch in s if ch.isalnum())


def rows_from(path):
    if path.endswith(".json"):
        d = json.load(open(path, encoding="utf-8"))
        com = d.get("common", {})
        for i, r in enumerate(d.get("rows", []), 1):
            yield d["paper_key"], f"{d['paper_key']}_{i:03d}", {**com, **r}.get("evidence", "")
    else:
        for r in csv.DictReader(open(path, encoding="utf-8")):
            yield r["paper_key"], r["row_id"], r.get("evidence", "")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    text_dir = "text"
    if "--text-dir" in sys.argv:
        text_dir = sys.argv[sys.argv.index("--text-dir") + 1]
        args.remove(text_dir)
    cache, bad, n_ok, no_quote = {}, [], 0, []
    for path in args:
        if path.endswith("_p2.json"):
            continue
        for key, row_id, ev in rows_from(path):
            stem = key[len("PMCHTML_"):] if key.startswith("PMCHTML_") else key
            if stem not in cache:
                f = os.path.join(text_dir, stem + ".txt")
                cache[stem] = squash(open(f, encoding="utf-8", errors="replace").read()) \
                    if os.path.exists(f) else None
            quotes = re.findall(r"\"([^\"]{8,})\"", ev)
            if not quotes:
                no_quote.append(row_id)
                continue
            if cache[stem] is None:
                bad.append((row_id, "no text file for " + stem))
                continue
            for q in quotes:
                if squash(q) in cache[stem]:
                    n_ok += 1
                else:
                    bad.append((row_id, q))
    print(f"quotes found: {n_ok}; not found: {len(bad)}; rows with no quote: {len(no_quote)}")
    for row_id, q in bad:
        print("NOT FOUND", row_id, "|", q)
    if no_quote:
        print("no quote (paraphrase only):", ", ".join(no_quote[:50]),
              "..." if len(no_quote) > 50 else "")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
