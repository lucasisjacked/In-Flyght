"""Phase 4: assemble benchmark/experiments.csv from the per-paper source files.

Columns follow the plan (exp_id, source_doi, figure, stim_cell_type,
stim_flywire_ids, readout_cell_type, readout_flywire_ids, method,
outcome_sign, outcome_size, mapping_confidence, notes) plus:
  usable        yes / no / check  (no = excluded with a reason in notes;
                check = needs Lucas's figure check before use)
  calibration   True if the row is the kind of result Shiu et al. used to pick
                w_syn (sugar GRN activation -> MN9 firing; bioRxiv
                10.1101/2023.05.02.539144, Methods). Never allowed in the test set.
  group         unit for the train/test split (source paper)
  interaction   True for rows whose outcome is a change relative to another
                condition (e.g. sugar+bitter vs sugar alone)

FlyWire IDs are v783 root IDs, ';'-separated. A v630 ID missing from v783 is
mapped with results/phase1/id_map_v630_to_v783.csv when available; any other
missing ID is mapped here by the same wiring-similarity method and logged.

Run: python3 src/benchmark.py
"""
import json
import pickle
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
SRC = ROOT / "benchmark" / "sources"
MAP = ROOT / "benchmark" / "mappings"
OUT = ROOT / "benchmark" / "experiments.csv"
SHIU = ROOT / "data" / "Drosophila_brain_model"

ids783 = set(pd.read_csv(SHIU / "Completeness_783.csv", index_col=0).index)
neurons = pd.read_parquet(ROOT / "data" / "neurons.parquet")


def load_v630_map():
    m = {}
    for p in [ROOT / "results" / "phase1" / "id_map_v630_to_v783.csv", MAP / "id_map_v630_to_v783_benchmark.csv"]:
        if p.exists():
            d = pd.read_csv(p)
            m.update(dict(zip(d.v630_id.astype("int64"), d.v783_best.astype("int64"))))
    return m


V630_MAP = load_v630_map()
UNMAPPED_V630 = set()


def to783(ids):
    out = []
    for i in ids:
        i = int(i)
        if i in ids783:
            out.append(i)
        elif i in V630_MAP:
            out.append(V630_MAP[i])
        else:
            UNMAPPED_V630.add(i)
    return out


def fmt(ids):
    return ";".join(str(i) for i in sorted(set(ids)))


def franconville():
    pairs = pd.read_csv(SRC / "franconville2018_pairs.csv")
    tmap = pd.read_csv(MAP / "franconville2018_types.csv").set_index("franconville_type")
    rows = []
    for k, r in enumerate(pairs.itertuples()):
        s, t = tmap.loc[r.stim_type], tmap.loc[r.readout_type]
        conf_order = {"high": 2, "medium": 1, "unmapped": 0}
        c = min(conf_order[s.mapping_confidence], conf_order[t.mapping_confidence])
        conf = {2: "high", 1: "medium", 0: "unmapped"}[c]
        usable, note = "yes", f"{r.exp_type} pair; n={r.n_flies} flies"
        if r.exp_type == "Self stimulation":
            usable, note = "no", "self-stimulation control (same type expresses opsin and indicator)"
        elif conf == "unmapped":
            usable, note = "no", note + "; a cell type has no FlyWire mapping"
        rows.append(dict(
            source_key=f"franconville2018:{r.pair}",
            source_doi=r.source_doi, figure=r.figure,
            stim_cell_type=f"{r.stim_type} ({s.flywire_cell_types or 'unmapped'})",
            stim_flywire_ids="" if pd.isna(s.flywire_root_ids) else s.flywire_root_ids,
            readout_cell_type=f"{r.readout_type} ({t.flywire_cell_types or 'unmapped'})",
            readout_flywire_ids="" if pd.isna(t.flywire_root_ids) else t.flywire_root_ids,
            method="optogenetics (CsChrimson) + calcium imaging (GCaMP6m), explant brain; 20 pulses",
            outcome_sign=int(r.outcome_sign), outcome_size=r.integ_norm_20_pulses,
            mapping_confidence=conf, usable=usable, calibration=False, interaction=False,
            group="franconville2018", notes=note))
    return rows


