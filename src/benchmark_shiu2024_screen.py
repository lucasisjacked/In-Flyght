"""Phase 4: Shiu et al. 2024 Fig. 2 screen -> benchmark/sources/shiu2024_screen.csv.

Source: Supplementary Table 3 of Shiu et al. 2024 (Nature 634:210,
10.1038/s41586-024-07763-9), downloaded by scripts/get_data.sh to
data/benchmark_sources/shiu2024_supplementary_tables.xlsx. Each of 106 SEZ cell
types was activated optogenetically (CsChrimson, split-GAL4) in 10 flies per
line, and rostrum extension (the MN9-driven part of proboscis extension) was
scored. The column "MN9 Optogenetic Activation Rate" is the fraction of flies
extending for the line with the highest rate (Fig. 2b legend); the per-line
fractions are in "Split-GAL4 behavioral information".

Outcome rule, the paper's own (Results, Fig. 2c): a cell type counts as causing
extension if any fly extended (fraction > 0) -> +1; otherwise 0.

Only experimental columns are copied. The table's model-prediction columns
(MN9 rates at 10-200 Hz, shortest path) are deliberately left out, so the
benchmark carries no model output.

Run: python3 src/benchmark_shiu2024_screen.py
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
XLSX = ROOT / "data" / "benchmark_sources" / "shiu2024_supplementary_tables.xlsx"
OUT = ROOT / "benchmark" / "sources" / "shiu2024_screen.csv"
SHEET = "Sup Table 3 Predicted MN9 vs. o"


def main():
    t = pd.read_excel(XLSX, sheet_name=SHEET, header=0)
    t = t.rename(columns={t.columns[0]: "cell_type", "MN9 Optogenetic Activation Rate": "extension_fraction",
                          "Split-GAL4 behavioral information": "lines"})
    t = t[["cell_type", "extension_fraction", "lines"]].dropna(subset=["cell_type"])
    t["cell_type"] = t.cell_type.astype(str).str.strip()
    assert len(t) == 106, len(t)
    assert t.extension_fraction.between(0, 1).all()
    rows = pd.DataFrame({
        "pair": t.cell_type + " -> MN9 (rostrum extension)",
        "stim_type": t.cell_type,
        "readout_type": "MN9",
        "outcome_sign": (t.extension_fraction > 0).astype(int),
        "extension_fraction": t.extension_fraction,
        "lines": t.lines.astype(str).str.strip(),
        "figure": "Fig. 2b,c; Supplementary Table 3",
        "method": "optogenetic activation (CsChrimson, split-GAL4 line) of one SEZ cell type; behavior: rostrum extension, 10 flies per line",
        "source_doi": "10.1038/s41586-024-07763-9",
    })
    OUT.parent.mkdir(parents=True, exist_ok=True)
    rows.to_csv(OUT, index=False)
    print(f"wrote {OUT.relative_to(ROOT)}: {len(rows)} rows; +1 = {int(rows.outcome_sign.sum())}, 0 = {int((rows.outcome_sign == 0).sum())}")


if __name__ == "__main__":
    main()
