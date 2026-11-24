"""Phase 1 steps 2-5: summarize each paper experiment on v630 (the connectome the
paper's figures used) and v783 (this project's connectome).

For each experiment writes
  results/phase1/top_neurons_<name>.csv   top 30 responding, non-stimulated neurons
and overall
  results/phase1/summary.csv              readout rates and v630-vs-v783 agreement
  figures/phase1_<name>.png               one figure per experiment

Readouts and expected outcomes come from the plan's Phase 1 list and Shiu et
al. 2024 (figure numbers in src/experiments.py):
  sugarR        MN9 fires
  waterR        MN9 fires
  sugarR_bitter MN9 lower than with sugar alone
  sugarR_ir94e  MN9 lower than with sugar alone
  JON_*         aBN1 (antennal grooming circuit) fires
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
from experiments import EXPERIMENTS, MN9, ABN1  # noqa: E402
from sim_brian import rates, done_trials  # noqa: E402

OUT = ROOT / "results" / "phase1"
FIG = ROOT / "figures"
NAMES = ["sugarR", "waterR", "sugarR_bitter", "sugarR_ir94e", "JON_all", "JON_CE", "JON_F"]
READOUT_NAME = {MN9: "MN9", ABN1: "aBN1"}
FIRES_HZ = 1.0  # "fires" = mean rate of at least 1 Hz over 30 one-second trials

ann = pd.read_parquet(ROOT / "data" / "neurons.parquet").set_index("root_id")
_shiu = ROOT / "data" / "Drosophila_brain_model"
IDS630 = set(pd.read_csv(_shiu / "2023_03_23_completeness_630_final.csv", index_col=0).index)
IDS783 = set(pd.read_csv(_shiu / "Completeness_783.csv", index_col=0).index)


def label(fid):
    if fid in READOUT_NAME:
        return READOUT_NAME[fid]
    if fid not in IDS783:
        return "v630-only ID"
    if fid in ann.index:
        ct = ann.at[fid, "cell_type"]
        return ct if isinstance(ct, str) else str(ann.at[fid, "super_class"])
    return "no annotation"


def complete(exp):
    return len(done_trials(exp)) >= 30


def stim_ids(exp):
    e = EXPERIMENTS[exp]
    return set(e["exc"]) | set(e.get("exc2", []))


def readout_row(name, exp, base_exp=None):
    e = EXPERIMENTS[exp]
    r = rates(exp, n_trials=30)
    rows = []
    for ro in e["readout"]:
        rate = r.rate_hz.get(ro, 0.0)
        sd = r.sd_hz.get(ro, 0.0) if ro in r.index else 0.0
        row = {"experiment": name, "connectome": f"v{e['connectome']}", "readout": READOUT_NAME[ro],
               "readout_rate_hz": round(rate, 1), "readout_sd_hz": round(sd, 1),
               "fires": bool(rate >= FIRES_HZ), "source": e["source"]}
        if base_exp:
            b = rates(base_exp, n_trials=30)
            row["sugar_alone_rate_hz"] = round(b.rate_hz.get(ro, 0.0), 1)
            row["change_vs_sugar_alone_hz"] = round(rate - b.rate_hz.get(ro, 0.0), 1)
        rows.append(row)
    return rows


def compare_versions(name):
    a, b = f"{name}_v630", f"{name}_v783"
    ra, rb = rates(a, n_trials=30), rates(b, n_trials=30)
    j = ra.join(rb, lsuffix="_v630", rsuffix="_v783", how="outer").fillna(0)
    stim = stim_ids(a) | stim_ids(b)
    ns = j.drop(index=[i for i in stim if i in j.index])
    # Root IDs change when a neuron is re-proofread, so the same cell can appear
    # as a v630-only ID and a v783-only ID. Correlations use IDs present in both
    # versions; neurons with version-specific IDs are counted separately.
    shared = ns[ns.index.isin(IDS630) & ns.index.isin(IDS783)]
    only630 = ns[~ns.index.isin(IDS783) & (ns.rate_hz_v630 > 0)]
    only783 = ns[~ns.index.isin(IDS630) & (ns.rate_hz_v783 > 0)]
    top_a = set(ns.rate_hz_v630.nlargest(20).index)
    top_b = set(ns.rate_hz_v783.nlargest(20).index)
    stats = {
        "experiment": name,
        "active_v630": int((ra.rate_hz > 0).sum()), "active_v783": int((rb.rate_hz > 0).sum()),
        "pearson_r_shared_ids": round(np.corrcoef(shared.rate_hz_v630, shared.rate_hz_v783)[0, 1], 4),
        "spearman_shared_ids": round(spearmanr(shared.rate_hz_v630, shared.rate_hz_v783)[0], 4),
        "n_shared_ids_active": int(((shared.rate_hz_v630 > 0) | (shared.rate_hz_v783 > 0)).sum()),
        "n_active_v630_only_ids": len(only630), "n_active_v783_only_ids": len(only783),
        "max_rate_v630_only_ids": round(only630.rate_hz_v630.max(), 1) if len(only630) else 0.0,
        "max_rate_v783_only_ids": round(only783.rate_hz_v783.max(), 1) if len(only783) else 0.0,
        "top20_unstimulated_overlap": len(top_a & top_b),
    }
    top = ns.assign(max_rate=ns[["rate_hz_v630", "rate_hz_v783"]].max(axis=1)).nlargest(30, "max_rate")
    top = top.drop(columns=["max_rate", "n_trials_v630", "n_trials_v783"], errors="ignore")
    top.insert(0, "label", [label(i) for i in top.index])
    top.insert(1, "super_class", [ann.super_class.get(i) for i in top.index])
    top.round(2).to_csv(OUT / f"top_neurons_{name}.csv")
    return j, shared, stats, top


def figure(name, ns, stats, readouts, top):
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.8), gridspec_kw={"width_ratios": [1, 1.5, 0.8]})
    ax = axes[0]
    lim = max(ns.rate_hz_v630.max(), ns.rate_hz_v783.max(), 1) * 1.05
    ax.plot([0, lim], [0, lim], color="0.75", lw=1, zorder=0)
    ax.scatter(ns.rate_hz_v630, ns.rate_hz_v783, s=9, color="#3b6ea8", alpha=0.7)
    for ro, nm in READOUT_NAME.items():
        if ro in ns.index:
            ax.scatter([ns.rate_hz_v630[ro]], [ns.rate_hz_v783[ro]], s=60, facecolor="none",
                       edgecolor="#b8312f", lw=1.6)
            ax.annotate(nm, (ns.rate_hz_v630[ro], ns.rate_hz_v783[ro]), xytext=(6, -10),
                        textcoords="offset points", color="#b8312f", fontsize=9)
    ax.set_xlim(0, lim); ax.set_ylim(0, lim); ax.set_aspect("equal")
    ax.set_xlabel("v630, the paper's connectome (Hz)"); ax.set_ylabel("v783 (Hz)")
    ax.set_title(f"Non-stimulated neurons with the same ID in both versions\nr = {stats['pearson_r_shared_ids']:.3f}; "
                 f"IDs that changed: {stats['n_active_v630_only_ids']} active (v630), "
                 f"{stats['n_active_v783_only_ids']} (v783)", fontsize=8.5)

    ax = axes[1]
    t = top.head(15).iloc[::-1]
    y = np.arange(len(t))
    ax.barh(y + 0.2, t.rate_hz_v630, height=0.4, xerr=t.sd_hz_v630, color="#9bb4d3", label="v630", error_kw={"lw": 0.8})
    ax.barh(y - 0.2, t.rate_hz_v783, height=0.4, xerr=t.sd_hz_v783, color="#3b6ea8", label="v783", error_kw={"lw": 0.8})
    ax.set_yticks(y, [f"{lab} ({str(i)[-6:]})" for lab, i in zip(t.label, t.index)], fontsize=7.5)
    ax.set_xlabel("firing rate, mean ± SD over 30 trials (Hz)")
    ax.set_title("Top 15 responding neurons (not stimulated)", fontsize=9)
    ax.legend(fontsize=8, frameon=False, loc="lower right")

    ax = axes[2]
    rd = pd.DataFrame(readouts)
    xs, hs, es, cs, labs = [], [], [], [], []
    for k, (_, r) in enumerate(rd.iterrows()):
        xs.append(k); hs.append(r.readout_rate_hz); es.append(r.readout_sd_hz)
        cs.append("#9bb4d3" if r.connectome == "v630" else "#3b6ea8"); labs.append(r.connectome)
    ax.bar(xs, hs, yerr=es, color=cs, width=0.6, error_kw={"lw": 0.8})
    if "sugar_alone_rate_hz" in rd:
        for k, (_, r) in enumerate(rd.iterrows()):
            ax.plot([k - 0.35, k + 0.35], [r.sugar_alone_rate_hz] * 2, color="#d08c2a", lw=2)
        ax.plot([], [], color="#d08c2a", lw=2, label="sugar alone")
        ax.legend(fontsize=8, frameon=False, loc="upper right")
    ax.set_xticks(xs, labs)
    ax.set_ylabel(f"{rd.readout.iloc[0]} rate (Hz)")
    ax.set_title(f"Paper's readout: {rd.readout.iloc[0]}", fontsize=9)
    e = EXPERIMENTS[f"{name}_v783"]
    fig.suptitle(f"Phase 1: {name}  ({e['source']})", fontsize=10.5)
    fig.tight_layout()
    fig.savefig(FIG / f"phase1_{name}.png", dpi=140)
    plt.close(fig)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    FIG.mkdir(parents=True, exist_ok=True)
    summary, readout_rows = [], []
    for name in NAMES:
        if not (complete(f"{name}_v630") and complete(f"{name}_v783")):
            print(f"[phase1_summary] {name}: not all 30 trials on both connectomes yet, skipping")
            continue
        base = "sugarR" if name in ("sugarR_bitter", "sugarR_ir94e") else None
        rd = []
        for ver in ("630", "783"):
            rd += readout_row(name, f"{name}_v{ver}", f"{base}_v{ver}" if base else None)
        j, ns, stats, top = compare_versions(name)
        figure(name, ns, stats, rd, top)
        summary.append(stats)
        readout_rows += rd
        print(f"[phase1_summary] {name}: {stats} | " +
              "; ".join(f"{r['connectome']} {r['readout']} {r['readout_rate_hz']} Hz" for r in rd))
    pd.DataFrame(summary).to_csv(OUT / "v630_vs_v783.csv", index=False)
    pd.DataFrame(readout_rows).to_csv(OUT / "readouts.csv", index=False)


if __name__ == "__main__":
    main()
