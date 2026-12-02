#!/usr/bin/env python3
"""Trim extracted paper text down to what a reader needs to pull benchmark rows.

Reads  text/<stem>.txt  (made by extract_text.py), writes  trimmed/<stem>.txt.
No model is used.  Keeps: abstract, the Results section, every figure legend, and the
Methods paragraphs that mention stimulation or recording details.  Drops: the reference
list, acknowledgements, most of the Introduction, the Discussion and the rest of Methods.
Page markers ([p7]) are kept so a reader can point at a page.

If a paper has no Results heading the script keeps everything except references and
unrelated Methods (nothing is dropped on a guess), and says so in the header and in
trim_report.csv.

Usage (from the papers folder):  python3 trim_text.py [stem ...]
"""
import csv
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from extract_text import (LEGEND_START, PANEL_START, is_legend_start,  # noqa: E402
                          items_of, norm, walk)

ROOT = os.getcwd()
TEXT_DIR = os.path.join(ROOT, "text")
OUT_DIR = os.path.join(ROOT, "trimmed")

FRONT_CHARS = 2500        # abstract only (title, authors and abstract come first)
LEGEND_CHARS = 6000       # cap on one figure legend
METH_BLOCK_CHARS = 1500   # cap on one kept Methods paragraph
METH_TOTAL_CHARS = 7000   # cap on all kept Methods text
METH_KEEP = re.compile(
    r"CsChrimson|Chrimson|ReaChR|ChR2|channelrhodopsin|CsChR|Chronos|TrpA1|P2X2|"
    r"optogenetic|photoactivat|photostimulat|\bLEDs?\b|\bmW\b|µW|μW|light intensity|"
    r"odou?r|dilution|pulses?\b|stimulat|current injection|\bpuff|\bATP\b|temperature|"
    r"retinal|whole[- ]cell|patch|GCaMP|calcium imaging|two-photon|2-photon", re.I)


LOOSE_LEGEND = re.compile(r"^(?:\(A\)\s|a[,.]\s+[A-Z])\S.{60,}", re.S)


def read_pages(stem):
    with open(os.path.join(TEXT_DIR, stem + ".txt"), encoding="utf-8", errors="replace") as f:
        return norm(f.read()).split("\f")


def trim(pages):
    items = list(items_of(pages))
    has_results = any(it[0] == "heading" and it[1] == "results" for it in items)
    front, results, methods, legends, loose = [], [], [], [], []
    cur = None
    for it in walk(items):
        if it[0] == "heading":
            cur = None
            continue
        _, section, pno, first, joined = it
        if is_legend_start(first):
            cur = [LEGEND_START.match(first).group(1), pno, joined]
            legends.append(cur)
            continue
        if cur is not None and PANEL_START.match(joined) and len(cur[2]) < LEGEND_CHARS:
            cur[2] += " " + joined
            continue
        cur = None
        # a block that starts with a panel label, found after the main text, is an unlabelled
        # figure legend (some layouts print the legend title apart from its text)
        if section in ("methods", "refs", "admin") and LOOSE_LEGEND.match(joined):
            cur = ["?", pno, joined]
            loose.append(cur)
            continue
        if section in ("refs", "admin"):
            continue
        if section == "methods":
            if METH_KEEP.search(joined):
                methods.append((pno, joined[:METH_BLOCK_CHARS]))
            continue
        if has_results:
            if section == "front":
                front.append((pno, joined))
            elif section == "results":
                results.append((pno, joined))
            # discussion dropped
        else:
            results.append((pno, joined))      # no Results heading: keep it all
    # one legend per figure number: keep the longest
    best = {}
    for lg in legends:
        if lg[0] not in best or len(lg[2]) > len(best[lg[0]][2]):
            best[lg[0]] = lg
    legends = [lg for lg in legends if best[lg[0]] is lg]
    for lg in legends:
        if len(lg[2]) > LEGEND_CHARS:
            lg[2] = lg[2][:LEGEND_CHARS] + " [...]"
    for lg in loose:
        lg[2] = lg[2][:LEGEND_CHARS]
    return has_results, front, results, legends + loose, methods


def render(stem, orig_chars, has_results, front, results, legends, methods):
    out = []

    def block_list(blocks, cap=None):
        lines, last, used = [], None, 0
        for pno, txt in blocks:
            if cap is not None and used >= cap:
                lines.append("[... rest of section dropped ...]")
                break
            if pno != last:
                lines.append(f"[p{pno}]")
                last = pno
            if cap is not None:
                txt = txt[:cap - used]
            used += len(txt)
            lines.append(txt)
        return lines

    out.append(f"# {stem}")
    if not has_results:
        out.append("NOTE: no Results heading was found; everything except references and "
                   "most of Methods is kept below.")
    if has_results:
        out.append("## ABSTRACT / FRONT")
        out += block_list(front, FRONT_CHARS)
    out.append("## RESULTS" if has_results else "## TEXT")
    out += block_list(results)
    out.append("## FIGURE LEGENDS")
    if legends:
        for num, pno, txt in legends:
            label = "Figure " + num if num != "?" else "Legend (figure number not found)"
            out.append(f"[p{pno}] {label}: {txt}" if num == "?" else f"[p{pno}] {txt}")
    else:
        out.append("(none found by the script; check the Results text above)")
    out.append("## METHODS (only paragraphs that mention stimulation or recording)")
    out += block_list(methods, METH_TOTAL_CHARS)
    text = "\n\n".join(out) + "\n"
    return text


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    stems = sys.argv[1:] or sorted(f[:-4] for f in os.listdir(TEXT_DIR) if f.endswith(".txt"))
    rows = []
    for stem in stems:
        pages = read_pages(stem)
        orig = sum(len(p) for p in pages)
        has_results, front, results, legends, methods = trim(pages)
        text = render(stem, orig, has_results, front, results, legends, methods)
        with open(os.path.join(OUT_DIR, stem + ".txt"), "w", encoding="utf-8") as f:
            f.write(text)
        rows.append({
            "stem": stem, "orig_chars": orig, "trimmed_chars": len(text),
            "ratio": round(len(text) / orig, 2) if orig else 0,
            "has_results": has_results, "n_legends": len(legends),
            "legend_chars": sum(len(lg[2]) for lg in legends),
            "results_chars": sum(len(t) for _, t in results),
            "methods_chars": sum(len(t) for _, t in methods),
            # figure-legend-looking strings in the original, for a sanity check
            "figure_mentions": len(re.findall(r"(?m)^\s*(?:Figure|Fig\.?)\s*S?\d+\s*[.:|]",
                                              "\n".join(pages))),
        })
    with open(os.path.join(ROOT, "trim_report.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    tot_o = sum(r["orig_chars"] for r in rows)
    tot_t = sum(r["trimmed_chars"] for r in rows)
    print(f"{len(rows)} papers: {tot_o:,} -> {tot_t:,} chars ({tot_t / tot_o:.0%})")
    print("no Results heading:", sum(not r["has_results"] for r in rows))
    print("no legends found:", sum(r["n_legends"] == 0 for r in rows))


if __name__ == "__main__":
    main()
