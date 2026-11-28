"""Phase 7, step 2: what's out of reach for a weight model (plan section 0).

For every usable benchmark row (train and test), from the wiring alone, with no
simulation and no model prediction:

  hops            shortest path, in connections, from any stimulated neuron to
                  any readout neuron (any sign, any synapse count); 0 if the
                  sets overlap; -1 if no path of <= MAX_HOPS
  paths_1..3      number of distinct paths of exactly 1, 2 and 3 connections
                  from the stimulated set to the readout set
  syn_direct      synapses on direct stimulated -> readout connections
  syn_direct_inh  of those, synapses from inhibitory neurons (Shiu's sign)
  n_stim, n_readout

Flags from the row's own method and notes (nothing read from memory):
  behavior_only   readout is a behavior (rostrum or proboscis extension), so
                  inhibition below baseline can't be observed
  natural_stim    taste on the proboscis, modeled as all GRNs of a modality
  state           food-deprived flies (internal state the model lacks)
  interaction     two inputs, compared with one of them alone
  explant         explant brain or isolated CNS
  long_path       hops >= 3 (only reached through chains of 3 or more connections)

Agreement check: rows from different papers or figures that test the same
stimulated and readout cell types, and whether their signs agree.

Writes results/phase7/reach.csv and results/phase7/reach_summary.json.
    python3 src/reach.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import scipy.sparse as sp

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from predict import load_rows  # noqa: E402
from sim_fast import load_network  # noqa: E402

OUT = ROOT / "results" / "phase7"
MAX_HOPS = 6


def flags(r) -> dict:
    m = str(r.method).lower()
    notes = str(r.notes).lower() if isinstance(r.notes, str) else ""
    return {
        "behavior_only": ("behavior" in m) and ("imaging" not in m),
        "natural_stim": m.startswith("taste stimulation") or "natural tastant" in notes,
        "state": "food-deprived" in m,
        "interaction": bool(r.interaction),
        "explant": ("explant" in m) or ("isolated cns" in m),
    }


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    net = load_network("783")
    n = net.n
    pre = np.repeat(np.arange(n), np.diff(net.indptr))
    count = np.abs(np.rint(net.weight / 0.275)).astype(np.int64)
    A = sp.csr_matrix((np.ones(pre.size, dtype=np.float64), (pre, net.indices)), shape=(n, n))
    A.sum_duplicates()
    A.data[:] = 1.0          # one entry per connected pair
    AT = A.T.tocsr()
    rows = load_rows(None)
    recs = []
    for r in rows.itertuples():
        stim_ids = sorted({i for ids, _ in r.stim for i in ids})
        if r.interaction:   # the effect being tested comes from the second input
            stim_ids = sorted({i for ids, _ in r.stim[1:] for i in ids})
        S = net.idx(stim_ids)
        R = net.idx(r.readout)
        s = np.zeros(n); s[S] = 1.0
        rmask = np.zeros(n, dtype=bool); rmask[R] = True
        hops = 0 if rmask[S].any() else -1
        x = s.copy()
        seen = s > 0
        paths = {}
        frontier = s > 0
        for k in range(1, MAX_HOPS + 1):
            if k <= 3:
                x = AT @ x                 # x[j] = number of k-connection paths from S ending at j
                paths[k] = float(x[rmask].sum())
            # shortest path by BFS on the reachable set
            if hops == -1:
                nxt = (AT @ frontier.astype(np.float64)) > 0
                nxt &= ~seen
                if nxt[rmask].any():
                    hops = k
                seen |= nxt
                frontier = nxt
        # direct connections
        d_syn = d_inh = 0
        for i in S:
            a, b = net.indptr[i], net.indptr[i + 1]
            post = net.indices[a:b]
            hit = rmask[post]
            d_syn += int(count[a:b][hit].sum())
            d_inh += int(count[a:b][hit & (net.weight[a:b] < 0)].sum())
        recs.append({"exp_id": r.exp_id, "group": r.group, "side": r.side, "outcome_sign": int(r.outcome_sign),
                     "stim_cell_type": r.stim_cell_type, "readout_cell_type": r.readout_cell_type,
                     "n_stim": len(S), "n_readout": len(R), "hops": hops,
                     "paths_1": paths[1], "paths_2": paths[2], "paths_3": paths[3],
                     "syn_direct": d_syn, "syn_direct_inh": d_inh, **flags(r),
                     "mapping_confidence": r.mapping_confidence})
    df = pd.DataFrame(recs)
    df["long_path"] = df.hops >= 3
    df["flagged"] = df[["behavior_only", "state", "long_path"]].any(axis=1) | (df.hops == -1)

    # agreement between rows that test the same pair of cell types
    def norm(t):
        return str(t).split(" (")[0].strip().lower()
    df["pair"] = [f"{norm(a)} -> {norm(b)}" for a, b in zip(df.stim_cell_type, df.readout_cell_type)]
    dup = df.groupby("pair").filter(lambda g: len(g) > 1)
    agree = []
    for pair, g in dup.groupby("pair"):
        agree.append({"pair": pair, "rows": ";".join(g.exp_id), "signs": ";".join(map(str, g.outcome_sign)),
                      "agree": bool(g.outcome_sign.nunique() == 1)})
    agree = pd.DataFrame(agree)
    df.drop(columns=["pair"]).to_csv(OUT / "reach.csv", index=False)
    if len(agree):
        agree.to_csv(OUT / "reach_duplicate_pairs.csv", index=False)

    summ = {"rows": int(len(df)),
            "hops_counts": {str(k): int(v) for k, v in df.hops.value_counts().sort_index().items()},
            "by_side": {}}
    for side, g in df.groupby("side"):
        summ["by_side"][side] = {
            "rows": int(len(g)),
            "hops_counts": {str(k): int(v) for k, v in g.hops.value_counts().sort_index().items()},
            "behavior_only": int(g.behavior_only.sum()), "state": int(g.state.sum()),
            "natural_stim": int(g.natural_stim.sum()), "interaction": int(g.interaction.sum()),
            "long_path": int(g.long_path.sum()), "flagged_any": int(g.flagged.sum()),
            "no_direct_connection": int((g.paths_1 == 0).sum()),
        }
    summ["duplicate_pairs"] = int(len(agree))
    summ["duplicate_pairs_disagreeing"] = int((~agree.agree).sum()) if len(agree) else 0
    json.dump(summ, open(OUT / "reach_summary.json", "w"), indent=1)
    print(json.dumps(summ, indent=1))


if __name__ == "__main__":
    main()
