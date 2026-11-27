# Benchmark candidate papers (Phase 4, step 1)

Started 2026-11-24. Status of each candidate paper for `benchmark/experiments.csv`. A row only goes into the benchmark with a source DOI and figure, from data or text actually read; nothing from memory.

| # | Paper | DOI | What it measured | Rows (est.) | Data access | Status |
|---|---|---|---|---|---|---|
| 1 | Franconville, Beron & Jayaraman 2018, eLife | 10.7554/eLife.37017 | CsChrimson in one central-complex type, GCaMP6m imaging in another; 70 pairs, 1–30 light pulses; significance vs non-overlapping controls (p<0.01) | 46 with both types mapped (36 overlapping, 10 non-overlapping controls); 5 self-stimulation pairs excluded | Authors' released data on GitHub (romainfr/CX-Functional-Website), reachable; article XML from eLife's GitHub | **Extracted**: `benchmark/sources/franconville2018_pairs.csv`, mapping in `benchmark/mappings/franconville2018_types.csv` |
| 2 | Shiu et al. 2024, Nature (the model paper); preprint bioRxiv 10.1101/2023.05.02.539144 | 10.1038/s41586-024-07763-9 | Fig. 2: optogenetic activation of 106 SEZ split-GAL4 cell types, PER/MN9 readout; Fig. 3: Ir94e and bitter vs sugar PER; Fig. 4: silencing and water PER; Fig. 5G–H: aBN1 imaging with JO-CE vs JO-F activation | potentially ~110 (mostly the Fig. 2 screen) | Preprint PDF readable; published version (PMC11446845) needs Lucas's approval | **Partly read (preprint, via a summarizing fetch; verify each row against the text/figure before entry).** Calibration: w_syn was chosen so sugar GRN activation at 100 Hz gives about 80% of maximal MN9 firing, so sugar GRN → MN9/PER rows are calibration rows and stay out of the test set |
| 3 | Shiu, Sterne et al. 2022, eLife | 10.7554/eLife.79887 | Taste circuit from sugar GRNs to proboscis motor neurons; activation of second-order neurons, imaging/behavior | 36 (6 optogenetic GRN→neuron imaging, 30 tastant→neuron imaging) | eLife XML on GitHub | **Extracted**: `benchmark/sources/shiu2022_rows.csv`. FlyWire IDs for 10 of 12 neurons are in Shiu's `sez_neurons.pickle` (v630; Zorro and Cleaver missing). The sugar → G2N-1 row needs a figure check. Same lab and circuit as Shiu 2024; only sugar GRN → MN9 was used for calibration per the preprint, so these rows can be test rows, but split by paper keeps them together |
| 4 | Hampel et al. 2015, eLife | 10.7554/eLife.08758 | Antennal grooming command circuit; Fig. 6: CsChrimson in JO/aBN/aDN classes, GCaMP6 in putative partners | 7 usable, 1 to check, 1 excluded | eLife XML on GitHub | **Extracted**: `benchmark/sources/hampel2015_pairs.csv`. aBN1 = FlyWire SAD093 (Shiu); aBN2 = 3 neurons from eLife 108044 Supplementary file 16; aDN1/aDN2 from Shiu's figures.ipynb; aJO-C/E approximated by Shiu's JO-CE set (medium) |
| 5 | Tobin, Wilson & Lee 2017, eLife | 10.7554/eLife.24838 | ORN→PN unitary connections in one glomerulus (DM6): paired recordings plus EM synapse counts | few cell-type rows; per-connection strength vs count is useful as a check | eLife XML on GitHub | To read |
| 6 | Deere et al. 2023, eLife (listed earlier as "Dhanasiri et al."; no Drosophila paper by a Dhanasiri exists in PubMed or Europe PMC, and this DOI is Deere, ... Devineni, "Selective integration of diverse taste inputs within a single taste modality") | 10.7554/eLife.84856 | Optogenetic activation of bitter neuron subsets by organ, downstream pathways | to check | eLife XML on GitHub | To read |
| 7 | "An essential experimental control for functional connectivity mapping with optogenetics" (2025) | Dryad 10.5061/dryad.t4b8gtj77 | Methods paper on false positives in Chrimson→GCaMP assays (no-Gal4 control) | likely 0 rows; relevant to how much to trust imaging rows | Dryad (151 GB raw; not needed) | Read for caveats only |
| 8 | Turner, Mann & Clandinin 2021, Current Biology | PMC8519013 | Region-level resting-state functional connectivity vs connectome | not row-level | — | Extra check only (plan item 4) |
| 10 | Mechanosensory connectome of the head (Hampel/Seeds lab), eLife | 10.7554/eLife.108044 | FlyWire v783 IDs for LB23 neurons incl. aBN2_1–3 (Supplementary file 16) | 0 (used for mapping) | eLife XML on GitHub; supplementary files on eLife CDN (reachable) | Used to map aBN2 |
| 9 | Okuno et al. 2025, eLife (reviewed preprint) | 10.7554/eLife.107990 | Region-level functional vs structural connectivity | not row-level | — | Extra check only (plan item 4) |

Search terms used so far: "Drosophila CsChrimson activation calcium imaging functional connectivity connectome comparison 2025", "paired recordings Drosophila synaptic strength synapse number electron microscopy antennal lobe", "connectome predicts functional connectivity Drosophila optogenetic perturbation whole brain", "Drosophila taste gustatory second-order neurons functional connectivity Chrimson GCaMP connectome subesophageal zone eLife".

## Round 2 (session 3, 2026-11-26)

348 more candidate papers, all with DOIs checked against PubMed/OpenAlex: `benchmark/candidates_round2.tsv` (priority A/B/C, access tier, what each is expected to give). PDFs Lucas needs to download: `benchmark/download_list_round2.md`. No rows extracted yet. How the search was run: `scripts/literature/README.md`.

## Running count toward 50 usable rows

- Franconville 2018: 46 (both cell types mapped, self-stimulation excluded). Of those, 39 have high confidence on both sides.
- Hampel 2015: 7 usable rows (aBN2 mapped through eLife 108044 Supplementary file 16).
- Shiu & Sterne 2022: 36 rows (35 without the flagged one), pending v630→v783 ID mapping.
- Shiu et al. 2024 (preprint text): 6 rows marked 'check' (JO-CE/JO-F → aBN1; Ir94e and bitter vs 50 mM / 1 M sucrose PER). The Fig. 2 screen of 106 cell types needs the figure itself.
- Total: 121 rows, 85 usable now, 8 waiting on a check.
