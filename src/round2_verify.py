"""Round 2 extraction: check the extraction output and merge the batches.

Reads benchmark/round2/{rows,params,rejected}_<batch>.csv and the saved paper
texts data/round2_text/<drive_file_id>.txt. A row is VERIFIED only if
  - its header and required fields are right (outcome_sign in 1/0/-1, a figure
    or table, both cell types, an evidence quote, a paper file), and
  - its `evidence` quote appears in that paper's saved text (compared with case,
    whitespace, punctuation and hyphenation ignored, so only a real paraphrase
    or an invented sentence fails).
Writes
  benchmark/round2_rows.csv          verified benchmark rows (what the user gets)
  benchmark/round2_rows_failed.csv   rows that failed a check, with the reason
  benchmark/round2_rows_review.csv   verified quotes, but the extraction step flagged the row "LOWER CONFIDENCE"
  benchmark/round2_params.csv        verified parameter rows
  benchmark/round2_params_failed.csv
  benchmark/round2_rejected.csv      papers and results left out, with reasons
and prints the line counts. The quote check says the words exist in the paper;
it does not say the row's sign or cell types are right. Spot-check rows
(benchmark/round2_spotcheck.md) are the second check.

    python3 src/round2_verify.py
"""
from __future__ import annotations

import re
import sys
import unicodedata
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
R2 = ROOT / "benchmark" / "round2"
TEXT = ROOT / "data" / "round2_text"

ROW_COLS = ["paper", "drive_file_id", "source_doi", "figure_panel", "stim_cell_type", "stim_driver_or_ids",
            "readout_cell_type", "readout_driver_or_ids", "stim_method", "stim_details", "readout_method",
            "outcome_sign", "effect_size", "effect_units", "evidence", "evidence_section", "n_animals",
            "stats_reported", "flywire_names_given", "notes"]
PARAM_COLS = ["paper", "drive_file_id", "source_doi", "figure_or_table", "cell_types", "quantity", "value", "units",
              "method", "n", "evidence", "notes"]
REJ_COLS = ["paper", "drive_file_id", "file_title", "reason"]
ROW_REQUIRED = ["paper", "drive_file_id", "figure_panel", "stim_cell_type", "readout_cell_type", "stim_method",
                "readout_method", "outcome_sign", "evidence"]
PARAM_REQUIRED = ["paper", "drive_file_id", "figure_or_table", "cell_types", "quantity", "value", "evidence"]
MIN_QUOTE_CHARS = 25


def squash(s: str) -> str:
    """Lowercase letters and digits only, after Unicode normalization (so ligatures,
    typographic dashes and quotes, soft hyphens and line-break hyphens don't matter)."""
    s = unicodedata.normalize("NFKD", str(s))
    s = s.replace("­", "")
    s = re.sub(r"-\s*\n\s*", "", s)       # a word split by a line-break hyphen
    return re.sub(r"[^0-9a-z]+", "", s.lower())


_text_cache: dict[str, str] = {}


def paper_text(file_id: str) -> str | None:
    if file_id not in _text_cache:
        p = TEXT / f"{file_id}.txt"
        _text_cache[file_id] = squash(p.read_text(encoding="utf-8", errors="replace")) if p.exists() else None
    return _text_cache[file_id]


def check_quote(file_id: str, quote: str) -> str | None:
    """None if the quote is in the paper's text, else the reason."""
    t = paper_text(file_id)
    if t is None:
        return "paper text not saved"
    q = squash(quote)
    if len(q) < MIN_QUOTE_CHARS:
        return "evidence quote too short or empty"
    # quotes may join pieces with an ellipsis; each piece must be in the text
    pieces = [squash(x) for x in re.split(r"\.\.\.|…|\[\.\.\.\]|\[…\]", quote) if len(squash(x)) >= 12]
    if not pieces:
        return "evidence quote too short or empty"
    for pc in pieces:
        if pc not in t:
            return "evidence quote not found in the paper text"
    return None


