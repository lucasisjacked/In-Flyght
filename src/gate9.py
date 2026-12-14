"""Phase 9, v3: the adoption gates of results/phase9/plan_v3.md section 5. Train rows only, no simulation.

Reads the per-neuron measurements of src/baseline9.py (whole brain and circuits L1, L2, L3, Shiu's weights,
5 fit trials) and the training labels. Refuses to run unless the plan and permission record are committed and
all four measurement files exist (no look at a partial grid).

  python3 -I src/gate9.py --trials 30   # the run that counts (amendment of 2026-12-12): default = Shiu's rule on its own 30 trials
                                        # writes results/phase9/v3/gate_results.json, gate_table.csv and v3_spec.json
  python3 -I src/gate9.py --trials 5    # the first run (5 fit trials); writes only *_5trial files, never v3_spec.json
"""
import argparse
import itertools
import json
import pickle
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from data8 import load_rows8  # noqa: E402

V3 = ROOT / "results" / "phase9" / "v3"
GUARD = ["results/phase9/plan_v3.md", "results/phase9/v3_permission.json"]
EXCLUDE = "Root_2008_Neuron_005"
BIG_SOURCES = ("franconville2018", "shiu2024", "shiu2022")
STATS = ("mean", "trim10", "trim25", "median")
CUTOFFS = (2.0, 3.0, 5.0)
RHOS = (0.0, 0.25, 0.5, 0.75, 1.0, 1.25)
TAUS, PHIS = (1.0, 2.0, 5.0), (0.1, 0.25, 0.5, 0.75)
N_DRAWS = 200
CLASSES = (1, 0, -1)


TRIALS = 30          # set from --trials in main(); 5 reproduces the first run
SUF = "_T30"


def guard():
    st = subprocess.run(["git", "status", "--porcelain", "--"] + GUARD, cwd=ROOT, capture_output=True, text=True).stdout
    ok = subprocess.run(["git", "ls-files", "--error-unmatch"] + GUARD, cwd=ROOT, capture_output=True).returncode == 0
    if st.strip() or not ok:
        sys.exit("plan or permission record is not committed unchanged; refusing to run")
    for tag in ("", "_L1", "_L2", "_L3"):
        for k in ("pairs", "neuron_counts"):
            if not (V3 / f"baseline_{k}{tag}{SUF}.pkl").exists():
                sys.exit(f"missing measurement file baseline_{k}{tag}{SUF}.pkl; refusing to run on a partial grid")


def load(tag):
    pairs = pickle.load(open(V3 / f"baseline_pairs{tag}{SUF}.pkl", "rb"))
    done = pickle.load(open(V3 / f"baseline_neuron_counts{tag}{SUF}.pkl", "rb"))
    return {e: (done[ks][0].astype(float) - done[kc][0].astype(float)) for e, (ks, kc) in pairs.items()}   # trials x neurons


def stat_series(d, name):
    if name == "mean":
        return d.mean(1)
    if name == "median":
        return np.median(d, axis=1)
    return stats.trim_mean(d, 0.10 if name == "trim10" else 0.25, axis=1)


def call(series, cutoff):
    m = float(series.mean())
    if np.all(series == 0):
        return 0
    sd = float(series.std(ddof=1))
    p = 0.0 if sd <= 1e-9 * max(1.0, abs(m)) else float(stats.ttest_1samp(series, 0.0).pvalue)
    return 1 if (m >= cutoff and p < 0.01) else (-1 if (m <= -cutoff and p < 0.01) else 0)


def frac_call(d, tau, phi):
    di = d.mean(0)
    fp, fm = float((di >= tau).mean()), float((di <= -tau).mean())
    return 1 if (fp >= phi and fp > fm) else (-1 if (fm >= phi and fm > fp) else 0)


def family(cfg):
    kind = cfg[0]
    if kind == "frac":
        return "F1"
    _, st, c, rho = cfg
    base = (st == "mean" and c == 2.0)
    if rho == 1.0:
        return "F0" if base else "F1"
    return "F2" if base else "F3"


def ba(y, yh):
    return float(np.mean([np.mean(yh[y == k] == k) for k in CLASSES if (y == k).any()]))


