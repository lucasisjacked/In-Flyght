"""Phase 3: which cell-type-to-cell-type connections do the predictions depend on most?

For each Phase 1 experiment, take its validated subcircuit (Phase 2 path limit),
group connections by (presynaptic cell type -> postsynaptic cell type) using the
FlyWire annotations (neurons without a cell type are grouped by their own root
ID), and remove one group at a time (weights set to 0). The influence of a
group is the change in the readout (MN9 or aBN1) relative to the intact
subcircuit, with the same random seeds in every run.

Groups are tested in order of total synapse count in the subcircuit, up to
--top per experiment. Groups that contain a stimulated neuron as the
presynaptic side are included (they carry the input).

Output: results/phase3/pair_influence.csv, results/phase3/top_influential_pairs.csv
Usage: python3 src/pair_influence.py [--top 80] [--trials 10]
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
from experiments import EXPERIMENTS, MN9, ABN1  # noqa: E402
from sim_fast import load_network, run_trials, rates_from_spikes, Network  # noqa: E402
from circuits import path_subcircuit, subnetwork  # noqa: E402

OUT = ROOT / "results" / "phase3"
HOPS = {"sugarR_v783": 3, "waterR_v783": 4, "sugarR_bitter_v783": 4, "sugarR_ir94e_v783": 4,
        "JON_CE_v783": 3, "JON_F_v783": 3}   # from results/phase2/subcircuits.csv
NAMES = {MN9: "MN9", ABN1: "aBN1"}


def hz_params(e):
    return {k: float(v[1]) for k, v in e.get("params", {}).items() if v[0] == "Hz"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--top", type=int, default=80)
    ap.add_argument("--trials", type=int, default=10)
    a = ap.parse_args()
    net = load_network("783")
    ann = pd.read_parquet(ROOT / "data" / "neurons.parquet", columns=["root_id", "cell_type", "top_nt"]).set_index("root_id")
    rows = []
    for name, L in HOPS.items():
        e = EXPERIMENTS[name]
        S = net.idx(e["exc"] + list(e.get("exc2", [])))
        O = net.idx(e["readout"])
        sub = subnetwork(net, path_subcircuit(net, S, O, L))
        ro = e["readout"][0]
        ctype = ann.cell_type.reindex(sub.root_ids)
        label = np.where(ctype.isna(), [f"id{str(r)[-6:]}" for r in sub.root_ids], ctype.astype(str))
        pre = np.repeat(np.arange(sub.n), np.diff(sub.indptr))
        pairs = pd.DataFrame({"pre": label[pre], "post": label[sub.indices], "w": sub.weight})
        g = pairs.groupby(["pre", "post"]).agg(n_conn=("w", "size"), total_weight_mv=("w", "sum"),
                                              total_abs_mv=("w", lambda x: np.abs(x).sum())).reset_index()
        g = g.sort_values("total_abs_mv", ascending=False).head(a.top)
        kw = dict(exc2_ids=e.get("exc2", []), params=hz_params(e))
        seed = e.get("base_seed", 1000) + 41
        base = rates_from_spikes(run_trials(sub, e["exc"], n_trials=a.trials, seed=seed, **kw), a.trials)
        b_ro, b_sd = base.rate_hz.get(ro, 0.0), base.sd_hz.get(ro, 0.0)
        t0 = time.time()
        key_pre, key_post = label[pre], label[sub.indices]
        for r in g.itertuples():
            mask = (key_pre == r.pre) & (key_post == r.post)
            w = sub.weight.copy()
            w[mask] = 0.0
            pnet = Network(sub.version, sub.n, sub.root_ids, sub.indptr, sub.indices, w, sub.index_of)
            pr = rates_from_spikes(run_trials(pnet, e["exc"], n_trials=a.trials, seed=seed, **kw), a.trials)
            p_ro = pr.rate_hz.get(ro, 0.0)
            rows.append({"experiment": name, "readout": NAMES[ro], "pre_type": r.pre, "post_type": r.post,
                         "n_connections": r.n_conn, "total_weight_mv": round(r.total_weight_mv, 2),
                         "sign": "excitatory" if r.total_weight_mv > 0 else "inhibitory",
                         "readout_intact_hz": round(b_ro, 2), "readout_removed_hz": round(p_ro, 2),
                         "change_hz": round(p_ro - b_ro, 2),
                         "change_pct": round(100 * (p_ro - b_ro) / b_ro, 1) if b_ro > 0 else np.nan})
        print(f"[pairs] {name}: {len(g)} pairs in {time.time() - t0:.0f} s (subcircuit {sub.n} neurons, "
              f"readout {b_ro:.1f} Hz)", flush=True)
    df = pd.DataFrame(rows)
    df["abs_change_hz"] = df.change_hz.abs()
    df.to_csv(OUT / "pair_influence.csv", index=False)
    top = df.sort_values("abs_change_hz", ascending=False).groupby("experiment").head(10)
    top.to_csv(OUT / "top_influential_pairs.csv", index=False)
    print(top[["experiment", "pre_type", "post_type", "sign", "readout_intact_hz", "readout_removed_hz", "change_pct"]].to_string())


if __name__ == "__main__":
    main()