def hampel():
    d = pd.read_csv(SRC / "hampel2015_pairs.csv")
    sets = json.load(open(ROOT / "results" / "phase1" / "shiu_v630_sets.json"))
    # FlyWire IDs: aBN1 from Shiu figures.ipynb cell 62; aDN1 / aDN2 from cell 54
    # (variables id_DN1_1, id_DN2_l); aJO-C/E approximated by Shiu's JO-CE set (cell 50).
    known = {
        "aBN1": (to783([720575940630907434]), "high", "Shiu et al. figures.ipynb cell 62 (FlyWire type SAD093)"),
        "aDN1": (to783([720575940616185531]), "medium", "Shiu et al. figures.ipynb cell 54, variable id_DN1_1 (one neuron)"),
        "aDN2": (to783([720575940629806974]), "medium", "Shiu et al. figures.ipynb cell 54, variable id_DN2_l (one neuron)"),
        "aJO (zones C/E)": (to783(sets["neu_JON_CE"]), "medium", "Shiu et al. JO-CE set (figures.ipynb cell 50); Hampel's aJO+C/E driver may differ. Note: eLife 108044 reports that in the connectome only JO-F neurons connect to aBN2 and aDN2, so the driver may include other JO subtypes"),
    }
    known["aDN (aDN-LexA)"] = (known["aDN1"][0] + known["aDN2"][0], "medium", "aDN1 + aDN2 as above")
    # aBN2: three LB23 neurons labeled aBN2_1-3 in Supplementary file 16 (column Fig13E) of
    # eLife 108044 (Hampel/Seeds lab, mechanosensory connectome of the head), v783 root IDs.
    known["aBN2"] = (to783([720575940634683237, 720575940618961857, 720575940621355759]), "high",
                     "eLife 108044 Supplementary file 16 (aBN2_1-3, v783 IDs)")
    rows = []
    for r in d.itertuples():
        s = known.get(r.stim_type)
        t = known.get(r.readout_type)
        conf = "unmapped" if (s is None or t is None) else min([s[1], t[1]], key=["unmapped", "low", "medium", "high"].index)
        usable = {"yes": "yes", "weak": "check", "no": "no"}[r.usable]
        if conf == "unmapped" and usable != "no":
            usable = "no"
        notes = "; ".join(x for x in [r.notes if isinstance(r.notes, str) else "",
                                      f"stim mapping: {s[2]}" if s else "stim cell type not yet mapped to FlyWire",
                                      f"readout mapping: {t[2]}" if t else "readout cell type not yet mapped to FlyWire"] if x)
        rows.append(dict(
            source_key=f"hampel2015:{r.pair}", source_doi=r.source_doi, figure=r.figure,
            stim_cell_type=r.stim_type, stim_flywire_ids=fmt(s[0]) if s else "",
            readout_cell_type=r.readout_type, readout_flywire_ids=fmt(t[0]) if t else "",
            method="optogenetics (CsChrimson) + calcium imaging (GCaMP6s), isolated CNS",
            outcome_sign=int(r.outcome_sign), outcome_size="", mapping_confidence=conf,
            usable=usable, calibration=False, interaction=False, group="hampel2015", notes=notes))
    return rows


def shiu2022():
    d = pd.read_csv(SRC / "shiu2022_rows.csv")
    sets = json.load(open(ROOT / "results" / "phase1" / "shiu_v630_sets.json"))
    sez = pickle.load(open(SHIU / "sez_neurons.pickle", "rb"))
    low = {k.lower().replace("_", "-"): k for k in sez}
    grn = {"sugar": sets["neu_sugar"], "water": sets["neu_water"], "bitter": sets["neu_bitter"]}
    rows = []
    for r in d.itertuples():
        key = r.readout_type.lower()
        t_ids = to783(sez[low[key]]) if key in low else []
        stim_mods = [m for m in ("sugar", "water", "bitter") if r.stim_type.lower().startswith(m) or f"+ {m}" in r.stim_type]
        s_ids = to783(sum((grn[m] for m in stim_mods), []))
        conf = "medium" if t_ids else "unmapped"   # GRN sets are Shiu's right-hemisphere labellar sets
        usable = "yes"
        notes = [r.notes] if isinstance(r.notes, str) else []
        if not t_ids:
            usable = "no"
            notes.append(f"{r.readout_type} not in Shiu's sez_neurons.pickle")
        if r.pair == "sugar GRNs -> G2N-1":
            notes.append("confirmed in Fig. 5C during the 2026-11-26 spot check")
        notes.append(f"readout IDs: Shiu et al. sez_neurons.pickle['{low.get(key, '?')}']; stim: Shiu's {'+'.join(stim_mods)} GRN set(s)")
        calib = r.readout_type == "MN9" and stim_mods == ["sugar"]
        rows.append(dict(
            source_key=f"shiu2022:{r.pair}", source_doi=r.source_doi, figure=r.figure,
            stim_cell_type=r.stim_type, stim_flywire_ids=fmt(s_ids),
            readout_cell_type=r.readout_type, readout_flywire_ids=fmt(t_ids),
            method=r.method, outcome_sign=int(r.outcome_sign), outcome_size="",
            mapping_confidence=conf, usable=usable, calibration=calib,
            interaction="vs sugar" in r.pair, group="shiu2022", notes="; ".join(notes)))
    return rows