def recalls(y, yh):
    return {k: float(np.mean(yh[y == k] == k)) for k in CLASSES if (y == k).any()}


def main():
    global TRIALS, SUF
    ap = argparse.ArgumentParser()
    ap.add_argument("--trials", type=int, choices=(5, 30), default=30)
    TRIALS = ap.parse_args().trials
    SUF = "_T30" if TRIALS == 30 else ""
    guard()
    rows = load_rows8("train", "all").reset_index(drop=True)
    ids = rows.exp_id.tolist()
    y = rows.outcome_sign.astype(int).values
    grp, src = rows.split_group.values, rows.group.values
    D = {c: load(t) for c, t in (("L1", "_L1"), ("L2", "_L2"), ("L3", "_L3"), ("whole", ""))}
    cfgs, cols = [], []
    for st, c, rho in itertools.product(STATS, CUTOFFS, RHOS):
        cfgs.append(("hz", st, c, rho))
        out = []
        for e in ids:
            S = {k: stat_series(D[k][e], st) for k in D}
            c1, c2, c3, c4 = S["L1"], S["L2"] - S["L1"], S["L3"] - S["L2"], S["whole"] - S["L3"]
            out.append(call(c1 + rho * c2 + rho ** 2 * c3 + rho ** 3 * c4, c))
        cols.append(out)
    for tau, phi in itertools.product(TAUS, PHIS):
        cfgs.append(("frac", tau, phi, 1.0))
        cols.append([frac_call(D["whole"][e], tau, phi) for e in ids])
    C = np.array(cols)                                    # configs x rows
    default = cfgs.index(("hz", "mean", 2.0, 1.0))
    fam = np.array([family(c) for c in cfgs])
    # distance from the default, for tie-breaks (smaller is closer)
    dist = np.array([0 if i == default else 1 + (c[1] != "mean" if c[0] == "hz" else 3) + (c[2] != 2.0 if c[0] == "hz" else 0) + (c[3] != 1.0) for i, c in enumerate(cfgs)])
    saved = pd.concat([pd.read_csv(ROOT / "results/phase5/baseline_train.csv"), pd.read_csv(ROOT / "results/phase7/v2/baseline_round2_train.csv")]).set_index("exp_id")
    agree = float(np.mean(C[default] == saved.loc[ids, "pred_sign"].values))

    ug = np.unique(grp)
    results = {}
    for variant, keep in (("without_Root_2008_005", np.array([e != EXCLUDE for e in ids])), ("with_Root_2008_005", np.ones(len(ids), bool))):
        for fname, mask in (("F1", fam == "F1"), ("F2", fam == "F2"), ("F3", fam == "F3"), ("all", np.ones(len(cfgs), bool))):
            allowed = np.flatnonzero(mask | (np.arange(len(cfgs)) == default))
            rng = np.random.default_rng(0)
            gains, rec_gain, loso = [], [], {s: [] for s in BIG_SOURCES}
            chosen = {}
            for _ in range(N_DRAWS):
                perm = rng.permutation(ug)
                fmap = {g: i % 3 for i, g in enumerate(perm)}
                f = np.array([fmap[g] for g in grp])
                pred = np.zeros(len(y), int)
                for k in range(3):
                    tr = (f != k) & keep
                    scores = np.array([ba(y[tr], C[i][tr]) for i in allowed])
                    best = max(range(len(allowed)), key=lambda j: (scores[j], -dist[allowed[j]]))
                    pred[f == k] = C[allowed[best]][f == k]
                    chosen[cfgs[allowed[best]]] = chosen.get(cfgs[allowed[best]], 0) + 1
                yk, pk, dk = y[keep], pred[keep], C[default][keep]
                gains.append(ba(yk, pk) - ba(yk, dk))
                r1, r0 = recalls(yk, pk), recalls(yk, dk)
                rec_gain.append({k: r1[k] - r0[k] for k in r1})
                for s in BIG_SOURCES:
                    m2 = keep & (src != s)
                    loso[s].append(ba(y[m2], pred[m2]) - ba(y[m2], C[default][m2]))
            gains = np.array(gains)
            rg = {str(k): round(float(np.mean([r[k] for r in rec_gain])), 4) for k in CLASSES}
            results[f"{variant}|{fname}"] = dict(
                mean_gain=round(float(gains.mean()), 4), share_draws_above=round(float((gains > 0).mean()), 3),
                gain_without_source={s: round(float(np.mean(v)), 4) for s, v in loso.items()},
                mean_recall_change=rg, default_ba=round(ba(y[keep], C[default][keep]), 4),
                most_chosen=[(str(k), v) for k, v in sorted(chosen.items(), key=lambda kv: -kv[1])[:3]])
    # gates (plan section 5), per family, both variants
    verdict = {}
    for fname in ("F1", "F2", "F3", "all"):
        ok = True
        why = []
        for variant in ("without_Root_2008_005", "with_Root_2008_005"):
            r = results[f"{variant}|{fname}"]
            g = [r["mean_gain"] >= 0.03, r["share_draws_above"] >= 0.90, all(v > 0 for v in r["gain_without_source"].values()),
                 all(v >= -0.10 for v in r["mean_recall_change"].values())]
            ok &= all(g)
            why.append((variant, g))
        verdict[fname] = dict(passes=bool(ok), detail=why)
    # at 30 trials the default must reproduce the saved Shiu calls (same seeds); if it does not, the gain is not against Shiu: no adoption
    reference_ok = TRIALS == 5 or agree >= 0.98
    passing = [f for f in ("F1", "F2", "F3", "all") if verdict[f]["passes"] and reference_ok]
    best_family = max(passing, key=lambda f: results[f"without_Root_2008_005|{f}"]["mean_gain"]) if passing else None
    spec = {"status": "no candidate passed all gates", "model": "Shiu default"}
    if best_family:
        keep = np.array([e != EXCLUDE for e in ids])
        mask = {"F1": fam == "F1", "F2": fam == "F2", "F3": fam == "F3", "all": np.ones(len(cfgs), bool)}[best_family]
        allowed = np.flatnonzero(mask | (np.arange(len(cfgs)) == default))
        sc = [(ba(y[keep], C[i][keep]), -dist[i], i) for i in allowed]
        _, _, bi = max(sc)
        spec = {"status": "adopted", "family": best_family, "config": list(cfgs[bi]), "in_sample_ba": round(ba(y[keep], C[bi][keep]), 4)}
    out = dict(rows=len(ids), default_agreement_with_saved_30_trial_calls=round(agree, 4),
               default_ba_5_trials_all_rows=round(ba(y, C[default]), 4), results=results, verdict=verdict, spec=spec)
    out["trials"] = TRIALS
    out["reference_ok"] = bool(reference_ok)
    out["saved_30_trial_shiu_ba_all_rows"] = round(ba(y, saved.loc[ids, "pred_sign"].values), 4)
    final = TRIALS == 30
    nm = lambda base, ext: f"{base}.{ext}" if final else f"{base}_5trial.{ext}"     # the 5-trial run never writes v3_spec.json
    (V3 / nm("gate_results", "json")).write_text(json.dumps(out, indent=1, default=str))
    if final:
        (V3 / "v3_spec.json").write_text(json.dumps(spec, indent=1))
    pd.DataFrame({"config": [str(c) for c in cfgs], "family": fam, "in_sample_ba_without_Root": [round(ba(y[[e != EXCLUDE for e in ids]], C[i][[e != EXCLUDE for e in ids]]), 4) for i in range(len(cfgs))]}).to_csv(V3 / nm("gate_table", "csv"), index=False)
    print(json.dumps({"trials": TRIALS, "rows": out["rows"], "default_agreement_with_saved_30_trial_calls": out["default_agreement_with_saved_30_trial_calls"],
                      "default_ba_this_run_all_rows": out["default_ba_5_trials_all_rows"], "saved_30_trial_shiu_ba_all_rows": out["saved_30_trial_shiu_ba_all_rows"]}))
    for k, v in results.items():
        print(k, {a: v[a] for a in ("mean_gain", "share_draws_above", "gain_without_source", "mean_recall_change")})
    print("VERDICT", {f: verdict[f]["passes"] for f in verdict}); print("SPEC", spec)


if __name__ == "__main__":
    main()
