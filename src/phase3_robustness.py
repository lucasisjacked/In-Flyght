"""Phase 3: which qualitative predictions survive each sweep?

Predictions, as stated in Shiu et al. 2024 and checked in Phase 1, each written
as a fixed test (thresholds chosen before looking at sweep results, from the
baseline values in results/phase1/readouts.csv):
  sugar_MN9       sugar GRNs drive MN9 at >= 10 Hz
  water_MN9       water GRNs drive MN9 at >= 1 Hz (baseline 5.7 Hz)
  bitter_suppress sugar+bitter MN9 < 50% of sugar-alone MN9
  ir94e_lowers    sugar+Ir94e MN9 < sugar-alone MN9
  JOCE_aBN1       JO-CE drives aBN1 at >= 10 Hz
  JOF_not_aBN1    JO-F drives aBN1 at < 10% of the JO-CE rate
A sweep point counts as "runaway" when more than 5,000 neurons are active
(baseline: 105-827).

Writes results/phase3/robustness.csv (one row per sweep point).
"""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
d = pd.read_csv(ROOT / "results" / "phase3" / "sweep_summary.csv")
rows = []
for (sweep, value), g in d.groupby(["sweep", "value"]):
    r = g.set_index("experiment").readout_hz
    n = g.set_index("experiment").n_active
    s, w, sb, si, ce, f = (r.get(k) for k in ["sugarR_v783", "waterR_v783", "sugarR_bitter_v783", "sugarR_ir94e_v783", "JON_CE_v783", "JON_F_v783"])
    rows.append({"sweep": sweep, "value": value,
                 "sugar_MN9": s >= 10, "water_MN9": w >= 1,
                 "bitter_suppress": (s > 0) and sb < 0.5 * s, "ir94e_lowers": (s > 0) and si < s,
                 "JOCE_aBN1": ce >= 10, "JOF_not_aBN1": (ce > 0) and f < 0.1 * ce,
                 "runaway_experiments": int((n > 5000).sum())})
out = pd.DataFrame(rows)
out.to_csv(ROOT / "results" / "phase3" / "robustness.csv", index=False)
pd.set_option("display.width", 200)
print(out.to_string(index=False))
