# Benchmark candidate papers (Phase 4, step 1)

Started 2026-11-24. Status of each candidate paper for `benchmark/experiments.csv`. A row only goes into the benchmark with a source DOI and figure, from data or text actually read; nothing from memory.

| # | Paper | DOI | What it measured | Rows (est.) | Data access | Status |
|---|---|---|---|---|---|---|
| 1 | Franconville, Beron & Jayaraman 2018, eLife | 10.7554/eLife.37017 | CsChrimson in one central-complex type, GCaMP6m imaging in another; 70 pairs, 1–30 light pulses; significance vs non-overlapping controls (p<0.01) | 46 with both types mapped (36 overlapping, 10 non-overlapping controls); 5 self-stimulation pairs excluded | Authors' released data on GitHub (romainfr/CX-Functional-Website), reachable; article XML from eLife's GitHub | **Extracted**: `benchmark/sources/franconville2018_pairs.csv`, mapping in `benchmark/mappings/franconville2018_types.csv` |
| 2 | Shiu et al. 2024, Nature (the model paper) | 10.1038/s41586-024-07763-9 | Optogenetic/behavioral tests of model predictions: feeding (MN9/PER), taste interactions, antennal grooming | ~5–15, mostly yes/no | PMC11446845; needs Lucas's approval to open that URL | **Blocked**: waiting for approval to read the paper |
| 3 | Shiu, Sterne et al. 2022, eLife | 10.7554/eLife.79887 | Taste circuit from sugar GRNs to proboscis motor neurons; activation of second-order neurons, imaging/behavior | to check | eLife XML on GitHub | To read. **Risk:** may have informed Shiu 2024's w_syn choice; check Shiu 2024 methods before using as test rows |
| 4 | Hampel et al. 2015, eLife | 10.7554/eLife.08758 | Antennal grooming command circuit; Fig. 6: CsChrimson in JO/aBN/aDN classes, GCaMP6 in putative partners | 8 usable of 9 tested pairs | eLife XML on GitHub | **Extracted**: `benchmark/sources/hampel2015_pairs.csv`. aBN1 = FlyWire SAD093; aBN2, aDN1, aDN2, aJO-C/E still need FlyWire mapping |
| 5 | Tobin, Wilson & Lee 2017, eLife | 10.7554/eLife.24838 | ORN→PN unitary connections in one glomerulus (DM6): paired recordings plus EM synapse counts | few cell-type rows; per-connection strength vs count is useful as a check | eLife XML on GitHub | To read |
| 6 | Dhanasiri et al. 2023, eLife | 10.7554/eLife.84856 | Optogenetic activation of bitter neuron subsets by organ, downstream pathways | to check | eLife XML on GitHub | To read |
| 7 | "An essential experimental control for functional connectivity mapping with optogenetics" (2025) | Dryad 10.5061/dryad.t4b8gtj77 | Methods paper on false positives in Chrimson→GCaMP assays (no-Gal4 control) | likely 0 rows; relevant to how much to trust imaging rows | Dryad (151 GB raw; not needed) | Read for caveats only |
| 8 | Turner, Mann & Clandinin 2021, Current Biology | PMC8519013 | Region-level resting-state functional connectivity vs connectome | not row-level | — | Extra check only (plan item 4) |
| 9 | Okuno et al. 2025, eLife (reviewed preprint) | 10.7554/eLife.107990 | Region-level functional vs structural connectivity | not row-level | — | Extra check only (plan item 4) |

Search terms used so far: "Drosophila CsChrimson activation calcium imaging functional connectivity connectome comparison 2025", "paired recordings Drosophila synaptic strength synapse number electron microscopy antennal lobe", "connectome predicts functional connectivity Drosophila optogenetic perturbation whole brain", "Drosophila taste gustatory second-order neurons functional connectivity Chrimson GCaMP connectome subesophageal zone eLife".

## Running count toward 50 usable rows

- Franconville 2018: 46 (both cell types mapped, self-stimulation excluded). Of those, 39 have high confidence on both sides.
- Hampel 2015: 8 usable pairs, pending FlyWire mapping of aBN2/aDN1/aDN2/aJO-C/E.
- Others: not extracted yet.
