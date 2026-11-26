"""Phase 5 figures (only from files already saved; runs no simulation).

  figures/phase5_fit.png       loss per evaluation and best so far; parameter values of the best point
  figures/phase5_deltas.png    mean delta per row, Shiu vs fit5, train (and test once scored), colored by outcome

Usage: python3 src/phase5_figures.py
"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from weights import BOUNDS, NAMES  # noqa: E402

P5 = ROOT / "results" / "phase5"
FIG = ROOT / "figures"
COL = {1: "#c0392b", 0: "#7f8c8d", -1: "#2471a3"}
LABEL = {1: "outcome +1", 0: "outcome 0", -1: "outcome −1"}


def fit_figure():
    log = pd.read_csv(P5 / "fit_log.csv")
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2), gridspec_kw={"width_ratios": [1.4, 1]})
    ax = axes[0]
    ok = log[~log.runaway.astype(bool)]
    ax.scatter(ok.index, ok.loss, s=10, color="#7f8c8d", label="evaluation")
    bad = log[log.runaway.astype(bool)]
    if len(bad):
        ax.scatter(bad.index, np.full(len(bad), ok.loss.max() * 1.05), s=12, marker="x", color="#c0392b",
                   label="over 5,000 active neurons (penalized, drawn at top)")
    ax.plot(log.index, log.loss.cummin(), color="#2c3e50", lw=1.5, label="best so far")
    shiu = log.loss.iloc[0]
    ax.axhline(shiu, color="#c0392b", lw=1, ls="--", label=f"Shiu's weights ({shiu:.2f})")
    ax.set_xlabel("evaluation (8 per generation)")
    ax.set_ylabel("train loss (class-balanced hinge + prior)")
    ax.set_ylim(min(ok.loss.min(), shiu) * 0.95, max(ok.loss.quantile(0.98), shiu) * 1.1)
    ax.legend(fontsize=7.5, frameon=False)
    ax.set_title("CMA-ES on train rows (10 fit trials per run)", fontsize=10)
    ax = axes[1]
    best = json.load(open(P5 / "fit_result.json"))["theta"]
    for k, n in enumerate(NAMES):
        lo, hi = BOUNDS[n]
        ax.plot([lo, hi], [k, k], color="0.8", lw=6, solid_capstyle="butt")
        ax.plot([1.0], [k], marker="|", ms=14, color="#c0392b")
        ax.plot([best[n]], [k], "o", color="#2c3e50")
        ax.text(hi, k + 0.25, f"{best[n]:.3g}", fontsize=8, ha="right")
    ax.set_yticks(range(len(NAMES)))
    ax.set_yticklabels(["global scale", "GABA scale", "glutamate scale", "count exponent a", "weak (≤2 syn.) scale"])
    ax.invert_yaxis()
    ax.set_xscale("symlog", linthresh=0.25)
    ax.set_title("fitted values (dot) within bounds (bar); Shiu = 1 (red tick)", fontsize=9)
    fig.tight_layout()
    fig.savefig(FIG / "phase5_fit.png", dpi=150)


def deltas_figure():
    pairs = [("train", P5 / "baseline_train.csv", P5 / "fit5_train.csv"),
             ("test", P5 / "shiu_test.csv", P5 / "fit5_test.csv")]
    pairs = [p for p in pairs if p[1].exists() and p[2].exists()]
    if not pairs:
        return
    fig, axes = plt.subplots(1, len(pairs), figsize=(5.2 * len(pairs), 5), squeeze=False)
    for ax, (side, a, b) in zip(axes[0], pairs):
        A, B = pd.read_csv(a), pd.read_csv(b)
        m = A[["exp_id", "outcome_sign", "mean_delta_hz"]].merge(B[["exp_id", "mean_delta_hz"]], on="exp_id",
                                                                 suffixes=("_shiu", "_fit"))
        f = lambda x: np.sign(x) * np.log1p(np.abs(x))
        for c in (0, 1, -1):
            s = m[m.outcome_sign == c]
            ax.scatter(f(s.mean_delta_hz_shiu), f(s.mean_delta_hz_fit), s=16, color=COL[c], label=LABEL[c], alpha=0.8)
        lim = max(np.abs(f(m.mean_delta_hz_shiu)).max(), np.abs(f(m.mean_delta_hz_fit)).max()) * 1.05
        ax.plot([-lim, lim], [-lim, lim], color="0.8", lw=1, zorder=0)
        for v in (f(2.0), f(-2.0)):
            ax.axvline(v, color="0.85", lw=0.8, ls=":"); ax.axhline(v, color="0.85", lw=0.8, ls=":")
        ticks = [-100, -10, -2, 0, 2, 10, 100]
        ax.set_xticks([f(t) for t in ticks]); ax.set_xticklabels(ticks)
        ax.set_yticks([f(t) for t in ticks]); ax.set_yticklabels(ticks)
        ax.set_xlim(-lim, lim); ax.set_ylim(-lim, lim)
        ax.set_xlabel("mean Δ, Shiu's weights (Hz, log scale)")
        ax.set_ylabel("mean Δ, fitted weights (Hz, log scale)")
        ax.set_title(f"{side}: {len(m)} rows (dotted lines: ±2 Hz)", fontsize=10)
        ax.legend(fontsize=8, frameon=False)
    fig.tight_layout()
    fig.savefig(FIG / "phase5_deltas.png", dpi=150)


if __name__ == "__main__":
    if (P5 / "fit_log.csv").exists() and (P5 / "fit_result.json").exists():
        fit_figure()
    deltas_figure()
    print("figures written")
