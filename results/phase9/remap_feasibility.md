# Can the 165 unmapped round-2 rows be recovered? (2026-12-12, feasibility only)

Nothing was mapped, simulated or scored. This is a read of `benchmark/round2/mapping/rows_map.csv`, the row tables and the annotation table (`data/neurons.parquet`), by cell names only. Counts are estimates until each row is checked against its paper.

The 165 rows: +1 109, 0 33, -1 23. The 88 usable round-2 rows were +1 57, 0 13, -1 18. Unmapped rows are even more skewed toward "response" than the mapped ones.

| Group | Rows | Verdict | Why |
|---|---|---|---|
| Cohn 2015 (MBON to DAN by compartment) | 12 | **Feasible, medium effort** | MBON and PAM/PPL1 types exist in the annotations; needs the compartment-to-type table from the literature. 8 are +1, 4 are -1. |
| Jacobs 2024 (Mime) | 3 | **Feasible, low effort** | The nickname `mime` is already in the Phase 4 table with root IDs. |
| Li 2025 preprint (peafowl, rattle, marge) | 3 of 7 | **Feasible, low effort** | Same: those nicknames are already in the Phase 4 table. Check that the preprint means the same cells. mlSEZt and GNG.SLP.T1 (3 rows) have no match, and the starvation row has a state the model lacks. |
| Taisz 2023 | 2 | Probably feasible | `pC1a` to `pC1e` exist. "DA1 lvPN" has to be matched to `DA1_lPN` or `DA1_vPN` from the paper. |
| Jeanne & Wilson 2015 | 2 | Probably feasible | `aSP-f` types exist (already used for Kohl 2013). |
| Olsen 2007, Kazama & Wilson 2008 | 3 | Feasible, medium effort | Needs the public list of palp-only glomeruli. |
| Wang F 2020 (oviEN) | 1 | Probably feasible | The annotation calls it `vpoEN`. |
| Oh 2021 (Hugin to DH44) | 1 | Feasible, medium confidence | `Hugin-RG` and `DH44` exist; the Hugin driver also hits VNC cells. |
| Wang K 2014, Liang 2013 (mPN, mlPN, iPN) | 5 | Medium confidence only | Could use PN class by transmitter and tract, as the pooled sets already do. |
| Frank 2015 and 2017 (thermo and hygro PNs) | 7 | Hard | Receptor types (`TRN_*`, `HRN_*`) exist; the PNs need a glomerulus lookup per paper. |
| Yao & Scott 2022 ("sugar-SEL" cells) | 9 | Hard | The paper's own cell names; a serotonergic match is a guess. |
| Single rows (Guo, Okubo, Liu S, Liu Q, Liang 2019, Mabuchi, Fujiwara, Alpert, Harris, Bidaye BPN) | 10 | Low yield | Each needs its own anatomy lookup; several names are not in the annotations. |
| Jeanne 2018 (LHN morphology classes) | 40 | **Not feasible here** | Needs a morphology crosswalk (neuron meshes or the paper's table to hemibrain types). 38 of the 40 are +1. |
| Fisek & Wilson 2014 (Mz671, NP6099 lines) | 11 | Hard | Driver-line LHN populations. |
| Huang 2010, Yaksi 2010 (krasavietz LNs) | 9 | Hard | Driver-line LN populations. |
| Bohra 2018, Pool 2014, Jourjine 2016 | 9 | Hard | Taste interneurons named by driver line. |
| Male-only or P1 circuits (Kohl male, Clowney, Chiu, Jung, Hindmarsh Sten) | 13 | **Not usable** | FlyWire is a female brain. |
| Set aside for good reason (Barber 7, Mauss 4, Liu & Wilson single cells 6, duplicates 4) | 21 | **Not usable** | Same pair with opposite signs by time of day or phase, single unidentified cells, repeats of other rows. |

Estimate: about 25 to 30 rows could come back with a day or two of careful work (the "Feasible" and "Probably feasible" rows: roughly 20 are +1, 2 are 0, 5 are -1). Another 20 to 40 are possible but low-confidence. The rest are unusable for this model.

Limits on what that buys:
- About 27 rows is far too few to detect a difference (see `power.csv`: 50 fresh rows with a model changing 5% of calls has about 0% power). They help as extra training or a small sanity check, not as a significance test.
- Almost none are "no response" rows, which is where Shiu's weights make most of their mistakes (41 of 103 true zeros on training rows).
- Any new mapping has to be made without looking at any model output, go in a new file, and use a new frozen split. The frozen splits (`benchmark/split.csv`, `benchmark/split_round2.csv`) stay as they are.
