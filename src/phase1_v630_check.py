"""Phase 1 step 1: compare our v630 sugar runs with Shiu et al.'s saved outputs.

Writes results/phase1/v630_check.csv and figures/phase1_v630_check.png.

"Within trial noise" is tested per neuron: z = (mean_ours - mean_ref) /
sqrt(sd_ours^2/n + sd_ref^2/n). With pure trial noise about 95% of neurons
should have |z| < 2.
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from experiments import SUGAR_V630, MN9  # noqa: E402
from sim_brian import rates  # noqa: E402

REF = ROOT / "data" / "Drosophila_brain_model" / "results" / "example"
OUT = ROOT / "results" / "phase1"
FIG = ROOT / "figures"


def ref_rates(path, n_trials=30):
    r = pd.read_parquet(path)
    c = r.groupby(["flywire_id", "trial"]).size().unstack(fill_value=0)
    c = c.reindex(columns=range(n_trials), fill_value=0)
    return pd.DataFrame({"rate_hz": c.mean(axis=1), "sd_hz": c.std(axis=1, ddof=1)})


def compare(ours, ref, n=30):
    j = ours[["rate_hz", "sd_hz"]].join(ref, lsuffix="_ours", rsuffix="_ref", how="outer").fillna(0)
    se = np.sqrt(j.sd_hz_ours ** 2 / n + j.sd_hz_ref ** 2 / n)
    diff = j.rate_hz_ours - j.rate_hz_ref
    z = np.where(se > 0, diff / se.replace(0, np.nan), np.where(diff == 0, 0, np.inf))
    j["z"] = z
    top_o = set(j.rate_hz_ours.nlargest(20).index)
    top_r = set(j.rate_hz_ref.nlargest(20).index)
    # the top 20 overall are mostly the 21 stimulated neurons with near-equal
    # rates, so also compare the top 20 among neurons that were not stimulated
    ns = j.drop(index=[i for i in SUGAR_V630 if i in j.index])
    top_o_ns = set(ns.rate_hz_ours.nlargest(20).index)
    top_r_ns = set(ns.rate_hz_ref.nlargest(20).index)
    # neurons with a real rate in either run (>= 1 Hz mean) for the noise test
    act = j[(j.rate_hz_ours >= 1) | (j.rate_hz_ref >= 1)]
    stats = {
        "active_ours": int((j.rate_hz_ours > 0).sum()),
        "active_ref": int((j.rate_hz_ref > 0).sum()),
        "spikes_per_trial_ours": round(j.rate_hz_ours.sum(), 0),
        "spikes_per_trial_ref": round(j.rate_hz_ref.sum(), 0),
        "pearson_r": round(np.corrcoef(j.rate_hz_ours, j.rate_hz_ref)[0, 1], 4),
        "spearman_rho": round(spearmanr(j.rate_hz_ours, j.rate_hz_ref)[0], 4),
        "top20_overlap": len(top_o & top_r),
        "top20_overlap_unstimulated": len(top_o_ns & top_r_ns),
        "n_neurons_ge1hz": len(act),
        "frac_within_2se": round(float((np.abs(act.z) < 2).mean()), 3),
        "sugar_mean_hz_ours": round(j.rate_hz_ours.reindex(SUGAR_V630).mean(), 1),
        "sugar_mean_hz_ref": round(j.rate_hz_ref.reindex(SUGAR_V630).mean(), 1),
        "mn9_hz_ours": round(j.rate_hz_ours.get(MN9, 0.0), 1),
        "mn9_hz_ref": round(j.rate_hz_ref.get(MN9, 0.0), 1),
    }
    return j, stats


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    FIG.mkdir(parents=True, exist_ok=True)
    pairs = [
        ("sugarR_v630_200Hz", REF / "sugarR.parquet", "200 Hz vs repo sugarR.parquet"),
        ("sugarR_v630_100Hz", REF / "sugarR_100Hz.parquet", "100 Hz vs repo sugarR_100Hz.parquet"),
        ("sugarR_v630", REF / "sugarR.parquet", "150 Hz (notebook's stated rate) vs repo sugarR.parquet"),
    ]
    rows, joined = [], {}
    for exp, ref_path, label in pairs:
        j, s = compare(rates(exp), ref_rates(ref_path))
        s = {"comparison": label, "our_run": exp, "reference_file": ref_path.name, **s}
        rows.append(s)
        joined[label] = j
    df = pd.DataFrame(rows)
    # Shiu's own printed output of the 150 Hz run (example.ipynb at commit 3fcc161, 2023-06-08):
    # 410,933 spikes over 30 trials, 433 neurons, top sugar neurons 148.9-152.7 Hz.
    ours150 = rates("sugarR_v630")
    df = pd.concat([df, pd.DataFrame([{
        "comparison": "150 Hz vs Shiu's printed notebook output (commit 3fcc161)",
        "our_run": "sugarR_v630", "reference_file": "example.ipynb@3fcc161 cell outputs",
        "active_ours": int((ours150.rate_hz > 0).sum()), "active_ref": 433,
        "spikes_per_trial_ours": round(ours150.rate_hz.sum(), 0), "spikes_per_trial_ref": round(410933 / 30, 0),
    }])], ignore_index=True)
    df.to_csv(OUT / "v630_check.csv", index=False)
    print(df.T.to_string())

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.4))
    for ax, (label, j) in zip(axes, joined.items()):
        s = df.set_index("comparison").loc[label]
        is_sugar = j.index.isin(SUGAR_V630)
        lim = max(j.rate_hz_ours.max(), j.rate_hz_ref.max()) * 1.05
        ax.plot([0, lim], [0, lim], color="0.75", lw=1, zorder=0)
        ax.scatter(j.rate_hz_ref[~is_sugar], j.rate_hz_ours[~is_sugar], s=9, color="#3b6ea8", alpha=0.7, label="other neurons")
        ax.scatter(j.rate_hz_ref[is_sugar], j.rate_hz_ours[is_sugar], s=12, color="#d08c2a", alpha=0.9, label="sugar neurons (stimulated)")
        if MN9 in j.index:
            ax.scatter([j.rate_hz_ref[MN9]], [j.rate_hz_ours[MN9]], s=50, facecolor="none", edgecolor="#b8312f", lw=1.5, label="MN9")
        ax.set_xlim(0, lim); ax.set_ylim(0, lim)
        ax.set_xlabel("Shiu et al. saved output (Hz)")
        ax.set_ylabel("this project (Hz)")
        ax.set_title(f"{label}\nr = {s.pearson_r:.4f}, top-20 unstimulated {int(s.top20_overlap_unstimulated)}/20, "
                     f"{100 * s.frac_within_2se:.0f}% within 2 SE", fontsize=9)
        ax.set_aspect("equal")
    axes[0].legend(fontsize=8, loc="upper left", frameon=False)
    fig.suptitle("Phase 1 check: v630 sugar activation, 30 trials each (Brian2 2.11.0)", fontsize=11)
    fig.tight_layout()
    fig.savefig(FIG / "phase1_v630_check.png", dpi=150)
    print("wrote", FIG / "phase1_v630_check.png")


if __name__ == "__main__":
    main()
