#!/usr/bin/env python3
"""Figure pass (session 6, 2026-12-02): apply what was read from PDF page images.

Run AFTER the C-paper JSONs are merged (merge_batches.py), from anywhere:
    python3 -I apply_figure_pass.py

What it does (all edits are listed in this file so they can be reviewed):
  * updates the rows that carried "NEEDS FIGURE" after the text pass,
  * splits two pooled rows (Cohn 2015 MBON -> DAN; Bidaye 2020 "other LC classes") into
    per-target rows named <paper>_F01, F02 ... (the pooled rows are set to include = no),
  * notes two Part 2 fixes (Joesch resting potential confirmed; Taisz ED50 assignment resolved),
  * writes benchmark/round2/figure_pass_log.csv (one line per item, resolved or not).

Rules used: a sign is read only where the legend names the stimulus and the readout and the
graph shows an unambiguous direction. Nothing is estimated as an effect size. Every figure-read
row says "FIGURE READ" at the start of notes so it can be found for Lucas's spot check.
Where a figure could not settle the sign, the row is include = no (or stays check) with the reason.
"""
import csv
import os

HERE = os.path.dirname(os.path.abspath(__file__))
R2 = os.path.dirname(HERE)
P1 = os.path.join(R2, "rows_part1.csv")
P2 = os.path.join(R2, "part2_parameters.csv")
LOG = os.path.join(R2, "figure_pass_log.csv")
FR = "FIGURE READ 2026-12-02 (read from the PDF page image; sign read from the graph, no effect size recorded; spot-check against the figure): "


def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        r = csv.DictReader(f)
        return r.fieldnames, list(r)


def write(path, cols, rows):
    tmp = path + ".tmp"          # write to a temp file first so a crash cannot truncate the real CSV
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    os.replace(tmp, path)


cols1, rows1 = read(P1)
by_id = {r["row_id"]: r for r in rows1}
log = []
if "Cohn_2015_Cell_F01" in by_id:
    raise SystemExit("figure pass already applied to rows_part1.csv; nothing to do")


def upd(row_id, item, **kw):
    status = kw.pop("_status", "resolved")
    r = by_id[row_id]
    r.update(kw)
    log.append(dict(paper_key=r["paper_key"], item=row_id, what=item,
                    result=f"sign {r['outcome_sign'] or 'none'}, include {r['include']}", status=status))


def new_rows(base_id, specs, start=1):
    """Append rows copied from base row; specs = list of dicts of overrides."""
    base = by_id[base_id]
    out = []
    for i, s in enumerate(specs, start):
        r = dict(base)
        r.update(s)
        r["row_id"] = f"{base['paper_key']}_F{i:02d}"
        rows1.append(r)
        by_id[r["row_id"]] = r
        out.append(r)
    return out


# ---------------------------------------------------------------- Root 2008
upd("Root_2008_Neuron_002", "Fig. 4D-E control PN firing vs light intensity",
    outcome_sign="+1", include="yes", exclude_reason="",
    evidence="FIGURE READ p. 17, Fig. 4D-E (graph, no quote): control PN spike rate rises with ORN light intensity",
    notes=FR + "control (black) PN firing rises steadily with ChR2 light intensity (Fig. 4E, mean +/- SEM, n = 8) and spikes follow the 500 ms light (Fig. 4D). GABAB-R2 RNAi in Or47b ORNs (red) raised the gain (* at several intensities).")

# ---------------------------------------------------------------- Fujiwara 2022
upd("Fujiwara_2022_Neuron_001", "Fig. 7B HS-cell Vm on LAL-PS-ANcontra activation",
    outcome_sign="+1", include="yes", exclude_reason="",
    notes=FR + "in LAL-PS-ANcontra>Chrimson flies (magenta, n = 5 cells) HS-cell Vm depolarizes sharply at light onset (peak above the 1 mV scale bar) and decays during the light; controls (gray, n = 3) stay flat. Paper says no direct synapses; 1-3 synapses away (Fig. S7E).")

