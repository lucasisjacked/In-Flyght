"""Phase 5, step 1 check: the background-input change to src/sim_fast.py.

1. Default path unchanged: rerun sugarR_v783 exactly as src/phase2_check.py did
   (30 trials, seed base_seed + 7) and require the rates to equal
   results/phase2/rates_fast_sugarR_v783.parquet exactly.
2. Pre-generated stimulus (Drive.stimulus, used for every Phase 5 run) gives the
   same rates as Shiu's input path up to trial noise: same experiment, 30
   trials, Pearson r over active neurons and MN9's rate.
3. Background trains are identical between a stimulus run and its control run
   with the same trial seed, and differ between trial seeds.

Usage: python3 scripts/phase5_sim_check.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from experiments import EXPERIMENTS, MN9  # noqa: E402
from sim_fast import Drive, drive_trains, load_network, rates_from_spikes, run_trials  # noqa: E402

N = 30


def main():
    net = load_network("783")
    e = EXPERIMENTS["sugarR_v783"]

    # 1. default path, bit for bit
    sp = run_trials(net, e["exc"], n_trials=N, seed=e.get("base_seed", 1000) + 7)
    new = rates_from_spikes(sp, N)
    old = pd.read_parquet(ROOT / "results" / "phase2" / "rates_fast_sugarR_v783.parquet")
    same_index = new.index.equals(old.index)
    exact = same_index and np.array_equal(new.rate_hz.to_numpy(), old.rate_hz.to_numpy()) \
        and np.array_equal(new.sd_hz.to_numpy(), old.sd_hz.to_numpy(), equal_nan=True)
    print(f"[check 1] default path: {len(new)} active neurons (saved: {len(old)}); identical rates: {exact}")
    assert exact, "default code path changed"

    # 2. pre-generated stimulus vs Shiu's input path
    seeds = [900_000 + t for t in range(N)]
    sp2 = run_trials(net, [], drives=[Drive.stimulus(e["exc"], 150.0)], trial_seeds=seeds)
    pre = rates_from_spikes(sp2, N)
    j = old.join(pre, lsuffix="_shiu", rsuffix="_pregen", how="outer").fillna(0)
    r = np.corrcoef(j.rate_hz_shiu, j.rate_hz_pregen)[0, 1]
    m_old, m_new = j.rate_hz_shiu.get(MN9, 0.0), j.rate_hz_pregen.get(MN9, 0.0)
    se = np.sqrt(j.sd_hz_shiu.get(MN9, 0.0) ** 2 / N + j.sd_hz_pregen.get(MN9, 0.0) ** 2 / N)
    print(f"[check 2] pre-generated stimulus: Pearson r = {r:.4f} over {len(j)} neurons; "
          f"MN9 {m_old:.1f} Hz (Shiu input) vs {m_new:.1f} Hz (pre-generated), difference {m_new - m_old:+.1f} Hz, "
          f"SE {se:.1f} Hz")
    assert r >= 0.99 and abs(m_new - m_old) <= 3 * se + 1e-9

    # 3. background trains depend only on (trial seed, neuron)
    bg = Drive.background([MN9, int(e["exc"][0])], 150.0, 2.0)
    a = drive_trains(bg, 123, 10_000)
    b = drive_trains(Drive.background([MN9], 150.0, 2.0), 123, 10_000)
    c = drive_trains(bg, 124, 10_000)
    same = np.array_equal(a[MN9], b[MN9])
    differ = not np.array_equal(a[MN9], c[MN9])
    print(f"[check 3] background train of MN9 is the same with or without other neurons: {same}; "
          f"differs across trial seeds: {differ}; events in 1 s at 150 Hz: {a[MN9].size}")
    assert same and differ
    print("all checks passed")


if __name__ == "__main__":
    main()