def shiu2024():
    """Shiu et al. 2024 experimental tests (Fig. 3d,e and Fig. 5h of the published paper).
    Neuron sets are Shiu's own (figures.ipynb), so the mapping is high confidence.
    Checked 2026-11-26 against the published text and Supplementary Table 9."""
    d = pd.read_csv(SRC / "shiu2024_rows.csv")
    sets = json.load(open(ROOT / "results" / "phase1" / "shiu_v630_sets.json"))
    MN9, ABN1 = 720575940660219265, 720575940630907434
    groups = {"JO-CE": sets["neu_JON_CE"], "JO-F": sets["neu_JON_F"], "aBN1": [ABN1], "MN9 / PER": [MN9],
              "sugar": sets["neu_sugar"], "bitter": sets["neu_bitter"], "Ir94e": sets["neu_ir94e"]}
    rows = []
    for r in d.itertuples():
        stim_keys = [k for k in ("JO-CE", "JO-F", "Ir94e", "bitter", "sugar") if k in r.stim_type]
        s_ids = to783(sum((groups[k] for k in stim_keys), []))
        t_ids = to783(groups[r.readout_type])
        rows.append(dict(
            source_key=f"shiu2024:{r.pair}", source_doi=r.source_doi, figure=r.figure,
            stim_cell_type=r.stim_type, stim_flywire_ids=fmt(s_ids),
            readout_cell_type=r.readout_type, readout_flywire_ids=fmt(t_ids),
            method=r.method, outcome_sign=int(r.outcome_sign), outcome_size="",
            mapping_confidence="high", usable=r.usable, calibration=False,
            interaction="sucrose" in r.pair, group="shiu2024",
            notes=f"{r.notes}; neuron sets: Shiu et al. figures.ipynb ({', '.join(stim_keys)}); evidence: {r.evidence}"))
    return rows


def shiu2024_screen():
    """Shiu et al. 2024 Fig. 2 screen: 106 SEZ cell types activated, rostrum extension
    scored (benchmark/sources/shiu2024_screen.csv, from Supplementary Table 3 via
    src/benchmark_shiu2024_screen.py). Stimulated neurons: Shiu's sez_neurons.pickle,
    the set the paper used for its Fig. 2 predictions. Readout: MN9 (the same single
    MN9 as every other MN9 row)."""
    d = pd.read_csv(SRC / "shiu2024_screen.csv")
    sez = pickle.load(open(SHIU / "sez_neurons.pickle", "rb"))
    MN9 = 720575940660219265
    key_of = {k.lower(): k for k in sez}   # Table 3 and the pickle differ in capitalization only
    rows = []
    for r in d.itertuples():
        key = key_of[r.stim_type.lower()]
        s_ids = to783(sez[key])
        usable = "yes" if s_ids else "no"
        notes = [f"fraction of flies extending (best line) = {r.extension_fraction}; lines: {r.lines}",
                 f"stim IDs: Shiu et al. sez_neurons.pickle['{key}']",
                 "outcome rule (paper's own): any extension -> +1"]
        rows.append(dict(
            source_key=f"shiu2024_screen:{r.stim_type}", source_doi=r.source_doi, figure=r.figure,
            stim_cell_type=r.stim_type, stim_flywire_ids=fmt(s_ids),
            readout_cell_type="MN9 / rostrum extension", readout_flywire_ids=fmt(to783([MN9])),
            method=r.method, outcome_sign=int(r.outcome_sign), outcome_size=r.extension_fraction,
            mapping_confidence="high", usable=usable, calibration=False, interaction=False,
            group="shiu2024", notes="; ".join(notes)))
    return rows


def main():
    rows = franconville() + hampel() + shiu2022() + shiu2024() + shiu2024_screen()
    df = pd.DataFrame(rows)
    df.insert(0, "exp_id", [f"{g}_{i:03d}" for g, i in zip(df.group, df.groupby("group").cumcount() + 1)])
    # every row must cite a paper and a figure
    assert df.source_doi.notna().all() and (df.source_doi != "").all()
    assert df.figure.notna().all() and (df.figure != "").all()
    assert df.outcome_sign.isin([-1, 0, 1]).all()
    for col in ["stim_flywire_ids", "readout_flywire_ids"]:
        bad = df[(df.usable == "yes") & (df[col] == "")]
        assert bad.empty, f"usable rows without {col}: {bad.exp_id.tolist()}"
        for ids in df[col]:
            for i in str(ids).split(";"):
                if i:
                    assert int(i) in ids783, f"{i} not a v783 ID"
    cols = ["exp_id", "source_doi", "figure", "stim_cell_type", "stim_flywire_ids", "readout_cell_type",
            "readout_flywire_ids", "method", "outcome_sign", "outcome_size", "mapping_confidence", "notes",
            "usable", "calibration", "interaction", "group", "source_key"]
    df[cols].to_csv(OUT, index=False)
    print(f"wrote {OUT.relative_to(ROOT)}: {len(df)} rows")
    print(df.groupby(["group", "usable"]).size().unstack(fill_value=0).to_string())
    u = df[df.usable == "yes"]
    print(f"usable: {len(u)}; by sign {u.outcome_sign.value_counts().to_dict()}; "
          f"by confidence {u.mapping_confidence.value_counts().to_dict()}; calibration rows {int(u.calibration.sum())}")
    if UNMAPPED_V630:
        print(f"WARNING: {len(UNMAPPED_V630)} v630 IDs not in v783 and not mapped: {sorted(UNMAPPED_V630)}")
        json.dump(sorted(UNMAPPED_V630), open("/tmp/unmapped_v630.json", "w"))


if __name__ == "__main__":
    main()
