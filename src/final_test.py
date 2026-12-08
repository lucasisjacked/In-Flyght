"""The one-time final test: every model on the held-out rows, together.

Rules: results/phase7/protocol_v2.md, Amendment 2 (dated 2026-12-08, committed before
this script was run on any test row). Lucas typed permission on 2026-12-08
("test every model rn"); it is recorded in results/phase7/final_test_permission.json.

  python3 src/final_test.py                  # all five models, in order; resumable
  python3 src/final_test.py --models shiu    # a subset (same gates)

Models (weights fixed by committed files, see the amendment):
  shiu      Shiu et al. 2024 weights, no knobs
  fit5      results/phase5/fit_result.json          (Phase 5, 5 knobs)
  fit5_low  results/phase5/fit_result_low.json      (Phase 5, global scale allowed lower)
  v1        results/phase7/fit_result_v1_final.json (Phase 7 version 1, 14 knobs)
  v2        results/phase7/v2/fit_result_v2_final.json (Phase 7 version 2, 19 knobs, or Shiu's
            weights if its selection collapsed to Shiu)

Test rows: the 67 Phase 4 test rows (benchmark/split.csv) and the 27 round-2 test rows
(benchmark/split_round2.csv). Same run settings as train: whole brain, 30 scoring trials
(SCORE_SEEDS), 150 Hz input, the readout rule of src/score.py (2 Hz and p < 0.01).

This script prints progress only, never a score. Scores are first computed by
src/final_report.py, which refuses to run until all five models are scored.
Each model is scored once: a second run for a model that is already logged as scored is refused.
Chunks of 8 rows are saved as they finish, so a restart repeats at most one chunk (a chunk is
defined by theta and its row ids, so resuming does not change any row's result).
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

P5, P7 = ROOT / "results" / "phase5", ROOT / "results" / "phase7"
OUT = P7 / "final_test"
LOG = OUT / "log.csv"
PERMISSION = P7 / "final_test_permission.json"
PROTOCOL = P7 / "protocol_v2.md"
AMENDMENT_HEADING = "## Amendment 2"
ORDER = ("shiu", "fit5", "fit5_low", "v1", "v2")
FIT_FILES = {"shiu": [], "fit5": [P5 / "fit_result.json"], "fit5_low": [P5 / "fit_result_low.json"],
             "v1": [P7 / "fit_result_v1_final.json"], "v2": [P7 / "v2" / "fit_result_v2_final.json"]}
CODE_FILES = [ROOT / "src" / "final_test.py", ROOT / "src" / "final_report.py"]
CHUNK = 8


def _git(*args):
    try:
        return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    except Exception:
        return ""


def _committed(path: Path) -> bool:
    rel = str(path.relative_to(ROOT))
    return bool(_git("ls-files", rel)) and not _git("status", "--porcelain", rel)


def check_allowed(models) -> None:
    """Raises SystemExit unless every condition of Amendment 2 holds."""
    if not PERMISSION.exists() or not _committed(PERMISSION):
        raise SystemExit("test refused: results/phase7/final_test_permission.json must exist and be committed")
    perm = json.load(open(PERMISSION))
    if "test every model" not in perm.get("lucas_typed", ""):
        raise SystemExit("test refused: the permission file does not quote Lucas's typed permission")
    if not PROTOCOL.exists() or AMENDMENT_HEADING not in PROTOCOL.read_text() or not _committed(PROTOCOL):
        raise SystemExit("test refused: protocol_v2.md must contain Amendment 2 and be committed unchanged")
    for f in CODE_FILES:
        if not f.exists() or not _committed(f):
            raise SystemExit(f"test refused: {f.relative_to(ROOT)} must be committed unchanged")
    for m in ORDER:                          # all weights must be fixed before any model is scored
        for f in FIT_FILES[m]:
            if not f.exists():
                raise SystemExit(f"test refused: fitting is not finished ({f.relative_to(ROOT)} missing)")
            if not _committed(f):
                raise SystemExit(f"test refused: {f.relative_to(ROOT)} must be committed unchanged")


def round2_test_rows() -> pd.DataFrame:
    from predict import STIM_HZ, _ids
    r = pd.read_csv(ROOT / "benchmark" / "round2" / "experiments_round2.csv")
    s = pd.read_csv(ROOT / "benchmark" / "split_round2.csv")[["exp_id", "side", "split_group"]]
    d = r.merge(s, on="exp_id")
    d = d[(d.usable == "yes") & (d.side == "test")].copy()
    d["outcome_sign"] = d.outcome_sign.astype(int)
    d["calibration"] = d.calibration.astype(bool)
    d["interaction"] = False
    d["stim"] = [((_ids(x), STIM_HZ),) for x in d.stim_flywire_ids]
    d["ctrl"] = [() for _ in range(len(d))]
    d["readout"] = [_ids(x) for x in d.readout_flywire_ids]
    d["source"] = "round2"
    return d.reset_index(drop=True)


def test_rows() -> pd.DataFrame:
    from predict import load_rows
    p4 = load_rows("test")
    p4["source"] = "phase4"
    p4["calibration"] = p4.calibration.astype(bool)
    r2 = round2_test_rows()
    assert len(p4) == 67 and len(r2) == 27, (len(p4), len(r2))
    d = pd.concat([p4, r2], ignore_index=True)
    d["test_set"] = d.source
    d["screen"] = d.source_key.astype(str).str.startswith("shiu2024_screen")
    assert d.exp_id.is_unique
    return d


def model_theta(model: str):
    """(predictor kind, theta). Phase 5 models use the Phase 5 predictor, Phase 7 models Predictor8."""
    if model == "shiu":
        return "p5", None
    if model in ("fit5", "fit5_low"):
        th = json.load(open(FIT_FILES[model][0]))["theta"]
        return "p5", tuple(sorted(th.items()))
    res = json.load(open(FIT_FILES[model][0]))
    return "p8", dict(res["theta"])


def classify_frame(rows: pd.DataFrame, res: pd.DataFrame) -> pd.DataFrame:
    from score import classify
    keep = ["exp_id", "group", "split_group", "test_set", "source", "screen", "outcome_sign", "calibration",
            "stim_cell_type", "readout_cell_type"]
    out = rows[keep].merge(res, on="exp_id")
    cls = [classify(x) for x in out.delta_hz]
    out["pred_sign"] = [c[0] for c in cls]
    out["mean_delta_hz"] = [round(c[1], 4) for c in cls]
    out["p"] = [c[2] for c in cls]
    for c in ("stim_hz", "ctrl_hz", "delta_hz"):
        out[c] = [";".join(f"{v:g}" for v in x) for x in out[c]]
    return out


def score_model(model: str, rows: pd.DataFrame, workers: int) -> None:
    from predict import SCORE_SEEDS
    path = OUT / f"{model}_test.csv"
    kind, theta = model_theta(model)
    if model == "v2" and json.load(open(FIT_FILES["v2"][0])).get("collapsed_to_shiu"):
        # v2's selection fell back to Shiu's weights: its predictions are Shiu's (same rule as fit8.py)
        shiu = pd.read_csv(OUT / "shiu_test.csv")
        shiu.to_csv(path, index=False)
        print("[final_test] v2: selection collapsed to Shiu's weights; predictions copied from the shiu run", flush=True)
        return
    part = OUT / "partial"
    part.mkdir(parents=True, exist_ok=True)
    tag = hashlib.md5((json.dumps(theta if kind == "p8" else (list(theta) if theta else None), sort_keys=True) + ",".join(rows.exp_id)).encode()).hexdigest()[:10]
    t0, pieces = time.time(), []
    for k, i in enumerate(range(0, len(rows), CHUNK)):
        f = part / f"{model}_{tag}_{k:03d}.pkl"
        if f.exists():
            pieces.append(pd.read_pickle(f))
            continue
        sub = rows.iloc[i:i + CHUNK].reset_index(drop=True)
        if kind == "p5":
            from predict import Predictor
            with Predictor(sub, "whole", workers) as p:
                piece = p.run([theta], SCORE_SEEDS)[0]
        else:
            from predict8 import Predictor8
            if model == "v1":
                # version 1 was fit under its own, wider bounds (e.g. global up to 1.25); weights8 only validates against
                # the tighter v2 bounds. The weight formula is the same, so widen the validity range to v1's before the fork.
                import weights7
                import weights8
                weights8.BOUNDS.update({k: weights7.BOUNDS[k] for k in weights7.BOUNDS})
            with Predictor8(sub, "whole", workers) as p:
                piece = p.run([theta], SCORE_SEEDS)[0]
        piece.to_pickle(f)
        pieces.append(piece)
        print(f"[final_test] {model}: chunk {k + 1} of {int(np.ceil(len(rows) / CHUNK))} done, {time.time() - t0:.0f} s", flush=True)
    out = classify_frame(rows, pd.concat(pieces, ignore_index=True))
    out.to_csv(path, index=False)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="+", default=list(ORDER), choices=ORDER)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--resume", action="store_true", help="skip models already logged as scored (after a crash or restart)")
    a = ap.parse_args()
    models = [m for m in ORDER if m in a.models]
    check_allowed(models)
    OUT.mkdir(parents=True, exist_ok=True)
    rows = test_rows()
    head = _git("rev-parse", "HEAD")
    for m in models:
        done = LOG.exists() and ((pd.read_csv(LOG).model == m) & (pd.read_csv(LOG).status == "scored")).any()
        if done and a.resume:
            print(f"[final_test] {m} already scored, skipped", flush=True)
            continue
        if done:
            raise SystemExit(f"test refused: model '{m}' was already scored on the test rows")
        if m == "v2" and "shiu" not in models and not (OUT / "shiu_test.csv").exists():
            raise SystemExit("v2 may need the shiu run (collapse case): score shiu first")
        log = pd.read_csv(LOG) if LOG.exists() else pd.DataFrame(columns=["model", "status", "time", "git_head", "n_rows"])
        if not ((log.model == m) & (log.status == "started")).any():
            log = pd.concat([log, pd.DataFrame([{"model": m, "status": "started", "time": dt.datetime.now().isoformat(timespec="seconds"),
                                                 "git_head": head, "n_rows": len(rows)}])], ignore_index=True)
            log.to_csv(LOG, index=False)
        score_model(m, rows, a.workers)
        log = pd.read_csv(LOG)
        log = pd.concat([log, pd.DataFrame([{"model": m, "status": "scored", "time": dt.datetime.now().isoformat(timespec="seconds"),
                                             "git_head": head, "n_rows": len(rows)}])], ignore_index=True)
        log.to_csv(LOG, index=False)
        print(f"[final_test] {m} scored on {len(rows)} test rows (no score printed; use src/final_report.py after all five)", flush=True)


if __name__ == "__main__":
    main()
