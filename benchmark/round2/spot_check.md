# Spot check, round 2

Ten rows picked at random (pandas `sample`, `random_state=20261216`) from the 88 usable rows of `benchmark/split_round2.csv`. Done 2026-12-16, after the final test. Nothing in the benchmark, the split or any score was changed because of it.

**How it was checked.** Each row's quote, figure panel, stimulus, readout, sign and n were compared with the published paper. Full text came from PubMed Central for six papers and from the PMC article pages for Olsen 2007 and Kazama & Wilson 2008. Inada 2017 is not in PMC and its publisher page could not be reached, so that row was not checked. Figures could not be viewed, so rows whose sign was read from a graph (`FIGURE READ`) were checked against the text and legends only. The FlyWire mapping of each row was checked against annotations v3.2.0 (`cell_type` and `hemibrain_type` of the IDs in `benchmark/round2/experiments_round2.csv`).

No pass/fail rule was written before checking. The first benchmark's rule (0 to 1 wrong: fix and go on; 2 or more: check 10 more rows) is applied below for comparison.

**Result.** 9 of 10 rows checked. No wrong sign, stimulus or readout was found in the text of any of the 9. Three signs come from graphs that were not viewed; the text agrees with all three. One mapping problem was found in 2 of the 10 rows (both Bidaye 2020; same cause, below). Under the first benchmark's rule that counts as 2 wrong, so 10 more rows should be checked.

| # | exp_id | Side | Paper, panel | Activated | Recorded | Benchmark says | Result |
|---|---|---|---|---|---|---|---|
| 1 | Root_2008_Neuron_002 | test | 10.1016/j.neuron.2008.07.003, Fig. 4D-E | Or47b ORNs (ChR2) | VA1lm PNs | +1 | **Text OK, graph not viewed.** Text and legend match the setup (loose patch, input-output vs light intensity, n = 8). Mapping: the paper's VA1lm is the Or47b glomerulus, labeled VA1v in FlyWire (94 ORNs, 13 PNs); the row is already marked medium. |
| 2 | PMCHTML_3A_Jeanne_and_Wilson_2015_Neuron_PMC5488793_001 | test | 10.1016/j.neuron.2015.10.018, Fig. 1B-C, E | DA1 ORNs (ChR2) | DA1 PNs | +1 | **OK.** Quote found word for word; genotype and the 1.7-spike flash match. Minor: the readout set has 15 DA1_lPN and 2 DA1_vPN; the recorded cells were Mz19-positive, so the 2 vPNs may not be the recorded type. |
| 3 | Hong_and_Wilson_2015_Neuron_004 | train | 10.1016/j.neuron.2014.12.040, Fig. 1C-D | DL5 ORNs (E2-hexenal 10^-6) | GABAergic LNs | +1 | **OK.** Legend sentence found; the paper lists E2-hexenal 10^-6 as private for DL5. Readout uses all 147 GABAergic ALLNs for the paper's 50-60 NP3056 LNs (already marked medium). |
| 4 | Bidaye_2020_Neuron_005 | train | 10.1016/j.neuron.2020.07.032, Fig. 3C | LC10 | P9 (DNp09) | 0 | **Text OK, mapping problem.** "LC10 did not activate P9 (Figure 3C)" found. The readout entity matches `hemibrain_type` DNp09, which in FlyWire covers 2 DNp09 and 2 DNp71 neurons. The 2 DNp71 are probably not P9. |
| 5 | Wang_F_2020_Nature_003 | train | 10.1038/s41586-020-2055-9, Fig. 3d-f | SAG | pC1c | 0 | **OK.** Quote found word for word. SAG maps to FlyWire AN_SMP_2 (hemibrain SAG). The same paragraph says SAG makes numerous synapses onto pC1c. |
| 6 | PMCHTML_3A_Olsen_2007_Neuron_PMC2048819_001 | train | 10.1016/j.neuron.2007.03.010, Fig. 8A-C | VA7l ORNs (Orco rescue, antennal nerves cut) | VC4 PN | +1 | **OK.** VC4 PNs depolarized more than VA1v PNs, n = 7. Olsen 2007 leaves the mechanism open; the row's note on electrical coupling comes from Yaksi & Wilson 2010. The model has no gap junctions. |
| 7 | Bidaye_2020_Neuron_F03 | train | 10.1016/j.neuron.2020.07.032, Fig. 3C | LC17 | P9 (DNp09) | 0 | **Text consistent, graph not viewed, mapping problem.** LC17 is not named in the text or legend, only in the Fig. 3C bars. The text says the other tested LC lines did not elicit P9 responses. Same DNp71 problem as row 4. Minor: the row gives n = 5-8 (Fig. 3B legend); the Fig. 3C legend gives n = 3-8. |
| 8 | Inada_2017_Neuron_004 | train | 10.1016/j.neuron.2017.06.039, Fig. 5B-E | APL | a/b Kenyon cells | -1 | **Not checked.** No full text reachable. The PDF is in the local paper folder. |
| 9 | Kazama_and_Wilson_2008_Neuron_003 | train | 10.1016/j.neuron.2008.02.030, Fig. 4A | DL5 ORN (minimal nerve stimulation) | DL5 PN | +1 | **OK.** Fig. 4A compares unitary EPSCs across 4 glomeruli including DL5, n = 9, ANOVA across glomeruli. |
| 10 | Kim_HS_2025_Curr_Biol_007 | train | 10.1016/j.cub.2025.05.051, Fig. 5B-C | DM4 (methyl acetate) | LHN2 (PV5a1) | +1 | **Text OK, graph not viewed.** The paper names LHN2 as PV5a1 and says methyl acetate privately activates DM4; the Fig. 5 legend has LHN2 methyl acetate responses, n = 15 controls. The 10^-6 concentration for methyl acetate was not found in the text (10^-6 is given for ethyl acetate). |

## The P9 mapping problem

Entity `DNp09` in `benchmark/round2/mapping/entities.csv` matches `hemibrain_type` DNp09. In annotations v3.2.0 that is 4 neurons: 2 with `cell_type` DNp09 and 2 with `cell_type` DNp71. The readout is the mean rate of all 4. Four rows use it, all train: Bidaye_2020_Neuron_001, _005, _F02, _F03. Three of them (_005, _F02, _F03) were left out of the v2 fit loss for cost. No test row uses it, so the final test is not affected. The mapping was not changed, because these rows were used in fitting.

Other entities that match on `hemibrain_type` were checked the same way. LHN_PD2a1 covers 4 FlyWire types (CB2842, CB2977, CB3009, CB3205; 10 neurons). That may be fine, since FlyWire types are finer than hemibrain types, but it was not checked against the paper. The rest (LHN_PV5a1, LHN_LHAV1a1, CSD, SAG, OA_VPM4) each map to one FlyWire type.

## Still to do

- Check Inada_2017_Neuron_004 against the PDF.
- View the graphs for rows 1, 7 and 10.
- Decided 2026-12-16: no further random rows will be checked. The P9 problem has one cause and touches no test row.
- Any future use of the round-2 rows should map P9 by `cell_type` DNp09.
