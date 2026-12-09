"""Descriptive size-aware metrics for the group-level cross-validation (train rows only, 194 rows).

Same metric list as src/metrics7.py (declared in results/phase7/protocol.md Amendment 1), v2's
held-out predictions (results/phase7/v2/cv_predictions_v2g.csv) against Shiu's raw weights on the
same rows. Resampling is over split groups, 4,000 resamples. No test row is read.

  python3 src/cv8_secondary.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from metrics7 import bootstrap_differences, metric_dict, size_correlations  # noqa: E402

V2 = ROOT / "results" / "phase7" / "v2"


def main():
    exp = pd.read_csv(ROOT / "benchmark" / "experiments.csv", usecols=["exp_id", "source_key", "outcome_size"])
    exp["screen"] = exp.source_key.astype(str).str.startswith("shiu2024_screen")
    cols = ["exp_id", "group", "split_group", "outcome_sign", "pred_sign", "mean_delta_hz"]
    cv = pd.read_csv(V2 / "cv_predictions_v2g.csv")[cols]
    shiu = pd.concat([pd.read_csv(ROOT / "results" / "phase5" / "baseline_train.csv"),
                      pd.read_csv(V2 / "baseline_round2_train.csv")], ignore_index=True)[cols]
    def prep(d):
        d = d.merge(exp[["exp_id", "outcome_size", "screen"]], on="exp_id", how="left")
        d["screen"] = d.screen.fillna(False).astype(bool)
        return d.sort_values("exp_id").reset_index(drop=True)
    cv, shiu = prep(cv), prep(shiu[shiu.exp_id.isin(cv.exp_id)])
    assert len(cv) == len(shiu) == 194 and (cv.exp_id.values == shiu.exp_id.values).all()
    tab = pd.DataFrame({n: metric_dict(d.outcome_sign.to_numpy(), d.pred_sign.to_numpy().copy(), d.mean_delta_hz.to_numpy(), d.screen.to_numpy())
                        for n, d in (("shiu", shiu), ("v2_cv", cv))})
    diff = bootstrap_differences(cv, shiu, 4000).rename(columns={"reference_minus_other": "v2_minus_shiu"})
    diff["excludes_0"] = (diff.ci95_low > 0) | (diff.ci95_high < 0)
    out = tab.join(diff.set_index("metric"))
    out.to_csv(V2 / "cv_secondary_metrics_v2g.csv")
    print(out.round(3).to_string())
    sz = {n: size_correlations(d) for n, d in (("shiu", shiu), ("v2_cv", cv))}
    both = sz["shiu"].merge(sz["v2_cv"], on=["group", "n"], suffixes=("_shiu", "_v2"))
    both.to_csv(V2 / "cv_size_correlations_v2g.csv", index=False)
    print("\nwithin-paper Spearman of predicted change with measured effect size (Phase 4 papers with at least 8 sized rows):")
    print(both.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
