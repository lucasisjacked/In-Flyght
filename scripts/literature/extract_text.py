#!/usr/bin/env python3
"""Turn the round-2 paper PDFs into text and short per-paper snippet files.

Runs inside Lucas's FlightCheck_papers folder (needs `pdftotext` from poppler;
no other packages). For every PDF in pdfs/ and every PMC article.html in pmc/:

  text/<stem>.txt         full text, one page per form feed (for checking quotes)
  snippets/<stem>.md      figure legends + Results sentences that mention an
                          activation tool AND a recording/response term, with
                          page numbers. This is what gets read for row extraction,
                          instead of the whole PDF.
  screen.csv              one line per paper: keyword counts and a category
                          (A likely / B maybe / C unlikely) to decide reading order.

No model is involved: this is plain text extraction and keyword counting. The
snippets are a filter, not an extraction. A row is only written after reading
the paper's own words, and every evidence quote is checked against text/.

Usage:  python3 extract_text.py [--force]
Re-running skips PDFs whose text file is newer than the PDF.
"""
import csv
import html
import html.parser
import os
import re
import subprocess
import sys
import unicodedata

ROOT = os.path.dirname(os.path.abspath(__file__))
TEXT_DIR = os.path.join(ROOT, "text")
SNIP_DIR = os.path.join(ROOT, "snippets")

# ---------------------------------------------------------------- keyword sets
ACT = re.compile(r"CsChrimson|Chrimson|ReaChR|ChR2|channelrhodopsin|CsChR|Chronos|"
                 r"TrpA1|P2X2|optogenetic|photoactivat|photostimulat|photo-stimulat|"
                 r"light[- ]activat|thermogenetic|ATP (?:application|puff|pressure)|"
                 r"paired (?:whole-cell |patch[- ]clamp )?recording|current injection|"
                 r"depolarizing current|injected current", re.I)
REC = re.compile(r"GCaMP|calcium imaging|Ca2\+ imaging|Ca\s?2\+ imaging|whole[- ]cell|"
                 r"patch[- ]clamp|electrophysiolog|ΔF/F|DF/F|dF/F|current[- ]clamp|"
                 r"voltage[- ]clamp|extracellular recording|loose[- ]patch|EPSP|IPSP|"
                 r"EPSC|IPSC|PSP|firing rate|spike rate|membrane potential", re.I)
ACT_VERB = re.compile(r"\bactivat|\bstimulat", re.I)
RESP = re.compile(r"respon|depolariz|hyperpolariz|excit|inhibit|suppress|fluorescence|"
                  r"firing|spik|EPSP|IPSP|EPSC|IPSC|PSP|calcium|ΔF/F|dF/F", re.I)
INH = re.compile(r"inhibit|suppress|hyperpolariz|IPSP|IPSC|decrease in (?:fluorescence|"
                 r"calcium|activity|firing)|reduced (?:fluorescence|calcium|activity|firing)", re.I)
NULL = re.compile(r"did not respond|no response|not respond|no significant (?:change|response)|"
                  r"unaffected|no detectable|did not (?:change|elicit|evoke|alter|affect)|"
                  r"no (?:change|effect) (?:in|on)", re.I)
EXC = re.compile(r"excit|depolariz|EPSP|EPSC|increase(?:d)? (?:in )?(?:fluorescence|calcium|"
                 r"activity|firing)|evoked|elicited", re.I)
FLYWIRE = re.compile(r"FlyWire|hemibrain|neuPrint|connectome", re.I)
LARVA = re.compile(r"\blarva(?:e|l)?\b", re.I)
ADULT = re.compile(r"\badults?\b", re.I)