# ---------------------------------------------------------------- Kim 2025
upd("Kim_HS_2025_Curr_Biol_007", "Fig. 5B bottom control LHN2 Vm during methyl acetate",
    outcome_sign="+1", include="yes", exclude_reason="",
    evidence="FIGURE READ p. 40, Fig. 5B bottom (graph, no quote): control LHN2 Vm depolarizes during methyl acetate pulses",
    notes=FR + "control LHN2 Vm steps up from rest at the first methyl acetate pulse and oscillates with the 5 Hz pulses (n = 15 control cells); i.e. depolarization (the legend of Fig. 5C says the transient average is unchanged by DM1 Unc13B RNAi). LHN1 DM4 responses are in Fig. S5 only (supplement, not in the PDF).")

# ---------------------------------------------------------------- Liang 2019
upd("Liang_2019_Neuron_003", "Fig. 7A-B EB-R2 after ATP in PPM3-EB>P2X2",
    outcome_sign="+1", include="yes", exclude_reason="",
    evidence="FIGURE READ p. 32, Fig. 7A-B (graph, no quote): EB-RN GCaMP rises after ATP in PPM3-EB>P2X2; flat in UAS-P2X2-only controls",
    notes=FR + "ATP bath raises EB-R2 F/F0 (light-blue trace, Fig. 7A left, n = 5 flies); UAS-P2X2-only controls stay flat (7A right); Fig. 7B max dF/F0 of individual EB-RNs is well above 0 (about 0 in controls). Bath ATP, so other effects of ATP on non-P2X2 tissue are not excluded by the legend.")
new_rows("Liang_2019_Neuron_003", [
    dict(readout_cell_type=n, readout_driver_or_ids="cry-LexA > GCaMP6s (circadian pacemaker neurons)", outcome_sign="0", include="check",
         exclude_reason="figure only; no per-cell-type test in the legend",
         evidence="FIGURE READ p. 32, Fig. 7A-B (graph, no quote): clock-neuron GCaMP stays near baseline after ATP in PPM3-EB>P2X2",
         notes=FR + f"{n} traces stay near F/F0 = 1 after ATP in PPM3-EB>P2X2 flies (Fig. 7A left) and Fig. 7B max dF/F0 of these cells scatters around 0, like the +>P2X2 controls. 0 is read from the graph only (no test shown).")
    for n in ("LNd (clock neurons)", "l-LNv", "s-LNv")])
log.append(dict(paper_key="Liang_2019_Neuron", item="Liang_2019_Neuron_F01-F03", what="clock neurons after PPM3-EB activation (new rows)", result="sign 0, include check", status="resolved"))

# ---------------------------------------------------------------- Bidaye 2020
upd("Bidaye_2020_Neuron_005", "Fig. 3C LC10 -> P9",
    include="yes", exclude_reason="",
    notes="FIGURE READ 2026-12-02 (PDF p. 34): LC10 bar in Fig. 3C is near zero (slightly negative) with no significance mark vs the Chrimson control; agrees with the text sentence. Discussion sentence cites Fig. 3C. Sign 0 = not significant (Mann-Whitney), not a measured absence.")
upd("Bidaye_2020_Neuron_003", "Fig. 3C two LC11 lines",
    notes="FIGURE READ 2026-12-02 (PDF p. 34): Fig. 3C has two LC11 bars: R22H02 (LC11) is positive with * (this row's +1), but the LC11 split-Gal4 bar is about 0 with no mark (row Bidaye_2020_Neuron_F01). The two lines disagree. EM: LC11 reaches P9 via an intermediate neuron, not directly.")
upd("Bidaye_2020_Neuron_006", "pooled 'other LC classes' split into LC11-split, LC16, LC17",
    include="no", exclude_reason="pooled row; replaced by per-class rows Bidaye_2020_Neuron_F01-F03 (read from Fig. 3C)",
    notes="FIGURE READ 2026-12-02: classes named from Fig. 3C axis (LC9, LC10, LC11, LC16, LC17, R22H02 LC11, BPN). Superseded by F01-F03.")
