"""Phase 3 figures: one per sweep, from results/phase3/sweep_summary.csv.

Each figure has three panels with one line per experiment:
  readout rate (MN9 or aBN1) vs the sweep value,
  similarity of the whole response to Shiu's baseline (Pearson r over non-stimulated neurons active in either run),
  number of active neurons (log scale; runaway activity shows up here).
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from sensitivity import summarize, BASELINE_VALUE  # noqa: E402

LABEL = {"w_syn": "global weight scale (× Shiu's w_syn)", "inhibitory": "inhibitory weight scale",
         "gaba": "GABA weight scale", "glutamate": "glutamate weight scale",
         "count_power": "exponent a in w ∝ n^a", "count_sat": "K in w ∝ n(1+K)/(n+K)",
         "drop_weak": "remove connections with fewer than T synapses (T)", "r_poi": "input rate (Hz)"}
EXP_LABEL = {"sugarR_v783": "sugar → MN9", "waterR_v783": "water → MN9", "sugarR_bitter_v783": "sugar+bitter → MN9",
             "sugarR_ir94e_v783": "sugar+Ir94e → MN9", "JON_CE_v783": "JO-CE → aBN1", "JON_F_v783": "JO-F → aBN1"}
COLORS = dict(zip(EXP_LABEL, ["#2a6f97", "#61a5c2", "#c0504d", "#e3964a", "#4c9a5f", "#9bc49f"]))
LOGX = {"w_syn", "inhibitory", "gaba", "glutamate", "count_sat"}


def main():
    df = summarize()
    base = df[(df.sweep == "w_syn") & (df.value == 1.0)].set_index("experiment")
    for sweep, d in df.groupby("sweep"):
        bv = BASELINE_VALUE[sweep]
        # add the shared baseline point where the sweep includes Shiu's setting
        if bv is not None and not (d.value == bv).any():
            b = base.reset_index().assign(sweep=sweep, value=bv)
            d = pd.concat([d, b], ignore_index=True)
        d = d.sort_values("value")
        fig, axes = plt.subplots(1, 3, figsize=(14, 4.2))
        for exp, g in d.groupby("experiment"):
            kw = dict(marker="o", ms=4, color=COLORS[exp], label=EXP_LABEL[exp])
            axes[0].plot(g.value, g.readout_hz, **kw)
            axes[1].plot(g.value, g.r_vs_baseline, **kw)
            axes[2].plot(g.value, g.n_active, **kw)
        for ax in axes:
            if sweep in LOGX:
                ax.set_xscale("log", base=2)
                ax.set_xticks(sorted(d.value.unique()), [f"{v:g}" for v in sorted(d.value.unique())])
            if bv is not None:
                ax.axvline(bv, color="0.7", lw=1, ls="--", zorder=0)
            ax.set_xlabel(LABEL[sweep], fontsize=9)
        axes[0].set_ylabel("readout rate (Hz)")
        axes[1].set_ylabel("r with Shiu's baseline response")
        axes[1].set_ylim(-0.05, 1.02)
        axes[2].set_ylabel("active neurons"); axes[2].set_yscale("log")
        axes[0].legend(fontsize=7.5, frameon=False)
        fig.suptitle(f"Phase 3 sweep: {LABEL[sweep]}  (fast simulator, whole v783 brain, 10 trials per point; dashed = Shiu's setting)", fontsize=10)
        fig.tight_layout()
        fig.savefig(ROOT / "figures" / f"phase3_{sweep}.png", dpi=130)
        plt.close(fig)
        print("wrote", f"figures/phase3_{sweep}.png")


if __name__ == "__main__":
    main()
