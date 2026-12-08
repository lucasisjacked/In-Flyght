"""Phase 7 version 2: cross-validation summary (results/phase7/protocol_v2.md, "Cross-validation").

Reads the held-out predictions of the three fold fits (results/phase7/v2/v2_fold<k>_heldout.csv) and
Shiu's whole-brain train predictions (Phase 4 rows: results/phase5/baseline_train.csv; round-2 rows:
results/phase7/v2/baseline_round2_train.csv), and compares them on the same 194 train rows. Test rows
are never read.   python3 src/cv8.py [--prefix v2]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from score import balanced_accuracy, bootstrap_difference, confusion, sign_test  # noqa: E402

P5, V2 = ROOT / "results" / "phase5", ROOT / "results" / "phase7" / "v2"


def per_group(df: pd.DataFrame, col: str) -> dict:
    return {g: {"n": int(len(x)), "balanced_accuracy": round(balanced_accuracy(x.outcome_sign, x[col]), 4)} for g, x in df.groupby("group")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prefix", default="v2")
    a_ = ap.parse_args()
    cv = pd.concat([pd.read_csv(V2 / f"{a_.prefix}_fold{k}_heldout.csv").assign(fold=k) for k in (1, 2, 3)], ignore_index=True)
    shiu = pd.concat([pd.read_csv(P5 / "baseline_train.csv"), pd.read_csv(V2 / "baseline_round2_train.csv")], ignore_index=True)
    assert len(cv) == len(shiu) == 194 and set(cv.exp_id) == set(shiu.exp_id)
    cv = cv.merge(shiu[["exp_id", "pred_sign"]].rename(columns={"pred_sign": "shiu_pred"}), on="exp_id")
    out = {"rows": int(len(cv)), "v2_cv_balanced_accuracy": round(balanced_accuracy(cv.outcome_sign, cv.pred_sign), 4),
           "shiu_balanced_accuracy": round(balanced_accuracy(cv.outcome_sign, cv.shiu_pred), 4)}
    out["per_fold"] = {int(k): {"n": int(len(x)), "v2": round(balanced_accuracy(x.outcome_sign, x.pred_sign), 4),
                                "shiu": round(balanced_accuracy(x.outcome_sign, x.shiu_pred), 4),
                                "calls_changed": int((x.pred_sign != x.shiu_pred).sum())} for k, x in cv.groupby("fold")}
    for c in (1, 0, -1):
        s = cv.outcome_sign == c
        out[f"recall_{c:+d}"] = {"v2_cv": round(float((cv.pred_sign[s] == c).mean()), 4), "shiu": round(float((cv.shiu_pred[s] == c).mean()), 4), "n": int(s.sum())}
    out["confusion_v2_cv"] = confusion(cv.outcome_sign, cv.pred_sign).to_dict()
    a = cv[["exp_id", "split_group", "outcome_sign", "pred_sign"]]
    b = cv[["exp_id", "outcome_sign"]].assign(pred_sign=cv.shiu_pred)
    out["bootstrap_v2_minus_shiu"] = bootstrap_difference(a, b)
    out["sign_test"] = sign_test(a, b)
    bs, st = out["bootstrap_v2_minus_shiu"], out["sign_test"]
    out["improvement_in_cv"] = bool(bs["ci95_low"] > 0 and st["p_two_sided"] < 0.05)
    json.dump(out, open(V2 / f"cv_summary_{a_.prefix}.json", "w"), indent=1)
    cv.to_csv(V2 / f"cv_predictions_{a_.prefix}.csv", index=False)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