new_rows("Bidaye_2020_Neuron_006", [
    dict(stim_cell_type="LC11 (split-Gal4 line)", include="check", outcome_sign="0",
         exclude_reason="the second LC11 line (R22H02) is positive; two lines disagree",
         figure_panel="Fig. 3C",
         notes="FIGURE READ 2026-12-02 (PDF p. 34): LC11 split-Gal4 bar about 0, no significance mark vs Chrimson control (Mann-Whitney). The R22H02 (LC11) bar is positive with * (row 003)."),
    dict(stim_cell_type="LC16 (lobula columnar)", include="yes", outcome_sign="0", exclude_reason="", figure_panel="Fig. 3C",
         notes="FIGURE READ 2026-12-02 (PDF p. 34): LC16 bar about 0, no significance mark vs Chrimson control (Mann-Whitney); text says the other tested LC split-Gal4 drivers did not elicit P9 responses."),
    dict(stim_cell_type="LC17 (lobula columnar)", include="yes", outcome_sign="0", exclude_reason="", figure_panel="Fig. 3C",
         notes="FIGURE READ 2026-12-02 (PDF p. 34): LC17 bar slightly below 0, no significance mark vs Chrimson control (Mann-Whitney); text says the other tested LC split-Gal4 drivers did not elicit P9 responses."),
])
log.append(dict(paper_key="Bidaye_2020_Neuron", item="Bidaye_2020_Neuron_F01-F03", what="LC11-split, LC16, LC17 -> P9 (new rows)", result="sign 0 (F01 check, F02-F03 yes)", status="resolved"))

# ---------------------------------------------------------------- Li 2025
upd("Li_J_2025_Curr_Biol_preprint_011", "Fig. 6H peafowl sucrose response, starved vs refed",
    outcome_sign="+1", include="yes", exclude_reason="", interaction="yes",
    evidence="FIGURE READ p. 28, Fig. 6H (graph, no quote): peafowl sucrose peak dF/F larger in starved than refed (*** in legend key)",
    notes=FR + "peafowl peak dF/F to 1 M sucrose is clearly larger in starved than in refed flies (n = 15-18 flies, two-way ANOVA, *** marked); other tastants small. Sign is of the starved-minus-refed change. Same figure: marge (6D) larger when starved (*), rattle (6B) not different.")

# ---------------------------------------------------------------- Yaksi & Wilson 2010
upd("Yaksi_and_Wilson_2010_Neuron_R06", "Fig. 8D-E fenchone, antennae removed -> VC1 PN",
    outcome_sign="+1", include="yes", exclude_reason="",
    evidence="FIGURE READ p. 23, Fig. 8E (graph, no quote): fenchone drives strong VC1 PN spiking with antennae removed",
    notes=FR + "with antennae removed, fenchone (10^-2 and 10^-4) evokes strong VC1 PN firing in control flies (black PSTH, Fig. 8E); 10^-6 gives a small response; shakB2 does not differ. With intact antennae the response is also excitatory (Fig. 8A,B).")

# ---------------------------------------------------------------- Cohn 2015: split 4 pooled rows into 16
for pid in ("Cohn_2015_Cell_011", "Cohn_2015_Cell_012", "Cohn_2015_Cell_013", "Cohn_2015_Cell_014"):
    upd(pid, "pooled over gamma-compartment DANs; split", include="no",
        exclude_reason="pooled readout; replaced by per-compartment rows Cohn_2015_Cell_F01-F16 read from Fig. 3B-E",
        notes="FIGURE READ 2026-12-02 (PDF p. 21): superseded by per-compartment rows F01-F16.")
# (MBON, DAN compartment, sign, include, trend note)
cohn = [
    ("g2", "g2", "-1", "check", "decline already underway before the stimulus mark"),
    ("g2", "g3", "+1", "yes", ""), ("g2", "g4", "+1", "yes", ""), ("g2", "g5", "+1", "yes", ""),
    ("g3", "g2", "-1", "check", "decline already underway before the stimulus mark"),
    ("g3", "g3", "-1", "check", "decline already underway before the stimulus mark"),
    ("g3", "g4", "+1", "yes", ""), ("g3", "g5", "+1", "yes", ""),
    ("g4", "g2", "-1", "yes", ""),
    ("g4", "g3", "-1", "check", "small decline from a flat baseline"),
    ("g4", "g4", "+1", "yes", ""), ("g4", "g5", "+1", "yes", ""),
    ("g5", "g2", "-1", "yes", ""), ("g5", "g3", "-1", "yes", ""), ("g5", "g4", "-1", "yes", ""), ("g5", "g5", "+1", "yes", ""),
]
panel = {"g2": "B", "g3": "C", "g4": "D", "g5": "E"}
sym = {"g2": "γ2", "g3": "γ3", "g4": "γ4", "g5": "γ5"}
specs = []
for mb, dan, sg, inc, why in cohn:
    specs.append(dict(
        stim_cell_type=f"{sym[mb]} MBON", readout_cell_type=f"{sym[dan]} compartment DANs",
        readout_driver_or_ids="TH + DDC promoters > sytGCaMP (all gamma-lobe DANs)",
        figure_panel=f"Fig. 3{panel[mb]} (stimulus-triggered average, {sym[dan]} trace)",
        outcome_sign=sg, include=inc,
        exclude_reason=("figure only; " + why) if inc == "check" else "",
        evidence=f"FIGURE READ p. 21, Fig. 3{panel[mb]} (graph, no quote): {sym[dan]} DAN trace after {sym[mb]} MBON activation",
        notes=FR + f"stimulus-triggered average of {sym[dan]} DAN presynaptic sytGCaMP after P2X2/ATP on the {sym[mb]} MBON goes {'up' if sg == '+1' else 'down'}" + (f" ({why})" if why else "") + ". MBON driver name is in the Supplemental Experimental Procedures (not in the PDF text)."))
