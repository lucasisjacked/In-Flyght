"""Version 2 prep step 1: Shiu's raw weights on the 61 round-2 TRAIN rows (whole brain, 30 scoring
trials, the real readout rule). Train rows only (src/data8.py refuses test rows).
Resumable: every chunk of 6 rows is saved in results/phase7/v2/score_partial/.
  python3 scripts/phase8_baseline.py"""
import sys, time
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from data8 import load_rows8          # noqa: E402
from predict import Predictor, SCORE_SEEDS  # noqa: E402
from score import classify            # noqa: E402

OUT = ROOT / "results" / "phase7" / "v2"
PART = OUT / "score_partial"
PART.mkdir(parents=True, exist_ok=True)
rows = load_rows8("train", "round2")
CH, t0, pieces = 6, time.time(), []
for k, i in enumerate(range(0, len(rows), CH)):
    f = PART / f"baseline_round2_{k:03d}.pkl"
    if f.exists():
        pieces.append(pd.read_pickle(f)); continue
    with Predictor(rows.iloc[i:i + CH].reset_index(drop=True), "whole", 4) as p:
        piece = p.run([None], SCORE_SEEDS)[0]
    piece.to_pickle(f); pieces.append(piece)
    print(f"[baseline8] chunk {k}: {len(piece)} rows, {time.time() - t0:.0f} s", flush=True)
res = pd.concat(pieces, ignore_index=True)
out = rows[["exp_id", "group", "split_group", "outcome_sign", "calibration", "stim_cell_type", "readout_cell_type"]].merge(res, on="exp_id")
cls = [classify(x) for x in out.delta_hz]
out["pred_sign"] = [c[0] for c in cls]; out["mean_delta_hz"] = [round(c[1], 4) for c in cls]; out["p"] = [c[2] for c in cls]
for c in ("stim_hz", "ctrl_hz", "delta_hz"):
    out[c] = [";".join(f"{v:g}" for v in x) for x in out[c]]
out.to_csv(OUT / "baseline_round2_train.csv", index=False)
y, yp = out.outcome_sign.to_numpy(), out.pred_sign.to_numpy()
rec = {c: float((yp[y == c] == c).mean()) for c in (1, 0, -1) if (y == c).any()}
print(f"[baseline8] Shiu on round-2 train: balanced accuracy {np.mean(list(rec.values())):.3f}; recalls {rec}; {time.time() - t0:.0f} s", flush=True)
