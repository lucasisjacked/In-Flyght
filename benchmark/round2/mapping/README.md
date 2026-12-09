# Round-2 mapping to FlyWire v783 (2026-12-07)

Maps the 253 `include = yes` rows of `benchmark/round2/rows_part1.csv` to lists of FlyWire root IDs.
When this mapping was written, nothing had been fitted, split or scored on these rows. The split was frozen the same day (`benchmark/split_round2.csv`), and the 27 test rows were scored once, in the final test (`results/phase7/final_test/`).

- `entities.csv`: one line per named group of neurons and how it is found in `data/neurons.parquet` (a regular expression on one annotation column, or an ID list reused from a Phase 4 row).
- `rows_map.csv`: one line per row: which entity is the stimulus, which is the readout, and why a row is not usable.
- `src/map_round2.py` resolves both and writes `benchmark/round2/experiments_round2.csv` in the Phase 4 column layout (plus `stim_n`, `readout_n`, `effect_size`, `mapping_note`). Rerun it after any edit: `python3 src/map_round2.py`.
- `python3 src/map_round2.py --probe cell_type 'LC1[0-9].*'` counts matches in the annotation table.

## Result

88 of 253 rows are usable (52 high, 36 medium; +1: 57, 0: 13, -1: 18; 32 papers). 165 are not: 26 set aside on purpose, with the reason written in `rows_map.csv` (Barber 7, Liu & Wilson 6, Mauss 2014 4, Kohl 3, Inada 3, Sayin 1, Wang 1, Kazama 1), and 139 left unmapped by default because the stimulus or readout could not be matched to an annotated type (Jeanne 2018 alone is 40).

Confidence follows Phase 4: **high** = the paper's cell type is one annotated type (or the ORNs / PNs of one glomerulus); **medium** = a class or lineage that contains the paper's cells plus others, or a type that had to be assumed.

## Judgment calls (check these first)

1. **Pooled sets.** Rows with "GABAergic LNs", "PNs" or "ORNs" as a population use every annotated neuron of that class and transmitter (`ALLN_gaba` 147, `ALPN_ach` 474, `ORN_ALL` 2,279). The paper's driver labels a subset. All are medium.
2. **Root 2008 row 002:** the paper's glomerulus VA1lm is taken as annotation VA1v (Or47b). Capped at medium.
3. **E49 = MN9 (checked).** Gordon & Scott 2009 row 001 and Harris 2015 row 001 (sugar GRNs to the E49 motor neuron) map E49 to FlyWire `CB0701` (MN9). Neither paper says MN9, but `data/benchmark_sources/fbbt.obo` lists "E49 motor neuron" (FlyBase FBrf0206709) and "proboscis motor neuron mn9" as exact synonyms of the term whose synonym is CB0701 (checked 2026-12-07). High. These are the sugar-GRN-to-MN9 rows that Phase 4 lacked (Shiu calibrated W_syn on that relation), so they are flagged `calibration = True` and are train-only.
4. **Mz19 PNs** (Coates 2017) are taken as DA1, VA1d and DC3 PNs. The paper does not say which glomeruli. Medium.
5. **Ring neurons** R2, R4d, R5 are taken as ER2, ER4d, ER5. LC10 (Bidaye 2020 row 005) uses all LC10a-f. LPi3-4 (Mauss 2015) is LPi03 + LPi04. Medium.
6. **Taste stimuli** reuse Shiu's own GRN sets from Phase 4 (sugar 21, bitter 21, water 18; labellar). Yao & Scott row 016 stimulates proboscis and legs; the leg GRNs are not in the set.
7. **Giant fiber** is `DNp01` (the annotation's hemibrain_type there reads "Giant Fiber").

## Why rows are not usable

- **Jeanne 2018 (40 rows):** the readouts are lateral horn neurons named by the paper's own morphology classes (ML7, V2, L1, ...). The repo has no crosswalk to FlyWire types. Needs the paper's morphology-to-hemibrain table or a morphological match.
- **Driver-line populations without a type name** (Mz671 and NP6099 LHNs, krasavietz LNs, Mz699 PNs, SEZ-205 / SEZ-569 split lines, DSOG1, ISNs, bGLN, Mime, GNG.SLP.T1 and similar): no way to pick the neurons.
- **Male-only circuits and animals:** FlyWire is a female brain. Kohl 2013 male rows (001, 004, 005) are set aside; its two female rows are kept. P1, MAP, vAB3 and Taisz/Clowney cVA circuits are not mapped.
- **Same pair, different sign by condition:** Barber 2021 (morning vs evening, all 7 rows) and Mauss 2014 (T4/T5 to LPTCs, all 4 rows; R03 and R04 are the same pair with opposite signs). The model has no clock state or response phase. Rows set aside rather than guessed.
- **Duplicates of another row:** Inada 2017 R01-R03 (second read of rows 004-006), Sayin 2019 row 002 (same pair, odor present).
- **Needs a list that isn't in the repo:** Kazama & Wilson R03 and Olsen R01/R03 need the palp-only glomeruli; Cohn 2015 needs the DAN-to-compartment table; Frank 2015/2017 readouts are thermosensory PNs not annotated by that name; Wang 2020 row 008 (oviEN) is not matched to the annotation's vpoEN.
- Single-neuron paired recordings (Liu & Wilson 005-010).

To add a mapping: add an entity line if needed, change the row's `stim_entity`, `readout_entity` and `usable` in `rows_map.csv`, rerun the script. The script refuses rows that are not `include = yes` and marks a row unusable if either set is empty or the two sets overlap.
