"""Phase 7 gate for the rate-model surrogate (plan section 5).

At Shiu's weights, on the 133 train rows (their fitting circuits, which match the
whole brain at Shiu's weights), the rate model's class for each row is compared
with the spiking model's class from results/phase5/baseline_train.csv. Outcomes
are never used. Rate-model rule: delta = stimulus rate - control rate of the
readout neurons' mean; +1 if delta >= 2 Hz, -1 if <= -2 Hz, else 0 (no trial
noise, so no p-value). Gate: agreement on at least 90% of rows.
Writes results/phase7/surrogate_gate.csv and .json.
"""
import json, sys, time
from pathlib import Path
import numpy as np, pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import predict as P                                   # noqa: E402
from surrogate import RateNetwork, calibrate_bg_var_factor  # noqa: E402

rows = P.load_rows("train")
circ = dict(pd.read_csv(ROOT / "results/phase5/fit_circuits.csv").values)
base = pd.read_csv(ROOT / "results/phase5/baseline_train.csv").set_index("exp_id")
pairs, keys = P.runs_for(rows, circ)
units = {}
for k in keys:
    if k[3] is not None:
        units.setdefault(k[2], set()).add(k[3])
P._init_state({c: sorted(u) for c, u in units.items()})
rate, kick = P._G["bg"]
fac = calibrate_bg_var_factor(rate, kick)
print(f"background variance factor {fac:.3f}", flush=True)

cache, out = {}, []
t0 = time.time()
for r in rows.itertuples():
    ks, kc = pairs[r.exp_id]
    res = []
    for key in (ks, kc):
        specs, readout, circuit, unit = key
        if key not in cache:
            net = P._network(None, circuit, unit)
            rn = RateNetwork(net)
            stim = {int(net.index_of[i]): hz for ids, hz in specs for i in ids if i in net.index_of}
            bg = [net.index_of[i] for i in readout if i in net.index_of]
            rr = rn.solve(stim, bg, rate, kick, bg_var_factor=fac)
            cache[key] = float(np.mean([rr[i] for i in bg])) if bg else 0.0
        res.append(cache[key])
    d = res[0] - res[1]
    c = 1 if d >= 2 else -1 if d <= -2 else 0
    out.append({"exp_id": r.exp_id, "rate_stim_hz": res[0], "rate_ctrl_hz": res[1], "delta_hz": d,
                "surrogate_class": c, "spiking_class": int(base.loc[r.exp_id, "pred_sign"]),
                "spiking_delta_hz": float(base.loc[r.exp_id, "mean_delta_hz"])})
df = pd.DataFrame(out)
df["agree"] = df.surrogate_class == df.spiking_class
df.to_csv(ROOT / "results/phase7/surrogate_gate.csv", index=False)
summ = {"rows": int(len(df)), "agree": int(df.agree.sum()), "agreement": round(float(df.agree.mean()), 4),
        "gate": 0.90, "passed": bool(df.agree.mean() >= 0.90), "bg_var_factor": fac,
        "corr_delta": round(float(np.corrcoef(df.delta_hz, df.spiking_delta_hz)[0, 1]), 4),
        "confusion": pd.crosstab(df.spiking_class, df.surrogate_class).to_dict(), "seconds": round(time.time() - t0)}
json.dump(summ, open(ROOT / "results/phase7/surrogate_gate.json", "w"), indent=1)
print(json.dumps(summ, indent=1))
