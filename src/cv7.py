"""Phase 7: cross-validation summary (results/phase7/protocol.md, section 4).

Reads the held-out predictions of the three leave-one-paper-out fits
(results/phase7/v1_fold_<paper>_heldout.csv) and Shiu's whole-brain train
predictions (results/phase5/baseline_train.csv), and compares them on the same
133 train rows. Test rows are never read.

  python3 src/cv7.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from score import balanced_accuracy, bootstrap_difference, confusion, sign_test  # noqa: E402

P5, P7 = ROOT / "results" / "phase5", ROOT / "results" / "phase7"
PAPERS = ("franconville2018", "shiu2022", "shiu2024")


def per_paper(df: pd.DataFrame, col: str) -> dict:
    return {g: {"n": int(len(x)), "balanced_accuracy": round(balanced_accuracy(x.outcome_sign, x[col]), 4),
                "accuracy": round(float((x.outcome_sign == x[col]).mean()), 4)} for g, x in df.groupby("group")}


def main():
    cv = pd.concat([pd.read_csv(P7 / f"v1_fold_{p}_heldout.csv") for p in PAPERS], ignore_index=True)
    shiu = pd.read_csv(P5 / "baseline_train.csv")
    assert len(cv) == len(shiu) == 133 and set(cv.exp_id) == set(shiu.exp_id)
    cv = cv.merge(shiu[["exp_id", "pred_sign"]].rename(columns={"pred_sign": "shiu_pred"}), on="exp_id")
    out = {"rows": int(len(cv)),
           "v1_cv_balanced_accuracy": round(balanced_accuracy(cv.outcome_sign, cv.pred_sign), 4),
           "shiu_balanced_accuracy": round(balanced_accuracy(cv.outcome_sign, cv.shiu_pred), 4),
           "v1_cv_per_paper": per_paper(cv, "pred_sign"), "shiu_per_paper": per_paper(cv, "shiu_pred")}
    for c in (1, 0, -1):
        s = cv.outcome_sign == c
        out[f"recall_{c:+d}"] = {"v1_cv": round(float((cv.pred_sign[s] == c).mean()), 4),
                                 "shiu": round(float((cv.shiu_pred[s] == c).mean()), 4), "n": int(s.sum())}
    out["confusion_v1_cv"] = confusion(cv.outcome_sign, cv.pred_sign).to_dict()
    a = cv[["exp_id", "split_group", "outcome_sign", "pred_sign"]]
    b = cv[["exp_id", "outcome_sign"]].assign(pred_sign=cv.shiu_pred)
    out["bootstrap_v1_minus_shiu"] = bootstrap_difference(a, b)
    out["sign_test"] = sign_test(a, b)
    bs, st = out["bootstrap_v1_minus_shiu"], out["sign_test"]
    out["improvement_in_cv"] = bool(bs["ci95_low"] > 0 and st["p_two_sided"] < 0.05)
    json.dump(out, open(P7 / "cv_summary.json", "w"), indent=1)
    cv.to_csv(P7 / "cv_predictions.csv", index=False)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
