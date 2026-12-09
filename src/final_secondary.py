"""Descriptive secondary metrics for the final test (after the primary result was known).

The metric list is the one declared before any test score existed (results/phase7/protocol.md
Amendment 1: macro-F1, MCC, quadratic weighted kappa, opposite-sign errors, threshold-free AUCs,
rank correlation of the change in Hz with the true sign, within-paper correlation with measured
effect size). Computed here from the saved test predictions (results/phase7/final_test/*_test.csv);
no model is run on any test row. Nothing here is a decision rule: the primary result
(Amendment 2) stands whatever these show. Lucas asked for a measure that uses how large the
change is, on 2026-12-09.

  python3 src/final_secondary.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from metrics7 import bootstrap_differences, metric_dict, size_correlations  # noqa: E402

OUT = ROOT / "results" / "phase7" / "final_test"
ORDER = ("shiu", "fit5", "fit5_low", "v1", "v2")


def main():
    exp = pd.read_csv(ROOT / "benchmark" / "experiments.csv", usecols=["exp_id", "outcome_size"])
    data = {}
    for m in ORDER:
        d = pd.read_csv(OUT / f"{m}_test.csv").merge(exp, on="exp_id", how="left").sort_values("exp_id").reset_index(drop=True)
        d["screen"] = d.screen.astype(bool)
        data[m] = d
    tables, diffs = {}, []
    for name, which in (("combined", None), ("phase4", "phase4"), ("round2", "round2")):
        sub = {m: (d if which is None else d[d.test_set == which].reset_index(drop=True)) for m, d in data.items()}
        tables[name] = pd.DataFrame({m: metric_dict(d.outcome_sign.to_numpy(), d.pred_sign.to_numpy().copy(),
                                                    d.mean_delta_hz.to_numpy(), d.screen.to_numpy()) for m, d in sub.items()})
        if which is None:
            for m in ORDER[1:]:
                t = bootstrap_differences(sub[m], sub["shiu"], 4000)     # model minus Shiu
                t.insert(0, "model", m)
                diffs.append(t)
    with pd.ExcelWriter if False else open(OUT / "secondary_metrics_test.txt", "w") as f:
        for name, t in tables.items():
            f.write(f"== {name} ==\n{t.round(3).to_string()}\n\n")
        sizes = {m: size_correlations(d) for m, d in data.items()}
        for m, s in sizes.items():
            f.write(f"== within-paper correlation of mean change with measured effect size, {m} ==\n{s.round(3).to_string() if len(s) else '(no paper with at least 8 sized test rows)'}\n\n")
    for name, t in tables.items():
        t.to_csv(OUT / f"secondary_metrics_test_{name}.csv")
    dd = pd.concat(diffs, ignore_index=True).rename(columns={"reference_minus_other": "model_minus_shiu"})
    dd.to_csv(OUT / "secondary_metrics_test_vs_shiu.csv", index=False)
    show = ["balanced_accuracy", "accuracy", "macro_f1", "mcc", "quadratic_weighted_kappa", "opposite_sign_errors",
            "auc_macro", "auc_+1_vs_rest", "auc_-1_vs_rest", "auc_0_vs_rest", "spearman_delta_vs_sign"]
    print(tables["combined"].loc[show].round(3).to_string())
    print()
    for m in ("v2", "v1", "fit5"):
        x = dd[(dd.model == m) & dd.metric.isin(["auc_macro", "quadratic_weighted_kappa", "macro_f1", "spearman_delta_vs_sign"])]
        print(m, "minus shiu:", "; ".join(f"{r.metric} {r.model_minus_shiu:+.3f} ({r.ci95_low:+.3f} to {r.ci95_high:+.3f})" for r in x.itertuples()))
    print()
    for name in ("phase4", "round2"):
        print(name, "AUC macro:", tables[name].loc["auc_macro"].round(3).to_dict())
    print()
    print((OUT / "secondary_metrics_test.txt").read_text().split("== within")[1][:1500] if "== within" in (OUT / "secondary_metrics_test.txt").read_text() else "")


if __name__ == "__main__":
    main()
