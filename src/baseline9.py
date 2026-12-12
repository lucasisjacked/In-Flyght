"""Phase 9, v3 step 1: per-neuron responses of Shiu's raw weights on the training rows.

A measurement, not a fit: Shiu's weights, whole brain, the same drives as src/predict.py (stimulus at 150 Hz
per row, background drive on the readout neurons, control = same run without the stimulus), but the spike
counts of EVERY readout neuron are kept (src/predict.py averages them away). Train rows only
(src/data8.py refuses test rows). Uses the fit seeds (FIT_SEEDS), not the scoring seeds.

  python3 -I src/baseline9.py --smoke       # two rows, checks the run reproduces the saved mean delta
  python3 -I src/baseline9.py               # all 194 train rows, whole brain; resumes from the partial file
  python3 -I src/baseline9.py --circuit L2  # the same on the path circuit of at most 2 connections (L1, L2, L3)
  python3 -I src/baseline9.py --trials 30   # 30 scoring-seed trials (same seeds as the saved Shiu baseline); files get a _T30 tag

Output: results/phase9/v3/baseline_neuron_counts[_L<k>].pkl  {run key: (counts trials x readout neurons, n_active, aborted)}
and results/phase9/v3/baseline_pairs[_L<k>].pkl {exp_id: (stim key, control key)}.
"""
import argparse
import multiprocessing as mp
import pickle
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import predict as P  # noqa: E402
from data8 import load_rows8  # noqa: E402
from predict import _G, FIT_SEEDS, SCORE_SEEDS, runs_for  # noqa: E402
from sim_fast import Drive, run_counts  # noqa: E402

OUT = ROOT / "results" / "phase9" / "v3"
N_TRIALS = 5
SEEDS = FIT_SEEDS                # --trials 30 switches to SCORE_SEEDS (see the 2026-12-12 amendment in plan_v3.md)
CHUNK = 16


def _task9(key):
    specs, readout, circuit, unit = key
    rate, kick = _G["bg"]
    drives = [Drive.stimulus(ids, hz) for ids, hz in specs] + [Drive.background(readout, rate, kick)]
    t0 = time.time()
    net = P._network(None, circuit, unit)               # Shiu's weights; cut to the circuit unless "whole"
    counts, n_active, aborted = run_counts(net, drives, list(SEEDS[:N_TRIALS]), list(readout))
    return key, counts.astype(np.int32), n_active, aborted, time.time() - t0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--circuit", default="whole", help="whole, L1, L2 or L3")
    ap.add_argument("--trials", type=int, default=5, choices=(5, 30), help="5 = fit seeds (first run); 30 = scoring seeds, as in the saved Shiu baseline")
    a = ap.parse_args()
    global N_TRIALS, SEEDS
    if a.trials == 30:
        N_TRIALS, SEEDS = 30, SCORE_SEEDS
    rows = load_rows8("train", "all")
    if a.smoke:
        rows = rows.iloc[[0, 100]].reset_index(drop=True)
    pairs, keys = runs_for(rows, a.circuit)
    units = {}
    for k in keys:
        if k[3] is not None:
            units.setdefault(k[2], set()).add(k[3])
    P._init_state({c: sorted(u) for c, u in units.items()})     # network, circuits, background drive, before the fork
    tag = ("" if a.circuit == "whole" else "_" + a.circuit) + ("_T30" if a.trials == 30 else "")
    OUT.mkdir(parents=True, exist_ok=True)
    f = OUT / ("smoke_counts.pkl" if a.smoke else f"baseline_neuron_counts{tag}.pkl")
    done = pickle.load(open(f, "rb")) if f.exists() else {}
    todo = [k for k in keys if k not in done]
    print(f"[baseline9] {len(rows)} rows, {len(keys)} runs, {len(todo)} to do", flush=True)
    pickle.dump(pairs, open(OUT / ("smoke_pairs.pkl" if a.smoke else f"baseline_pairs{tag}.pkl"), "wb"))
    t0 = time.time()
    with mp.get_context("fork").Pool(4) as pool:
        for i in range(0, len(todo), CHUNK):
            for key, counts, nact, ab, sec in pool.imap_unordered(_task9, todo[i:i + CHUNK]):
                done[key] = (counts, nact, ab)
            pickle.dump(done, open(f, "wb"))
            print(f"[baseline9] {min(i + CHUNK, len(todo))}/{len(todo)} runs, {time.time() - t0:.0f} s", flush=True)
    if a.smoke:
        import pandas as pd
        ref = pd.concat([pd.read_csv(ROOT / "results/phase5/baseline_train.csv"), pd.read_csv(ROOT / "results/phase7/v2/baseline_round2_train.csv")])
        ref = ref.set_index("exp_id")
        for r in rows.itertuples():
            ks, kc = pairs[r.exp_id]
            d = done[ks][0].mean(axis=1) - done[kc][0].mean(axis=1)
            print(r.exp_id, "mine (5 fit trials) %.2f Hz" % (d.mean() / 1.0), "| saved (30 score trials) %.2f Hz" % ref.loc[r.exp_id, "mean_delta_hz"])


if __name__ == "__main__":
    main()
