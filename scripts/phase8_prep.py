"""Version 2 prep, steps 2-4 (after scripts/phase8_baseline.py): train rows only.
 2. fitting circuit per round-2 train row: the smallest of L4, L5 whose class at Shiu's weights
    (30 scoring trials) equals the whole-brain class (baseline_round2_train.csv), else whole brain
    (same rule as src/fit.py check_circuits) -> results/phase7/v2/fit_circuits_round2.csv
 3. runaway limits per run on those circuits: max(5000, ceil(1.5 x active count at Shiu's weights,
    10 fit trials)) -> results/phase7/v2/fit_runaway_limits_round2.csv
 4. canary rows (whole-brain runaway check inside the fit): a seeded draw (seed 11) from the train
    rows: 4 Fig. 2 screen rows, 4 other Phase 4 rows, 8 round-2 rows, with Shiu's whole-brain active
    count (baseline files) -> results/phase7/v2/canaries.csv (a fold uses the first 8 that are not held out)
  python3 scripts/phase8_prep.py"""
import math, sys, time
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from data8 import load_rows8                       # noqa: E402
from predict import FIT_SEEDS, MAX_ACTIVE, Predictor, SCORE_SEEDS  # noqa: E402
from score import classify                         # noqa: E402

V2 = ROOT / "results" / "phase7" / "v2"
r2 = load_rows8("train", "round2")
base = pd.read_csv(V2 / "baseline_round2_train.csv")
whole = dict(zip(base.exp_id, base.pred_sign))
choice, detail, remaining = {}, [], r2
for L in ("L4", "L5"):
    if remaining.empty:
        break
    t0 = time.time()
    with Predictor(remaining, L, 4) as p:
        res = p.run([None], SCORE_SEEDS)[0]
    for r in res.itertuples():
        c, m, pv = classify(r.delta_hz)
        detail.append({"exp_id": r.exp_id, "circuit": L, "class": c, "mean_delta_hz": round(m, 3), "whole_class": whole[r.exp_id], "match": c == whole[r.exp_id]})
        if c == whole[r.exp_id]:
            choice[r.exp_id] = L
    remaining = remaining[~remaining.exp_id.isin(choice)]
    print(f"[prep8] circuit check {L}: {len(res)} rows in {time.time() - t0:.0f} s; {sum(v == L for v in choice.values())} match", flush=True)
for e in remaining.exp_id:
    choice[e] = "whole"
pd.DataFrame({"exp_id": list(choice), "circuit": list(choice.values())}).sort_values("exp_id").to_csv(V2 / "fit_circuits_round2.csv", index=False)
pd.DataFrame(detail).to_csv(V2 / "fit_circuits_round2_check.csv", index=False)
print("[prep8] fit circuits:", pd.Series(choice).value_counts().to_dict(), flush=True)

t0 = time.time()
with Predictor(r2, choice, 4) as p:
    p.run([None], FIT_SEEDS)
    recs = []
    for k in p.keys:
        shiu = p.last_active[(k, None)]
        recs.append({"run": repr(k), "circuit": k[2], "shiu_active": shiu, "limit": max(MAX_ACTIVE, int(math.ceil(1.5 * shiu)))})
pd.DataFrame(recs).to_csv(V2 / "fit_runaway_limits_round2.csv", index=False)
print(f"[prep8] runaway limits: {sum(x['limit'] > MAX_ACTIVE for x in recs)} of {len(recs)} runs above {MAX_ACTIVE} ({time.time() - t0:.0f} s)", flush=True)

p4 = pd.read_csv(ROOT / "results" / "phase5" / "baseline_train.csv")
rng = np.random.default_rng(11)
screen = p4[p4.group == "shiu2024"].exp_id.to_numpy(); other4 = p4[p4.group != "shiu2024"].exp_id.to_numpy()
act = {**dict(zip(p4.exp_id, p4.n_active_max)), **dict(zip(base.exp_id, base.n_active_max))}
pick = list(rng.choice(screen, 4, replace=False)) + list(rng.choice(other4, 4, replace=False)) + list(rng.choice(base.exp_id.to_numpy(), 8, replace=False))
# order: alternate screen / other Phase 4 / round 2 so any fold keeps a mix
order = [pick[i] for i in (0, 4, 8, 1, 5, 9, 2, 6, 10, 3, 7, 11, 12, 13, 14, 15)]
pd.DataFrame({"exp_id": order, "shiu_active": [int(act[e]) for e in order]}).to_csv(V2 / "canaries.csv", index=False)
print("[prep8] canaries:", order, flush=True)
