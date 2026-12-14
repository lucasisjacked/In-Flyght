"""Phase 9, idea 3: add wiring features to the second-stage classifier (train rows only).

Uses the 133 Phase 4 TRAIN rows (side == 'train' in results/phase7/reach.csv, which is computed from the
wiring alone) and the saved Shiu predictions on them. No test row, no simulation. Same grouped 3-fold
cross-validation as scripts/phase9_train_only_checks.py, 60 random fold draws.

  python3 -I scripts/phase9_structural_check.py     # writes results/phase9/structural_check.json
"""
import importlib.util
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("p9", ROOT / "scripts" / "phase9_train_only_checks.py")
p9 = importlib.util.module_from_spec(spec); spec.loader.exec_module(p9)

r = pd.read_csv(ROOT / "results/phase7/reach.csv")
r = r[r.side == "train"].drop(columns=["side", "outcome_sign", "group", "stim_cell_type", "readout_cell_type"])
a = pd.read_csv(ROOT / "results/phase5/baseline_train.csv")[["exp_id", "group", "split_group", "outcome_sign", "pred_sign", "mean_delta_hz"]]
d = a.merge(r, on="exp_id").reset_index(drop=True)
y, dl = d.outcome_sign.values, d.mean_delta_hz.values
s, la = np.sign(dl), np.log1p(np.abs(dl))
hop1 = (d.hops == 1).astype(float).values
dirp = np.log1p(d.syn_direct.values)
inh = (d.syn_direct_inh / np.maximum(d.syn_direct, 1)).values
flags = np.c_[d.explant.astype(float), d.behavior_only.astype(float), d.natural_stim.astype(float)]
sizes = np.c_[np.log1p(d.n_stim.values), np.log1p(d.n_readout.values), np.log1p(d.paths_1.values)]
sets = {"size only": np.c_[s * la, la], "plus direct-connection features": np.c_[s * la, la, hop1, dirp, inh],
        "plus method flags": np.c_[s * la, la, hop1, dirp, inh, flags],
        "plus set sizes and path counts": np.c_[s * la, la, hop1, dirp, inh, flags, sizes]}
base = p9.ba(y, d.pred_sign.values)
out = {"rows": int(len(d)), "default_ba": round(base, 4)}
for nm, X in sets.items():
    for lam in (0.01, 0.1):
        rng = np.random.default_rng(2)
        res = []
        for _ in range(60):
            f = p9.folds(d.split_group.values, rng)
            p = np.zeros(len(y), int)
            for k in range(3):
                p[f == k] = p9.predict(p9.fit(X[f != k], y[f != k], lam), X[f == k])
            res.append(p9.ba(y, p))
        out[f"{nm}, lambda={lam}"] = dict(cv_ba_mean=round(float(np.mean(res)), 4), share_of_draws_above_default=float(np.mean(np.array(res) > base)))
(ROOT / "results/phase9/structural_check.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