LEGEND_START = re.compile(r"^(?:Figure|Fig\.?)\s*(S?\d+)\s*(?:[.:|]|$)")
# a legend continues into the next block only if that block starts with a panel
# label: "(A)", "(B and C)", "(D–F)" (Cell style) or "a, " / "b. " (Nature style)
PANEL_START = re.compile(r"^\([A-Z](?:[A-Z0-9,–\- ]|and){0,20}\)\s|^[a-h][,.]\s+[A-Z]")
HEADINGS = {
    "abstract": "front", "summary": "front", "introduction": "front",
    "results": "results", "results and discussion": "results",
    "discussion": "discussion", "conclusion": "discussion", "conclusions": "discussion",
    "references": "refs", "references and notes": "refs", "bibliography": "refs",
    "star★methods": "methods", "star methods": "methods", "star+methods": "methods",
    "experimental procedures": "methods", "materials and methods": "methods",
    "methods": "methods", "method details": "methods", "online methods": "methods",
    "key resources table": "methods",
    # short admin blocks: NIH author manuscripts print these on page 1, before the
    # main text, so they must not switch the reader into "references" for good
    "acknowledgments": "admin", "acknowledgements": "admin",
    "supplemental information": "admin", "supplementary information": "admin",
    "author contributions": "admin",
}
ADMIN_CHARS = 2500         # an admin section is skipped for at most this many characters
ABBREV = re.compile(r"\b(?:Fig|Figs|et al|e\.g|i\.e|vs|ca|approx|resp|ref|Refs|Eq|n|No|St|Dr)\.\s",
                    re.I)

MAX_HIT_CHARS = 12000      # cap on Results sentences per snippet file
MAX_LEGEND_CHARS = 3500    # cap on one figure legend


def norm(s):
    s = unicodedata.normalize("NFKC", s)
    return s.replace("­", "").replace("‐", "-").replace("‑", "-")


# ---------------------------------------------------------------- loading text
def pdf_pages(pdf, txt, force):
    if force or not os.path.exists(txt) or os.path.getmtime(txt) < os.path.getmtime(pdf):
        subprocess.run(["pdftotext", "-enc", "UTF-8", pdf, txt], check=False,
                       stderr=subprocess.DEVNULL, timeout=120)
    if not os.path.exists(txt):
        return []
    with open(txt, encoding="utf-8", errors="replace") as f:
        return norm(f.read()).split("\f")


class _HTMLText(html.parser.HTMLParser):
    BLOCK = {"p", "div", "h1", "h2", "h3", "h4", "li", "tr", "figcaption", "caption",
             "section", "br", "table", "title", "dt", "dd"}
    SKIP = {"script", "style", "nav", "header", "footer"}

    def __init__(self):
        super().__init__()
        self.out, self.skip = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self.skip += 1
        elif tag in self.BLOCK:
            self.out.append("\n\n")

    def handle_endtag(self, tag):
        if tag in self.SKIP:
            self.skip = max(0, self.skip - 1)
        elif tag in self.BLOCK:
            self.out.append("\n\n")

    def handle_data(self, data):
        if not self.skip:
            self.out.append(data.replace("\n", " "))


def html_pages(path, txt):
    p = _HTMLText()
    with open(path, encoding="utf-8", errors="replace") as f:
        p.feed(f.read())
    text = norm(html.unescape("".join(p.out)))
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n\s*\n\s*(\n\s*)+", "\n\n", text)
    with open(txt, "w", encoding="utf-8") as f:
        f.write(text)
    return [text]


# ---------------------------------------------------------------- structure
def heading_of(line):
    key = re.sub(r"\s+", " ", line.strip().lower()).rstrip(":.")
    return HEADINGS.get(key) if len(key) < 40 else None


def is_legend_start(line):
    return bool(LEGEND_START.match(line)) and not re.match(
        r"^(?:Figure|Fig\.?)\s*S?\d+[A-Za-z(]", line)


def _join(lines):
    joined = lines[0]
    for ln in lines[1:]:
        if re.search(r"[a-z]-$", joined) and ln[:1].islower():
            joined = joined[:-1] + ln          # undo end-of-line hyphenation
        else:
            joined += " " + ln
    return joined


def items_of(pages):
    """Yield ("heading", section, page) or ("block", page, first_line, joined_text).

    Blocks are split at blank lines, at section-heading lines and at lines that
    start a figure legend, since pdftotext often runs these into the body text.
    """
    for pno, page in enumerate(pages, 1):
        buf = []
        for raw in page.split("\n"):
            ln = raw.strip()
            sec = heading_of(ln) if ln else None
            if not ln or sec or is_legend_start(ln):
                if buf:
                    yield ("block", pno, buf[0], _join(buf))
                    buf = []
                if sec:
                    yield ("heading", sec, pno)
                    continue
                if not ln:
                    continue
            buf.append(ln)
        if buf:
            yield ("block", pno, buf[0], _join(buf))