new_rows("Cohn_2015_Cell_011", specs)
log.append(dict(paper_key="Cohn_2015_Cell", item="Cohn_2015_Cell_F01-F16", what="16 per-compartment rows from Fig. 3B-E (replace pooled rows 011-014)",
                result="12 yes / 4 check... see rows", status="resolved"))

# ---------------------------------------------------------------- rows from the C batches that need a figure
if "Siju_2020_Curr_Biol_002" in by_id:
    upd("Siju_2020_Curr_Biol_002", "Fig. 4B quinine vs sugar per compartment", include="no", outcome_sign="",
        exclude_reason="FIGURE READ: Fig. 4B plots a regression coefficient for taste valence per compartment, not an evoked-response sign",
        notes="FIGURE READ 2026-12-02 (PDF p. 9): Fig. 4A shows sample traces; Fig. 4B is a regression coefficient per MB compartment (some positive, some negative) with 98% CI. Not a +1/0/-1 response; Part 2 activity-dataset value at most.")
    upd("Siju_2020_Curr_Biol_003", "Fig. 2C cVA state space", include="no", outcome_sign="",
        exclude_reason="FIGURE READ: Fig. 2C is an LDA state-space plot, not a signed response; Fig. S5E-F is in the supplement",
        notes="FIGURE READ 2026-12-02 (PDF p. 6): Fig. 2C highlights cVA trials in an LDA space; no per-compartment response sign. Fig. S5E-F (mating state) is supplement-only and not in the PDF.")
if "Pacheco_2021_Nat_Neurosci_001" in by_id:
    for rid, nm in (("Pacheco_2021_Nat_Neurosci_001", "GH146 PNs"), ("Pacheco_2021_Nat_Neurosci_002", "OK107 KCs")):
        upd(rid, f"Ext. Data Fig. 4 sound -> {nm}", include="no", outcome_sign="",
            exclude_reason="FIGURE READ: heatmap shows sound-locked increases and decreases across ROIs; no single sign; stimulus drives several JON classes",
            notes="FIGURE READ 2026-12-02 (PDF p. 28, Extended Data Fig. 4c,d): z-scored heatmaps show many ROIs with sound-locked increases (yellow) and some decreases (blue) across pulse, sine and noise; 'auditory ROIs' are defined by responding. Not a signed row.")

# ---------------------------------------------------------------- Tanaka & Clark (cannot be resolved here)
upd("Tanaka_and_Clark_2020_Curr_Biol_001", "Fig. S5C is supplement-only",
    notes="NEEDS FILE (checked 2026-12-02): the 55-page PDF has no supplementary figures; Fig. S5C (LC11 response to T3 Chrimson) is in the Cell Press supplement (Document S1). Download it and attach to resolve the sign.",
    _status="needs file")
log[-1]["result"] = "not resolved: needs the supplement (Document S1)"

# ---------------------------------------------------------------- Frank 2017: only the PMC web page was read, no PDF on hand
for rid, what in (("PMCHTML_3A_Frank_2017_Curr_Biol_PMC5600489_003", "Fig. 3J R22C06 trace in humid air"),
                  ("PMCHTML_3A_Frank_2017_Curr_Biol_PMC5600489_004", "Fig. 3J R24G07 trace in dry air")):
    if rid in by_id:
        upd(rid, what, _status="needs file",
            notes="NEEDS FILE (checked 2026-12-02): Frank 2017 was read from the PMC web page; its PDF (PMC5600489) is not in FlightCheck_papers, so Fig. 3J could not be viewed. " + by_id[rid]["notes"])
        log[-1]["result"] = "not resolved: needs the PDF of Frank 2017 (PMC5600489)"

