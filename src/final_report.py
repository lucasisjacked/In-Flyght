"""The report for the one-time final test (results/phase7/protocol_v2.md, Amendment 2).

Refuses to run until all five models are scored (results/phase7/final_test/<model>_test.csv).
Primary comparison: v2 vs shiu on the combined 94 test rows. Secondary: v1, fit5, fit5_low
vs shiu on the combined rows, Holm-corrected over those three. Each test set alone is
reported too. Improvement rule: 95% bootstrap interval (split groups, 10,000 resamples,
seed 0) of the balanced-accuracy difference above 0 AND exact sign test p < 0.05.

  python3 src/final_report.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from score import balanced_accuracy, bootstrap_difference, confusion, sign_test, summarize  # noqa: E402

OUT = ROOT / "results" / "phase7" / "final_test"
ORDER = ("shiu", "fit5", "fit5_low", "v1", "v2")
SETS = {"combined": None, "phase4": "phase4", "round2": "round2"}


def holm(p: dict) -> dict:
    items = sorted(p.items(), key=lambda kv: kv[1])
    m, adj, run = len(items), {}, 0.0
    for i, (k, v) in enumerate(items):
        run = max(run, min(1.0, (m - i) * v))
        adj[k] = round(run, 4)
    return adj


def subset(df: pd.DataFrame, which):
    return df if which is None else df[df.test_set == which].reset_index(drop=True)


def main():
    missing = [m for m in ORDER if not (OUT / f"{m}_test.csv").exists()]
    if missing:
        raise SystemExit(f"report refused: not scored yet: {missing}")
    data = {m: pd.read_csv(OUT / f"{m}_test.csv") for m in ORDER}
    ids = set(data["shiu"].exp_id)
    assert all(set(d.exp_id) == ids for d in data.values()) and len(ids) == 94
    res = {"models": {}, "comparisons": {}}
    for m, d in data.items():
        res["models"][m] = {}
        for name, which in SETS.items():
            s = subset(d, which)
            sm = summarize(s)
            s2 = s.copy()
            s2.loc[s2.screen & (s2.pred_sign == -1), "pred_sign"] = 0      # sensitivity: a -1 call on a Fig. 2 screen row counts as 0
            sm["balanced_accuracy_screen_minus1_as_0"] = round(balanced_accuracy(s2.outcome_sign, s2.pred_sign), 4)
            sm["opposite_sign_errors"] = int((s.outcome_sign * s.pred_sign == -1).sum())
            res["models"][m][name] = sm
    for name, which in SETS.items():
        ref = subset(data["shiu"], which)
        for m in ("v2", "v1", "fit5", "fit5_low"):
            a = subset(data[m], which)
            bs, st = bootstrap_difference(a, ref), sign_test(a, ref)
            res["comparisons"][f"{m}_vs_shiu_{name}"] = {
                "bootstrap": bs, "sign_test": st,
                "improvement_rule_met": bool(bs["ci95_low"] > 0 and st["p_two_sided"] < 0.05)}
    sec = {m: res["comparisons"][f"{m}_vs_shiu_combined"]["sign_test"]["p_two_sided"] for m in ("v1", "fit5", "fit5_low")}
    adj = holm(sec)
    for m in sec:
        c = res["comparisons"][f"{m}_vs_shiu_combined"]
        c["holm_adjusted_sign_p"] = adj[m]
        c["secondary_rule_met"] = bool(c["bootstrap"]["ci95_low"] > 0 and adj[m] < 0.05)
    prim = res["comparisons"]["v2_vs_shiu_combined"]
    res["primary"] = {"comparison": "v2 vs shiu, combined 94 rows", "improvement_rule_met": prim["improvement_rule_met"]}
    json.dump(res, open(OUT / "final_report.json", "w"), indent=1)
    lines = ["| model | combined BA | phase4 BA (67) | round2 BA (27) | recall +1 / 0 / -1 (combined) |", "|---|---|---|---|---|"]
    for m in ORDER:
        r = res["models"][m]
        lines.append(f"| {m} | {r['combined']['balanced_accuracy']} | {r['phase4']['balanced_accuracy']} | {r['round2']['balanced_accuracy']} | "
                     f"{r['combined']['recall_+1']} / {r['combined']['recall_+0']} / {r['combined']['recall_-1']} |")
    lines += ["", "| comparison (combined) | difference | 95% interval | calls differ | only model right | only shiu right | sign p | rule met |", "|---|---|---|---|---|---|---|---|"]
    for m in ("v2", "v1", "fit5", "fit5_low"):
        c = res["comparisons"][f"{m}_vs_shiu_combined"]
        b, s = c["bootstrap"], c["sign_test"]
        met = c["improvement_rule_met"] if m == "v2" else c["secondary_rule_met"]
        lines.append(f"| {m} - shiu{' (primary)' if m == 'v2' else ''} | {b['difference']} | {b['ci95_low']} to {b['ci95_high']} | "
                     f"{s['rows_predictions_differ']} | {s['only_a_right']} | {s['only_b_right']} | {s['p_two_sided']} | {met} |")
    (OUT / "final_report.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
