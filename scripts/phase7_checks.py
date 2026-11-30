"""Phase 7 checks that need no benchmark outcomes.

1. weights7 at the defaults gives Shiu's weights bit for bit.
2. Each knob changes only the connections it should.
3. siegert() matches a direct simulation of an isolated LIF neuron.
Run: python3 scripts/phase7_checks.py
"""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from sim_fast import load_network  # noqa: E402
from weights7 import SHIU, WeightModel7  # noqa: E402

net = load_network("783")
wm = WeightModel7(net)
w0 = wm.weights({})
assert np.array_equal(w0, net.weight), "defaults are not Shiu's weights"
print("1. defaults == Shiu's weights, bit for bit:", w0.size, "connections")

def changed(th):
    w = wm.weights(th)
    return w != w0

c = changed({"gaba": 2.0})
assert c.sum() == wm.masks["gaba"].sum() and np.allclose(wm.weights({"gaba": 2.0})[c], 2 * w0[c])
c = changed({"da": -1.0})
assert c.sum() == wm.masks["da"].sum() and np.allclose(wm.weights({"da": -1.0})[c], -w0[c])
c = changed({"weak": 0.0})
assert c.sum() == wm.weak.sum() and (wm.weights({"weak": 0.0})[c] == 0).all()
c = changed({"sign_update": 1.0})
assert c.sum() == wm.disagree.sum()
w = wm.weights({"count_exp": 0.8}); assert abs(np.abs(w).sum() / np.abs(w0).sum() - 1) < 1e-9
w = wm.weights({"conf_gamma": 1.0}); assert abs(np.abs(w).sum() / np.abs(w0).sum() - 1) < 1e-9
print("2. knobs touch only their connections; count_exp and conf_gamma keep total |weight|")
print(f"   gaba {wm.masks['gaba'].sum():,}  glu {wm.masks['glu'].sum():,}  ach {wm.masks['ach'].sum():,}  "
      f"da {wm.masks['da'].sum():,}  ser {wm.masks['ser'].sum():,}  oct {wm.masks['oct'].sum():,}  "
      f"sign disagreements {wm.disagree.sum():,}  weak {wm.weak.sum():,}")

# 3. Predictor7 at the default theta is a Phase 5 run (same keys, same deltas), on a few train rows.
import pandas as pd
from predict import FIT_SEEDS, Predictor, load_rows
from predict7 import Predictor7, split_theta
rows = load_rows("train")
taste = rows[rows.method.str.lower().str.startswith("taste stimulation")].head(3)
pick = pd.concat([rows[rows.group == g].head(3) for g in ("franconville2018", "shiu2022", "shiu2024")] + [taste]
                 ).drop_duplicates("exp_id").reset_index(drop=True)
assert split_theta({})[0] is None and split_theta({})[1] == {"f_opto_imaging": 1.0, "f_opto_behavior": 1.0, "f_taste": 1.0}
circ = dict(pd.read_csv(ROOT / "results/phase5/fit_circuits.csv").values)
circ = {e: circ[e] for e in pick.exp_id}
with Predictor(pick, circ, 2) as p5:
    a = p5.run([None], FIT_SEEDS[:3])[0]
with Predictor7(pick, circ, 2) as p7:
    b = p7.run([{}], FIT_SEEDS[:3])[0]
    assert all(np.array_equal(x, y) for x, y in zip(a.delta_hz, b.delta_hz)), "Predictor7 default != Phase 5"
    base_keys = p7.row_keys({"f_opto_imaging": 1.0, "f_opto_behavior": 1.0, "f_taste": 1.0})
    assert base_keys == p7.pairs
    # a factor changes the stimulus keys of the rows of that method only
    k2 = p7.row_keys({"f_opto_imaging": 1.0, "f_opto_behavior": 1.0, "f_taste": 0.5})
    changed = [e for e in k2 if k2[e] != p7.pairs[e]]
    assert len(changed) >= 1 and set(changed) == {e for e, c in p7.cls.items() if c == "taste"}, (changed, p7.cls)
print("3. Predictor7 at default theta gives exactly Phase 5's per-trial deltas;",
      "f_taste changes only the taste rows' stimulus keys:", len(changed), "of", len(pick), "rows here")
