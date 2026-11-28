"""Synthetic checks for src/loss7.py (no benchmark rows, no model output).

1. As the temperatures go to 0, class_probs gives the scoring rule's class
   (src/score.py classify) for clear cases and the loss gives 1 - balanced accuracy.
2. A row can't cost more than 1.
3. The paper cap holds and class totals are 1.
Run: python3 scripts/phase7_loss_test.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from loss7 import class_probs, row_costs, row_weights, smooth_loss  # noqa: E402
from score import balanced_accuracy, classify  # noqa: E402

rng = np.random.default_rng(0)
cases = {
    "+2.5 Hz, small noise": 2.5 + rng.normal(0, 0.3, 30),
    "+1.1 Hz": 1.1 + rng.normal(0, 0.2, 30),
    "-3 Hz": -3 + rng.normal(0, 0.4, 30),
    "all zero": np.zeros(30),
    "+9 Hz": 9 + rng.normal(0, 1.0, 30),
    "+2.5 Hz, big noise": 2.5 + rng.normal(0, 8.0, 30),
    "-12 Hz": -12 + rng.normal(0, 2.0, 30),
}
for name, d in cases.items():
    hard = classify(d)[0]
    pos, zero, neg = class_probs(d, 1e-4, 1e-4)
    soft = (1, 0, -1)[int(np.argmax([pos, zero, neg]))]
    assert hard == soft, (name, hard, soft, pos, zero, neg)
    assert abs(pos + zero + neg - 1) < 1e-9
    assert max(pos, zero, neg) > 0.999, (name, pos, zero, neg)
print("1a. sharp limit reproduces classify on", len(cases), "synthetic rows")

# loss -> 1 - balanced accuracy
outs = pd.Series({f"r{i}": y for i, y in enumerate([1, 1, 1, 0, 0, 0, 0, -1, -1])})
deltas = [3 + rng.normal(0, .3, 10), -3 + rng.normal(0, .3, 10), 3 + rng.normal(0, .3, 10),
          np.zeros(10), 0.2 + rng.normal(0, .2, 10), 3 + rng.normal(0, .3, 10), np.zeros(10),
          -3 + rng.normal(0, .3, 10), 0.1 + rng.normal(0, .2, 10)]
res = pd.DataFrame({"exp_id": list(outs.index), "delta_hz": deltas})
pred = np.array([classify(d)[0] for d in deltas])
ba = balanced_accuracy(outs.to_numpy(), pred)
w = row_weights(outs.to_numpy(), ["a"] * 9, None)
loss, _ = smooth_loss(res, outs, w, 1e-4, 1e-4)
assert abs(loss - (1 - ba)) < 1e-6, (loss, 1 - ba)
print(f"1b. sharp loss {loss:.4f} == 1 - balanced accuracy {1 - ba:.4f}")

# 2. cost bounded
for T in (2.0, 0.5, 0.05):
    c = row_costs(res, outs, T, T)
    assert (c >= 0).all() and (c <= 1 + 1e-12).all()
print("2.  row costs stay in [0, 1] at T = 2, 0.5, 0.05")

# smoothness: loss moves continuously with a shift of the deltas
shifts = np.linspace(-1, 1, 21)
vals = []
for s in shifts:
    r2 = res.copy(); r2["delta_hz"] = [d + s for d in deltas]
    vals.append(smooth_loss(r2, outs, w, 0.5, 0.5)[0])
assert np.max(np.abs(np.diff(vals))) < 0.1
print(f"    loss changes by at most {np.max(np.abs(np.diff(vals))):.3f} per 0.1 Hz shift at T = 0.5")

# 3. paper cap
cls = np.array([0] * 100 + [0] * 10 + [0] * 10 + [1] * 5 + [1] * 5)
pap = np.array(["big"] * 100 + ["b"] * 10 + ["c"] * 10 + ["a"] * 5 + ["b"] * 5)
w = row_weights(cls, pap, 0.5)
for c in (0, 1):
    assert abs(w[cls == c].sum() - 1) < 1e-9
for c in (0, 1):
    for p in np.unique(pap[cls == c]):
        share = w[(cls == c) & (pap == p)].sum()
        assert share <= 0.5 + 1e-9 or len(np.unique(pap[cls == c])) < 2, (c, p, share)
print("3.  class weights sum to 1; no paper above the 0.5 cap (class 0: big", round(w[(cls == 0) & (pap == 'big')].sum(), 3), ")")