def walk(items):
    """Yield ("heading", section, page) unchanged, and ("block", section, page, first_line,
    joined) with the section each block belongs to.

    An "admin" section (author contributions, acknowledgements) is skipped for a short
    stretch and then the earlier section resumes.  Real reference lists always have
    their own "References" heading, which switches the section for good.
    """
    section, prev, budget = "front", "front", 0
    for it in items:
        if it[0] == "heading":
            if it[1] == "admin":
                if section != "admin":
                    prev = section
                section, budget = "admin", ADMIN_CHARS
            else:
                section = it[1]
            yield it
            continue
        _, pno, first, joined = it
        if section == "admin":
            if budget > 0 and not is_legend_start(first):
                budget -= len(joined)
                yield ("block", "admin", pno, first, joined)
                continue
            section = prev
        yield ("block", section, pno, first, joined)


def sentences(text):
    protected = ABBREV.sub(lambda m: m.group(0).replace(". ", ".\u0000"), text)
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z(\[])", protected)
    return [p.replace("\u0000", " ").strip() for p in parts if p.strip()]


def analyse(pages):
    items = list(items_of(pages))
    has_results = any(it[0] == "heading" and it[1] == "results" for it in items)
    legends, body = [], []      # legends: [num, page, text]; body: (page, text)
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
        if cur is not None and PANEL_START.match(joined) and len(cur[2]) < MAX_LEGEND_CHARS:
            cur[2] += " " + joined
            continue
        cur = None
        if section in ("refs", "methods", "admin"):
            continue
        if has_results and section != "results":
            continue
        body.append((pno, joined))
    # one legend per figure number: keep the longest (drops bare "Figure 2" labels
    # that author manuscripts print on the figure pages)
    best = {}
    for lg in legends:
        if lg[0] not in best or len(lg[2]) > len(best[lg[0]][2]):
            best[lg[0]] = lg
    legends = [lg for lg in legends if best[lg[0]] is lg]
    for lg in legends:
        if len(lg[2]) > MAX_LEGEND_CHARS:
            lg[2] = lg[2][:MAX_LEGEND_CHARS] + " [...]"
    return has_results, legends, body


def count(rx, text):
    return len(rx.findall(text))


def hit_sentences(body):
    hits = []
    for pno, text in body:
        sents = sentences(text)
        for i, s in enumerate(sents):
            if not ((ACT.search(s) or ACT_VERB.search(s)) and (REC.search(s) or RESP.search(s))):
                continue
            score = (2 * count(ACT, s) + count(REC, s) + 3 * count(INH, s) + 3 * count(NULL, s)
                     + count(ACT_VERB, s))
            ctx = " ".join(sents[max(0, i - 1): i + 2])
            hits.append([score, pno, ctx, len(hits)])
    # merge overlapping contexts, keep the highest-scoring ones within the cap
    seen, kept, used = set(), [], 0
    for h in sorted(hits, key=lambda x: -x[0]):
        if h[2] in seen:
            continue
        if used + len(h[2]) > MAX_HIT_CHARS:
            break
        seen.add(h[2])
        kept.append(h)
        used += len(h[2])
    kept.sort(key=lambda x: x[3])
    return len(hits), kept


def relevant(text):
    return bool(ACT.search(text) or REC.search(text)
                or (ACT_VERB.search(text) and RESP.search(text)))


