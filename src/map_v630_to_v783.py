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

Usage:
  python3 src/map_v630_to_v783.py SETS.json            -> results/phase1/id_map_v630_to_v783.csv (Phase 1)
  python3 src/map_v630_to_v783.py --sez --out FILE.csv  -> every set in Shiu's sez_neurons.pickle
                                                           (benchmark: benchmark/mappings/id_map_v630_to_v783_benchmark.csv)

Session 2 change: connection lookups use sorted arrays instead of filtering the
whole table for every neuron (same algorithm and output, much faster).
"""
import argparse
import json
import pickle
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SHIU = ROOT / "data" / "Drosophila_brain_model"
OUT = ROOT / "results" / "phase1"


class Conn:
    """Connection table indexed both ways with sorted arrays."""

    def __init__(self, con):
        pre = con.Presynaptic_ID.to_numpy(np.int64)
        post = con.Postsynaptic_ID.to_numpy(np.int64)
        cnt = con.Connectivity.to_numpy(np.int64)
        o = np.argsort(pre, kind="stable")
        self.pre_s, self.post_by_pre, self.cnt_by_pre = pre[o], post[o], cnt[o]
        o = np.argsort(post, kind="stable")
        self.post_s, self.pre_by_post, self.cnt_by_post = post[o], pre[o], cnt[o]

    def outputs(self, nid):
        a, b = np.searchsorted(self.pre_s, nid, "left"), np.searchsorted(self.pre_s, nid, "right")
        return self.post_by_pre[a:b], self.cnt_by_pre[a:b]

    def inputs(self, nid):
        a, b = np.searchsorted(self.post_s, nid, "left"), np.searchsorted(self.post_s, nid, "right")
        return self.pre_by_post[a:b], self.cnt_by_post[a:b]


def load(version):
    if version == "630":
        comp = pd.read_csv(SHIU / "2023_03_23_completeness_630_final.csv", index_col=0)
        con = pd.read_parquet(SHIU / "2023_03_23_connectivity_630_final.parquet",
                              columns=["Presynaptic_ID", "Postsynaptic_ID", "Connectivity"])
    else:
        comp = pd.read_csv(SHIU / "Completeness_783.csv", index_col=0)
        con = pd.read_parquet(SHIU / "Connectivity_783.parquet",
                              columns=["Presynaptic_ID", "Postsynaptic_ID", "Connectivity"])
    return set(comp.index), Conn(con)


def vector(conn, nid, keep):
    v = {}
    for direction, (ids, cnt) in (("out", conn.outputs(nid)), ("in", conn.inputs(nid))):
        for p, c in zip(ids.tolist(), cnt.tolist()):
            if p in keep:
                v[(direction, p)] = v.get((direction, p), 0) + c
    return v


def cosine(a, b):
    keys = set(a) | set(b)
    x = np.array([a.get(k, 0) for k in keys], float)
    y = np.array([b.get(k, 0) for k in keys], float)
    d = np.linalg.norm(x) * np.linalg.norm(y)
    return float(x @ y / d) if d else 0.0


def main(sets, out_path):
    ids630, con630 = load("630")
    ids783, con783 = load("783")
    shared = ids630 & ids783
    new783 = ids783 - ids630
    new783_arr = np.array(sorted(new783), dtype=np.int64)
    ann = pd.read_parquet(ROOT / "data" / "neurons.parquet").set_index("root_id")

    rows = []
    done = set()
    for set_name, members in sets.items():
        for nid in members:
            nid = int(nid)
            if nid in ids783 or nid in done:
                continue
            done.add(nid)
            v_old = vector(con630, nid, shared)
            partners = np.array(sorted({p for _, p in v_old}), dtype=np.int64)
            near = [con783.outputs(p)[0] for p in partners] + [con783.inputs(p)[0] for p in partners]
            near = np.unique(np.concatenate(near)) if near else np.empty(0, np.int64)
            cands = near[np.isin(near, new783_arr)]
            scored = sorted(((cosine(v_old, vector(con783, int(c), shared)), int(c)) for c in cands), reverse=True)
            best = scored[0] if scored else (np.nan, None)
            second = scored[1] if len(scored) > 1 else (np.nan, None)
            mates = [int(m) for m in members if int(m) in ids783 and int(m) in ann.index]
            mate_types = ann.loc[mates, "cell_type"].value_counts().to_dict() if mates else {}
            b = best[1]
            rows.append({
                "set": set_name, "v630_id": nid, "v630_n_partners_shared": len(partners),
                "v783_best": b, "cosine_best": round(best[0], 3),
                "v783_second": second[1], "cosine_second": round(second[0], 3) if second[1] else np.nan,
                "best_cell_type": ann.cell_type.get(b) if b in ann.index else None,
                "best_side": ann.side.get(b) if b in ann.index else None,
                "best_in_other_set_member": b in [int(m) for m in members],
                "setmate_cell_types": json.dumps(mate_types),
            })
            print(rows[-1], flush=True)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(out_path, index=False)
    print("wrote", out_path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("sets_json", nargs="?")
    ap.add_argument("--sez", action="store_true", help="map every set in Shiu's sez_neurons.pickle")
    ap.add_argument("--out", type=Path, default=OUT / "id_map_v630_to_v783.csv")
    a = ap.parse_args()
    if a.sez:
        sets = {k: [int(i) for i in v] for k, v in pickle.load(open(SHIU / "sez_neurons.pickle", "rb")).items()}
    else:
        sets = json.load(open(a.sets_json))
    main(sets, a.out)