def load_batches(kind: str, cols: list[str]):
    frames, problems = [], []
    for p in sorted(R2.glob(f"{kind}_*.csv")):
        if p.stem.endswith("_files"):
            continue
        try:
            d = pd.read_csv(p, dtype=str, keep_default_na=False)
        except Exception as e:                              # noqa: BLE001
            problems.append(f"{p.name}: unreadable ({e})")
            continue
        if list(d.columns) != cols:
            problems.append(f"{p.name}: header is {list(d.columns)}, expected {cols}")
            continue
        d.insert(0, "batch", p.stem.split("_")[-1])
        frames.append(d)
    return (pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=["batch"] + cols)), problems


def verify_rows(d: pd.DataFrame, required: list[str], extra=None):
    ok, bad = [], []
    for r in d.to_dict("records"):
        why = [f"missing {c}" for c in required if not str(r.get(c, "")).strip()]
        if extra:
            why += extra(r)
        if not why:
            q = check_quote(r["drive_file_id"], r["evidence"])
            if q:
                why.append(q)
        (bad if why else ok).append({**r, "failed_check": "; ".join(why)} if why else r)
    return pd.DataFrame(ok), pd.DataFrame(bad)


def row_extra(r) -> list[str]:
    s = str(r.get("outcome_sign", "")).strip()
    return [] if s in {"1", "0", "-1", "+1"} else [f"outcome_sign '{s}' is not 1, 0 or -1"]


def main():
    rows, p1 = load_batches("rows", ROW_COLS)
    params, p2 = load_batches("params", PARAM_COLS)
    rej, p3 = load_batches("rejected", REJ_COLS)
    for msg in p1 + p2 + p3:
        print("PROBLEM:", msg)
    ok, bad = verify_rows(rows, ROW_REQUIRED, row_extra)
    if len(ok):
        ok["outcome_sign"] = ok.outcome_sign.str.replace("+", "", regex=False).astype(int)
        ok = ok.drop_duplicates(["drive_file_id", "figure_panel", "stim_cell_type", "readout_cell_type", "outcome_sign"])
    # rows the extraction step itself marked as lower confidence (for example a 0 read from
    # "only X responded" instead of an explicit no-response statement) are held out for review
    review = ok[ok.notes.str.upper().str.contains("LOWER CONFIDENCE")] if len(ok) else ok
    ok = ok.drop(review.index) if len(ok) else ok
    review.drop(columns=["batch"], errors="ignore").to_csv(ROOT / "benchmark" / "round2_rows_review.csv", index=False)
    pok, pbad = verify_rows(params, PARAM_REQUIRED)
    retyped = {l.strip() for l in open(R2 / "retyped_text_ids.txt") if l.strip() and not l.startswith("#")}
    for df in (ok, review, pok):
        if len(df):
            df["text_source"] = ["re-typed during extraction (quote check not independent)" if i in retyped
                                 else "saved from tool output" for i in df.drive_file_id]
    out = ROOT / "benchmark"
    ok.drop(columns=["batch"], errors="ignore").to_csv(out / "round2_rows.csv", index=False)
    bad.to_csv(out / "round2_rows_failed.csv", index=False)
    pok.drop(columns=["batch"], errors="ignore").to_csv(out / "round2_params.csv", index=False)
    pbad.to_csv(out / "round2_params_failed.csv", index=False)
    rej.drop(columns=["batch"], errors="ignore").to_csv(out / "round2_rejected.csv", index=False)

    def lines(p):
        return sum(1 for _ in open(p, encoding="utf-8"))
    print(f"benchmark rows: {len(rows)} written during extraction, {len(ok)} verified, {len(bad)} failed a check, "
          f"{len(review)} held for review (flagged lower confidence during extraction)")
    if len(ok):
        print("  by sign:", ok.outcome_sign.value_counts().sort_index().to_dict(), "| papers:", ok.paper.nunique())
        print("  by paper:", ok.groupby("paper").size().to_dict())
    if len(bad):
        print("  failures:", bad.failed_check.value_counts().to_dict())
    print(f"parameter rows: {len(params)} written, {len(pok)} verified, {len(pbad)} failed")
    print(f"rejected lines: {len(rej)}")
    for name in ("round2_rows.csv", "round2_params.csv", "round2_rejected.csv"):
        print(f"{name}: {lines(out / name)} lines including the header")
    return 0


if __name__ == "__main__":
    sys.exit(main())