# ---------------------------------------------------------------- main
def load_manifest():
    info = {}
    path = os.path.join(ROOT, "manifest.csv")
    if os.path.exists(path):
        with open(path, encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                if r.get("saved_to"):
                    p = r["saved_to"].replace("\\", "/")
                    info[os.path.splitext(os.path.basename(p))[0]] = r
    return info


def sources():
    out = []
    pdf_dir = os.path.join(ROOT, "pdfs")
    for name in sorted(os.listdir(pdf_dir)):
        if name.lower().endswith(".pdf"):
            out.append((os.path.splitext(name)[0], "pdf", os.path.join(pdf_dir, name)))
    pmc_dir = os.path.join(ROOT, "pmc")
    if os.path.isdir(pmc_dir):
        for d in sorted(os.listdir(pmc_dir)):
            art = os.path.join(pmc_dir, d, "article.html")
            if os.path.exists(art):
                out.append((d, "pmc_html", art))
    return out


def main():
    force = "--force" in sys.argv
    os.makedirs(TEXT_DIR, exist_ok=True)
    os.makedirs(SNIP_DIR, exist_ok=True)
    manifest = load_manifest()
    rows = []
    for stem, kind, path in sources():
        txt = os.path.join(TEXT_DIR, stem + ".txt")
        pages = pdf_pages(path, txt, force) if kind == "pdf" else html_pages(path, txt)
        full = "\n".join(pages)
        m = manifest.get(stem, {})
        has_results, legends, body = analyse(pages)
        body_text = " ".join(t for _, t in body)
        rel_legends = [lg for lg in legends if relevant(lg[2])]
        scope = body_text + " " + " ".join(lg[2] for lg in legends)
        n_hits, kept = hit_sentences(body)

        c = {k: count(rx, scope) for k, rx in
             (("act", ACT), ("rec", REC), ("inh", INH), ("null", NULL), ("exc", EXC),
              ("flywire", FLYWIRE))}
        larva, adult = count(LARVA, full), count(ADULT, full)
        larval_flag = larva >= 10 and larva > 2 * adult     # a warning, not a filter
        if len(full) < 5000:
            cat = "X_no_text"
        elif c["act"] >= 2 and c["rec"] >= 2 and n_hits >= 3:
            cat = "A_likely"
        elif (c["act"] >= 1 or n_hits >= 3) and c["rec"] >= 1:
            cat = "B_maybe"
        else:
            cat = "C_unlikely"

        lines = [f"# {m.get('paper', stem)}", "",
                 f"file: {os.path.relpath(path, ROOT)} | text: text/{stem}.txt | "
                 f"group {m.get('group', '?')} priority {m.get('priority', '?')} | "
                 f"category {cat}" + (" | WARNING: mentions larvae a lot" if larval_flag else ""),
                 f"pages {len(pages)} | Results heading found: {has_results} | "
                 f"activation terms {c['act']}, recording terms {c['rec']}, "
                 f"inhibition terms {c['inh']}, no-change terms {c['null']}", ""]
        lines.append("## Figure legends that mention activation or recording")
        for num, pno, text in rel_legends:
            lines += ["", f"**Figure {num}** (p. {pno}): {text}"]
        others = [lg for lg in legends if lg not in rel_legends]
        if others:
            lines += ["", "Other legends (titles only): " + "; ".join(
                f"Fig. {n} (p. {p}): {t[:110]}" for n, p, t in others)]
        lines += ["", f"## Results sentences with activation + response terms "
                      f"({len(kept)} of {n_hits} kept)"]
        for score, pno, ctx, _ in kept:
            lines += ["", f"- (p. {pno}) {ctx}"]
        snippet = "\n".join(lines) + "\n"
        with open(os.path.join(SNIP_DIR, stem + ".md"), "w", encoding="utf-8") as f:
            f.write(snippet)

        rows.append({
            "stem": stem, "paper": m.get("paper", ""), "group": m.get("group", ""),
            "priority": m.get("priority", ""), "in_manifest": bool(m), "source": kind,
            "pages": len(pages), "chars": len(full), "results_heading": has_results,
            "n_legends": len(legends), "n_relevant_legends": len(rel_legends),
            **c, "larva": larva, "adult": adult, "larval_flag": larval_flag,
            "hit_sentences": n_hits,
            "snippet_chars": len(snippet), "category": cat})
        print(f"{cat:11s} {len(snippet):6d} {stem}", flush=True)

    rows.sort(key=lambda r: (r["category"], -r["inh"] - r["null"], -r["hit_sentences"]))
    with open(os.path.join(ROOT, "screen.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    by = {}
    for r in rows:
        by[r["category"]] = by.get(r["category"], 0) + 1
    print("papers:", len(rows), by)
    print("snippet chars total:", sum(r["snippet_chars"] for r in rows))


if __name__ == "__main__":
    main()