write(P1, cols1, rows1)

# ---------------------------------------------------------------- Part 2 notes
cols2, rows2 = read(P2)
by2 = {r["p2_id"]: r for r in rows2}
by2["Joesch_2008_Curr_Biol_p02"]["notes"] = ("CONFIRMED 2026-12-02 from the PDF page 2 image: text reads 'about -45 mV (-55 mV when corrected for the liquid junction potential)'. "
                                             "The extraction had turned the minus signs into a '2'; the stored value is correct.")
log.append(dict(paper_key="Joesch_2008_Curr_Biol", item="Joesch_2008_Curr_Biol_p02", what="lost minus sign in resting potential", result="confirmed -45 mV (-55 mV corrected)", status="resolved"))
t = by2["Taisz_2023_Cell_p14"]
t["value"] = "ORN 2.2 mm (RSE 0.0101); DA1 lPN 2.4 mm (RSE 0.0184); DA1 lvPN 1.5 mm (RSE 0.0177)"
t["notes"] = ("RESOLVED 2026-12-02 from the PDF page 5 image: the RSE printed on panels D, E, F (ORN 0.0101, lPN 0.0184, lvPN 0.0177) matches the legend's RSE values, "
              "so the legend's 'F, G, H' is a labeling typo and the ED50 values go ORN 2.2, lPN 2.4, lvPN 1.5 mm.")
log.append(dict(paper_key="Taisz_2023_Cell", item="Taisz_2023_Cell_p14", what="ED50 panel labels F,G,H vs D,E,F", result="ORN 2.2, lPN 2.4, lvPN 1.5 mm (matched by RSE)", status="resolved"))
write(P2, cols2, rows2)

# ---------------------------------------------------------------- items checked but not fixable here
log += [
    dict(paper_key="Zhang_SX_2025_Nature", item="paper", what="wrong paper (mouse)", result="the candidate list's own DOI (10.1038/s41586-024-08164-8) is this mouse paper, so the list entry was mislabeled as a fly taste paper; nothing is missing unless Lucas knows which fly paper was meant", status="no fly paper to find"),
    dict(paper_key="Turner_Evans_2021_Neuron_correction_notice_only", item="paper", what="correction notice only", result="it corrects Table S1 of Turner-Evans 2020 (PEN2 LexA line is LexA-VT20739); the 2020 paper is on hand and was read; no data in the notice", status="no data"),
    dict(paper_key="Pulver_2009_J_Neurophysiol", item="paper", what="PDF never downloaded", result="still needed: PMC2694103, PDF J00071-9.pdf", status="needs file"),
    dict(paper_key="Turner_Evans_2020_Neuron", item="p-values", what="lost minus signs in extracted p-values", result="no row or parameter depends on them (the two p-values stored are decimals, 0.37 and 0.30)", status="no impact"),
    dict(paper_key="Ribeiro_2018_Cell", item="degree signs", what="lost degree signs", result="no row depends on them", status="no impact"),
    dict(paper_key="Marin_2020_Curr_Biol", item="Table 1 NT column", what="garbled table text", result="not transcribed: lineage-based transmitter predictions for 52 PN types, not measurements; read from PDF Table 1 (pp. 6-8) if wanted", status="not done"),
    dict(paper_key="Clemens_2015_Neuron", item="Table 1, Fig. S2", what="table/supplement missing from text", result="not read this session (Part 2 only paper)", status="not done"),
    dict(paper_key="Yaksi_and_Wilson_2010_Neuron;Huang_2010_Neuron;Liang_2013_Neuron;Hong_and_Wilson_2015_Neuron;Awata_2019_PNAS;Siju_2020_Curr_Biol", item="supplement-only results", what="Figs S1,S3,S4 / S3,S4 / S2,S5,S6 / Suppl. Table 1 / SI S3H,S6G / S5E-F", result="supplements are not in the PDFs; need the supplement files from Lucas", status="needs file"),
]
write(LOG, ["paper_key", "item", "what", "result", "status"], log)
print("rows now", len(rows1), "| log lines", len(log))
