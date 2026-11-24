"""Map v630 FlyWire root IDs that no longer exist in v783 to their most likely v783 successor.

When a neuron is proofread, it gets a new root ID. The cloud machine can't reach
FlyWire's CAVE service (which tracks ID lineage), so this script matches by
wiring instead:

1. Take the missing neuron's v630 connections (inputs and outputs, with
   synapse counts) to partners whose root ID is unchanged in v783.
2. Candidates are v783 neurons whose root ID did not exist in v630 (a new ID)
   and that connect to at least one of those partners.
3. Score each candidate by cosine similarity between its v783 connection
   vector and the missing neuron's v630 vector, over the shared partners.
4. Report the best and second-best candidates and their annotated cell
   types, so the match can be checked against the rest of the set.

Output: results/phase1/id_map_v630_to_v783.csv
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SHIU = ROOT / "data" / "Drosophila_brain_model"
OUT = ROOT / "results" / "phase1"


def load(version):
    if version == "630":
        comp = pd.read_csv(SHIU / "2023_03_23_completeness_630_final.csv", index_col=0)
        con = pd.read_parquet(SHIU / "2023_03_23_connectivity_630_final.parquet",
                              columns=["Presynaptic_ID", "Postsynaptic_ID", "Connectivity"])
    else:
        comp = pd.read_csv(SHIU / "Completeness_783.csv", index_col=0)
        con = pd.read_parquet(SHIU / "Connectivity_783.parquet",
                              columns=["Presynaptic_ID", "Postsynaptic_ID", "Connectivity"])
    return set(comp.index), con


def vector(con, nid, keep):
    out = con[con.Presynaptic_ID == nid].groupby("Postsynaptic_ID").Connectivity.sum()
    inp = con[con.Postsynaptic_ID == nid].groupby("Presynaptic_ID").Connectivity.sum()
    v = {("out", p): c for p, c in out.items() if p in keep}
    v.update({("in", p): c for p, c in inp.items() if p in keep})
    return v


def cosine(a, b):
    keys = set(a) | set(b)
    x = np.array([a.get(k, 0) for k in keys], float)
    y = np.array([b.get(k, 0) for k in keys], float)
    d = np.linalg.norm(x) * np.linalg.norm(y)
    return float(x @ y / d) if d else 0.0


def main(sets_json):
    sets = json.load(open(sets_json))
    ids630, con630 = load("630")
    ids783, con783 = load("783")
    shared = ids630 & ids783
    new783 = ids783 - ids630
    ann = pd.read_parquet(ROOT / "data" / "neurons.parquet").set_index("root_id")

    rows = []
    for set_name, members in sets.items():
        for nid in members:
            if nid in ids783:
                continue
            v_old = vector(con630, nid, shared)
            partners = {p for _, p in v_old}
            near = con783[(con783.Presynaptic_ID.isin(partners) & con783.Postsynaptic_ID.isin(new783)) |
                          (con783.Postsynaptic_ID.isin(partners) & con783.Presynaptic_ID.isin(new783))]
            cands = (set(near.Presynaptic_ID) | set(near.Postsynaptic_ID)) & new783
            scored = sorted(((cosine(v_old, vector(con783, c, shared)), c) for c in cands), reverse=True)
            best = scored[0] if scored else (np.nan, None)
            second = scored[1] if len(scored) > 1 else (np.nan, None)
            mates = [m for m in members if m in ids783 and m in ann.index]
            mate_types = ann.loc[mates, "cell_type"].value_counts().to_dict() if mates else {}
            b = best[1]
            rows.append({
                "set": set_name, "v630_id": nid, "v630_n_partners_shared": len(partners),
                "v783_best": b, "cosine_best": round(best[0], 3),
                "v783_second": second[1], "cosine_second": round(second[0], 3) if second[1] else np.nan,
                "best_cell_type": ann.cell_type.get(b) if b in ann.index else None,
                "best_side": ann.side.get(b) if b in ann.index else None,
                "best_in_other_set_member": b in members,
                "setmate_cell_types": json.dumps(mate_types),
            })
            print(rows[-1], flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(OUT / "id_map_v630_to_v783.csv", index=False)
    print("wrote", OUT / "id_map_v630_to_v783.csv")


if __name__ == "__main__":
    main(sys.argv[1])
