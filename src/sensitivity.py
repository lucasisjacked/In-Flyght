"""Phase 3: how much do the model's predictions depend on the weight assumptions?

Each sweep changes one assumption, runs the Phase 1 experiments on the whole
v783 brain with the fast simulator, and records the readout (MN9 or aBN1), the
number of active neurons, and how similar the whole response is to Shiu's
baseline (Pearson r of firing rates over neurons active in either run).

Sweeps (plan, Phase 3 table):
  w_syn        all weights x {0.5, 0.75, 1, 1.25, 1.5, 2}
  inhibitory   inhibitory weights x {0.25, 0.5, 1, 2, 4}
  gaba         inhibitory weights from GABA neurons x {0.25 ... 4}
  glutamate    inhibitory weights from glutamate neurons x {0.25 ... 4}
  count_power  w = sign * n^a * w_syn, a in {0.5, 0.75, 1, 1.25, 1.5}
  count_sat    w = sign * n (1+K)/(n+K) * w_syn, K in {2, 5, 10, 20, 50}
               (normalized so a 1-synapse connection keeps Shiu's weight)
  drop_weak    remove connections with fewer than T synapses, T in {2, 3, 5, 10}
               (the plan's "under 1" removes nothing; T = 1 is the baseline)
  r_poi        input rate {50, 100, 150, 200} Hz (both inputs in two-input experiments)

GABA vs glutamate: Shiu's model only stores a sign. For inhibitory presynaptic
neurons, the transmitter class comes from the current FlyWire annotations'
top_nt (data/neurons.parquet). Inhibitory neurons whose top_nt is neither GABA
nor glutamate (about 5% disagreement, see STATUS.md) are left unscaled by
those two sweeps.

Same random seeds at every sweep point (common random numbers), so differences
between points aren't swamped by trial noise. 10 trials per point.

Output: results/phase3/sweeps/<sweep>__<value>__<exp>.parquet (rates of
active neurons) and results/phase3/sweep_summary.csv.
Usage: python3 src/sensitivity.py [--sweeps w_syn,inhibitory,...] [--max-minutes 9]
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from experiments import EXPERIMENTS  # noqa: E402
from sim_fast import load_network, run_trials, rates_from_spikes, Network, PARAMS  # noqa: E402

OUT = ROOT / "results" / "phase3"
SWEEP_DIR = OUT / "sweeps"
EXPS = ["sugarR_v783", "waterR_v783", "sugarR_bitter_v783", "sugarR_ir94e_v783", "JON_CE_v783", "JON_F_v783"]
N_TRIALS = 10
SWEEPS = {
    "w_syn": [0.5, 0.75, 1.0, 1.25, 1.5, 2.0],
    "inhibitory": [0.25, 0.5, 1.0, 2.0, 4.0],
    "gaba": [0.25, 0.5, 1.0, 2.0, 4.0],
    "glutamate": [0.25, 0.5, 1.0, 2.0, 4.0],
    "count_power": [0.5, 0.75, 1.0, 1.25, 1.5],
    "count_sat": [2, 5, 10, 20, 50],
    "drop_weak": [1, 2, 3, 5, 10],
    "r_poi": [50, 100, 150, 200],
}
BASELINE_VALUE = {"w_syn": 1.0, "inhibitory": 1.0, "gaba": 1.0, "glutamate": 1.0, "count_power": 1.0,
                  "count_sat": None, "drop_weak": 1, "r_poi": 150}


class EdgeTable:
    def __init__(self, net: Network):
        self.net = net
        self.signed = np.rint(net.weight / PARAMS["w_syn"]).astype(np.int64)   # signed synapse count
        self.count = np.abs(self.signed)
        self.sign = np.sign(self.signed)
        pre = np.repeat(np.arange(net.n), np.diff(net.indptr))
        nt = pd.read_parquet(ROOT / "data" / "neurons.parquet", columns=["model_index", "top_nt"]).set_index("model_index").top_nt
        nt = nt.reindex(range(net.n)).fillna("").to_numpy()
        self.pre_nt = nt[pre]
        inh = self.sign < 0
        self.is_gaba = inh & (self.pre_nt == "gaba")
        self.is_glu = inh & (self.pre_nt == "glutamate")

    def weights(self, sweep: str, value) -> np.ndarray:
        w_syn = PARAMS["w_syn"]
        s, n = self.sign.astype(float), self.count.astype(float)
        if sweep == "w_syn":
            return s * n * w_syn * value
        if sweep == "inhibitory":
            return s * n * w_syn * np.where(s < 0, value, 1.0)
        if sweep == "gaba":
            return s * n * w_syn * np.where(self.is_gaba, value, 1.0)
        if sweep == "glutamate":
            return s * n * w_syn * np.where(self.is_glu, value, 1.0)
        if sweep == "count_power":
            return s * n ** value * w_syn
        if sweep == "count_sat":
            return s * n * (1 + value) / (n + value) * w_syn
        if sweep == "drop_weak":
            return s * n * w_syn * (n >= value)
        if sweep == "r_poi":
            return s * n * w_syn
        raise KeyError(sweep)


def hz_params(e):
    return {k: float(v[1]) for k, v in e.get("params", {}).items() if v[0] == "Hz"}


def point_path(sweep, value, exp):
    return SWEEP_DIR / f"{sweep}__{value}__{exp}.parquet"


def run_point(et: EdgeTable, sweep, value, exp_name):
    out = point_path(sweep, value, exp_name)
    if out.exists():
        return
    e = EXPERIMENTS[exp_name]
    base = et.net
    w = et.weights(sweep, value)
    net = Network(base.version, base.n, base.root_ids, base.indptr, base.indices, w, base.index_of)
    params = hz_params(e)
    if sweep == "r_poi":
        params["r_poi"] = float(value)
        if e.get("exc2"):
            params["r_poi2"] = float(value)
    t0 = time.time()
    sp = run_trials(net, e["exc"], n_trials=N_TRIALS, seed=e.get("base_seed", 1000) + 31,
                    exc2_ids=e.get("exc2", []), params=params)
    r = rates_from_spikes(sp, N_TRIALS)
    r = r[r.rate_hz > 0]
    r.attrs = {}
    r.assign(seconds=time.time() - t0).to_parquet(out)


def summarize():
    rows = []
    base_rates = {}
    for exp in EXPS:
        p = point_path("w_syn", 1.0, exp)
        if p.exists():
            base_rates[exp] = pd.read_parquet(p).rate_hz
    for p in sorted(SWEEP_DIR.glob("*.parquet")):
        sweep, value, exp = p.stem.split("__")
        r = pd.read_parquet(p)
        e = EXPERIMENTS[exp]
        ro = e["readout"][0]
        stim = set(e["exc"]) | set(e.get("exc2", []))
        row = {"sweep": sweep, "value": float(value), "experiment": exp, "readout_id": ro,
               "readout_hz": round(float(r.rate_hz.get(ro, 0.0)), 2),
               "readout_sd_hz": round(float(r.sd_hz.get(ro, 0.0)), 2),
               "n_active": int(len(r)), "seconds": round(float(r.seconds.iloc[0]), 1) if len(r) else np.nan}
        if exp in base_rates:
            b = base_rates[exp]
            j = pd.concat([b.rename("b"), r.rate_hz.rename("x")], axis=1).fillna(0)
            j = j.drop(index=[i for i in stim if i in j.index])
            row["r_vs_baseline"] = round(float(np.corrcoef(j.b, j.x)[0, 1]), 4) if j.x.std() > 0 and j.b.std() > 0 else np.nan
            row["readout_baseline_hz"] = round(float(b.get(ro, 0.0)), 2)
        rows.append(row)
    df = pd.DataFrame(rows).sort_values(["sweep", "experiment", "value"])
    df.to_csv(OUT / "sweep_summary.csv", index=False)
    return df


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sweeps", default=",".join(SWEEPS))
    ap.add_argument("--max-minutes", type=float, default=9.0)
    a = ap.parse_args()
    SWEEP_DIR.mkdir(parents=True, exist_ok=True)
    t_start = time.time()
    et = EdgeTable(load_network("783"))
    print(f"[sensitivity] inhibitory edges: {(et.sign < 0).sum():,}; GABA {et.is_gaba.sum():,}; "
          f"glutamate {et.is_glu.sum():,}; other {((et.sign < 0) & ~et.is_gaba & ~et.is_glu).sum():,}", flush=True)
    todo = [(s, v, x) for s in a.sweeps.split(",") for v in SWEEPS[s] for x in EXPS]
    # baseline first, shared by all sweeps
    todo = [("w_syn", 1.0, x) for x in EXPS] + [t for t in todo if not (t[0] == "w_syn" and t[1] == 1.0)]
    done = 0
    for sweep, value, exp in todo:
        if (time.time() - t_start) / 60 > a.max_minutes:
            print(f"[sensitivity] time budget reached; {done} points run this call", flush=True)
            break
        if point_path(sweep, value, exp).exists():
            continue
        run_point(et, sweep, value, exp)
        done += 1
    remaining = sum(not point_path(s, v, x).exists() for s, v, x in todo)
    print(f"[sensitivity] remaining points: {remaining}", flush=True)
    summarize()


if __name__ == "__main__":
    main()
