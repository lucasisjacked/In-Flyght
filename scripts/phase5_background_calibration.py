"""Phase 5, step 2: background drive for readout neurons.

Readout neurons in Shiu's model sit at rest unless driven, so a stimulus can
raise their rate but never lower it, and no -1 outcome can be predicted. Every
neuron of a row's readout type gets a background Poisson drive of kicks of
w_bg = 2 mV on v, with the normal refractory period (src/sim_fast.py, Drive).

1. Calibration: find the input rate that makes an isolated model neuron (Shiu's
   parameters, no connections) fire at 10 Hz. Bisection on the input rate,
   200 one-second trials per point, the same trial seeds at every point.
2. Toy check: neuron A (stimulated like Shiu's input, 150 Hz) connects to B
   (background drive at the calibrated rate) with k synapses. B's rate must fall
   when A is inhibitory and rise when A is excitatory, against the control run
   without A's stimulus (identical background trains).

Writes results/phase5/background_calibration.json.
Usage: python3 scripts/phase5_background_calibration.py
"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from sim_fast import PARAMS, Drive, Network, run_counts  # noqa: E402

OUT = ROOT / "results" / "phase5"
W_BG = 2.0          # mV per background event (fixed by the plan)
TARGET_HZ = 10.0
N_CAL = 200
SEEDS = [700_000 + t for t in range(N_CAL)]


def tiny_net(edges):
    """edges: list of (pre, post, signed synapse count); neurons 0..n-1 get fake root IDs 1..n."""
    n = 1 + max([max(a, b) for a, b, _ in edges], default=0)
    pre = np.array([a for a, _, _ in edges], dtype=np.int64)
    order = np.argsort(pre, kind="stable")
    indptr = np.zeros(n + 1, dtype=np.int64)
    np.add.at(indptr, pre[order] + 1, 1)
    indptr = np.cumsum(indptr)
    post = np.array([b for _, b, _ in edges], dtype=np.int64)[order] if edges else np.empty(0, np.int64)
    w = np.array([c for _, _, c in edges], dtype=float)[order] * PARAMS["w_syn"] if edges else np.empty(0)
    root = np.arange(1, n + 1, dtype=np.int64)
    return Network("toy", n, root, indptr, post, w, {int(r): i for i, r in enumerate(root)})


def isolated_rate(rate_hz, seeds=SEEDS):
    net = tiny_net([])
    counts, _, _ = run_counts(net, [Drive.background([1], rate_hz, W_BG)], seeds, [1])
    return counts[:, 0].mean(), counts[:, 0].std(ddof=1) / np.sqrt(len(seeds))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    lo, hi = 20.0, 1000.0
    trace = []
    for _ in range(30):
        mid = 0.5 * (lo + hi)
        r, se = isolated_rate(mid)
        trace.append((round(mid, 3), round(float(r), 3)))
        if r < TARGET_HZ:
            lo = mid
        else:
            hi = mid
        if hi - lo < 0.05:
            break
    rate = round(0.5 * (lo + hi), 1)
    out_hz, out_se = isolated_rate(rate)
    check = [700_000 + 10_000 + t for t in range(N_CAL)]       # fresh seeds, not used in the bisection
    out_hz2, out_se2 = isolated_rate(rate, check)
    print(f"[calibration] background rate {rate} Hz x {W_BG} mV -> isolated neuron {out_hz:.2f} +/- {out_se:.2f} Hz "
          f"(fresh seeds: {out_hz2:.2f} +/- {out_se2:.2f} Hz)")
    curve = {r: round(float(isolated_rate(r)[0]), 2) for r in (0, 50, 100, rate * 0.75, rate, rate * 1.25, 400)}
    print(f"[calibration] input rate (Hz) -> output rate (Hz): {curve}")

    # toy two-neuron checks: A -> B with k synapses
    toy = []
    seeds = [710_000 + t for t in range(30)]
    for k in (-20, -5, -1, 1, 5, 20):
        net = tiny_net([(0, 1, k)])
        bg = Drive.background([2], rate, W_BG)
        stim = Drive.stimulus([1], 150.0)
        c_stim, _, _ = run_counts(net, [stim, bg], seeds, [2])
        c_ctrl, _, _ = run_counts(net, [bg], seeds, [2])
        d = c_stim[:, 0] - c_ctrl[:, 0]
        toy.append({"synapses_A_to_B": k, "B_rate_control_hz": round(float(c_ctrl[:, 0].mean()), 2),
                    "B_rate_stim_hz": round(float(c_stim[:, 0].mean()), 2), "delta_hz": round(float(d.mean()), 2)})
        print(f"[toy] A -> B with {k:+d} synapses: B {c_ctrl[:, 0].mean():.2f} Hz (control) -> "
              f"{c_stim[:, 0].mean():.2f} Hz (A stimulated), delta {d.mean():+.2f} Hz")
    inh_ok = all(t["delta_hz"] < 0 for t in toy if t["synapses_A_to_B"] <= -5)
    exc_ok = all(t["delta_hz"] > 0 for t in toy if t["synapses_A_to_B"] >= 5)
    print(f"[toy] inhibition lowers B: {inh_ok}; excitation raises B: {exc_ok}")
    assert inh_ok and exc_ok
    json.dump({"w_bg_mv": W_BG, "target_hz": TARGET_HZ, "background_rate_hz": rate,
               "isolated_rate_hz": round(float(out_hz), 3), "isolated_rate_se_hz": round(float(out_se), 3),
               "isolated_rate_fresh_seeds_hz": round(float(out_hz2), 3), "n_trials": N_CAL,
               "bisection": trace, "input_output_curve": {str(k): v for k, v in curve.items()}, "toy": toy},
              open(OUT / "background_calibration.json", "w"), indent=1)
    print(f"wrote {(OUT / 'background_calibration.json').relative_to(ROOT)}")


if __name__ == "__main__":
    main()
