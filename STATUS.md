# STATUS

Notes on where the project stands.

Last updated: 2026-12-02 (session 6: v1 chain resumed; waiting on the new training rows)

## Session 6 (2026-12-02): resumed the v1 chain, waiting on the new rows

- Branch `loving-euler-tsk439`. Lucas asked for the Phase 7 model to be as good as possible once the new training rows are ready. Those rows are not in the repo yet (`benchmark/round2_rows.csv` still has 18 rows, from the first pass).
- Container was fresh: needed `pip install -r requirements.txt` (pyarrow was missing, so `get_data.sh` failed the first time) and `bash scripts/get_data.sh`.
- Resumed `bash scripts/phase7_run_chain.sh` (v1 fold 1 was at generation 14 of 20; about 250 s per generation on 4 cores; the whole chain is roughly 4 more hours). v1 stays the pre-registered baseline from `results/phase7/protocol.md`.
- **New rows (2026-12-02):** `benchmark/round2/rows_part1.csv` on `round2-extraction-session6` (749 rows: 253 `yes`, 415 `check`, 81 `no`; no FlyWire IDs yet). `yes` has 166 +1 / 46 0 / 41 −1 from 60 papers. Of the 415 `check` rows, about 62 are silencing or loss-of-function and 69 are state, plasticity, pharmacology or mixed stimuli (the simulator can't run either), 102 have a broad or unnamed driver or readout, 65 are Jeanne 2018 zeros, 52 are +1 single-cell recordings, 24 have no sign. Only 59 are −1 and most of those are silencing. Recommendation sent to Lucas: map the 253 `yes` rows only, revisit `check` after. Then freeze a split for them, write the v2 protocol, then fit.
- **Split script for the new rows:** `src/split6.py` (same rule as Phase 4: labels only, paper-grouped, 30% test, 25-40% per class). Dry run on the 253 `yes` rows before mapping (seed 2): train 29 / 34 / 117 and test 12 / 12 / 49 for −1 / 0 / +1; 60 papers, 19 with test rows. The real split is frozen only after mapping (`--freeze` writes `benchmark/split_round2.csv`); numbers will shrink with unmapped rows.
- Nothing in the model was changed this session. Any v2 change (more knobs, adaptation, bigger fits) needs a new protocol file committed before it is fitted, and a frozen split for the new rows first.

## Session 5 (2026-11-28): Phase 7 version 1

- **Branch:** `beautiful-ptolemy-8wvyda`, which includes everything from `blissful-meitner-wywof6` (Phase 5 and the Phase 7 plan). GitHub says the repo moved to `lucasisjacked/In-Flyght`; the old URL still redirects, the remote was not changed.
- **Protocol first:** `results/phase7/protocol.md` was committed (99f9411) before any Phase 7 fit or score. It lists what had been run before it (reach analysis, surrogate gate, timing, synthetic tests) and fixes every number.
- **Reach analysis** (`src/reach.py`, `results/phase7/reach.csv`): every one of the 200 usable rows has its readout within 3 connections of the stimulated neurons (1 hop: 78, 2: 111, 3: 11). 122 rows have no direct connection (86 train, 36 test). 110 of 200 are behavior-only rows, 35 are in food-deprived flies. Only 2 duplicate cell-type pairs exist across papers, and one of them disagrees (Ir94e + sugar → MN9, −1 vs 0).
- **Surrogate gate failed:** the rate model agreed with the spiking model on 116 of 133 train rows (87.2%; gate 90%), so by the plan tier 3 (hundreds of region/class/type scales) is dropped. Not tuned to pass.
- **Built:** `src/weights7.py` (11 weight knobs; defaults give Shiu's weights bit for bit), `src/loss7.py` (smooth loss equal to 1 − balanced accuracy when sharpened, class- and paper-balanced), `src/predict7.py` (adds a stimulus-rate factor per method class), `src/fit7.py`, `src/cv7.py`, `scripts/phase7_run_chain.sh`. Checks: `scripts/phase7_checks.py`, `scripts/phase7_loss_test.py`.
- **Not built:** spike-frequency adaptation, membrane parameters, whole-brain background, readout mapping, gap junctions, receptor identity, any Phase 6 row. No tier ablation.
- **Runs:** `bash scripts/phase7_run_chain.sh` fits three leave-one-paper-out folds, writes `results/phase7/cv_summary.json`, then fits `v1_final` on all 133 train rows. It resumes from `results/phase7/fit_state/` and commits after each step. Test set untouched; `src/score.py` does not accept `phase7_v1`.
- **PDFs:** `FlightCheck_papers` is listed in Remote Control but his computer doesn't serve it to cloud sessions (`not_available`). Google Drive works instead: PDFs there are readable from a cloud session (`read_file_content` returns the text and figure legends, not the figure images).
- **Round 2 first pass (21 papers, 4 helpers), then stopped:** Lucas said another session will extract all the rows, so extraction here was stopped. Output: `benchmark/round2_rows.csv` (18 verified benchmark rows from Dolan 2018, Guo 2018, Kohl 2013, Sayin 2019, Sun 2022; 19 lines with the header), `round2_rows_review.csv` (1 held-back row: a Guo 2018 zero inferred from "only X responded"), `round2_params.csv` (82 parameter rows), `round2_rejected.csv` (51 entries). Rules: `benchmark/round2/EXTRACTION_SPEC.md`; checker: `src/round2_verify.py` (confirms each evidence quote is in the saved paper text; it can't confirm the sign or cell types). 18 parameter rows (Cao 2008, Joesch 2008, Schnell 2017) come from text a helper re-typed, so their quote check isn't independent. None of these rows are mapped to v783 or split; they are not part of any Phase 5 or Phase 7 train or test set.
- **Drive contents:** of 247 PDFs synced at the time, only about 21 were fly-circuit papers; the rest were unrelated Cell Press articles. `benchmark/drive_inventory*.csv` (local, git-ignored) lists them. 495 more files were still uploading. The `PIIS0896627321002828` file (Turner-Evans 2021) is only a correction notice, so the real paper was not in Drive yet.

## Session 4 (2026-11-27)

- Lucas decided not to test any model yet: not `shiu`, not `fit5` (global bound 0.75), not `fit5_low` (bound 0.6), not the Phase 7 model. He will train all of them first and test them all at the same time. **Run no `--test` call until he says so.**
- This branch (`blissful-meitner-wywof6`) merges PR #3 (Phase 5) with main (PR #4, round 2 search).
- `fit5_low` finished: 25 generations, fit loss 1.401 → 1.351, fitted global 0.633 (not at its 0.6 bound), GABA 1.00, glutamate 0.88, count exponent 0.85, weak 0.96 (`results/phase5/fit_result_low.json`). **Train balanced accuracy 0.705** (+1 22/29, 0 71/94, −1 6/10; `results/phase5/fit5_low_train.csv`), below `fit5` (0.727) and Shiu (0.829). By count it's right on the most train rows of the three (99 vs 97 vs 96 of 133), but it loses a 4th −1 row (shiu2024_006, on top of franconville2018_058, shiu2024_003, shiu2024_004 that `fit5` already lost). Same pattern as `fit5`: a quieter brain trades inhibition rows for 0 rows. Test set not touched.
- **Phase 7 plan written** at Lucas's request ("as close to the ceiling as possible"): `results/phase7/plan.md`. In short: measure what's out of reach first; knobs in tiers, each kept only if leave-one-paper-out cross-validation says it helps (transmitter scales with signed knobs for dopamine, serotonin and octopamine, which Shiu's model makes excitatory; transmitter-confidence discount; receptor identity if Phase 6 finds expression data; pooled pathway scales; stimulus strength per method; adaptation); a smooth loss that equals 1 − balanced accuracy in the limit, class- and paper-balanced; a surrogate rate model to fit many knobs, gated against the spiking model; top candidates rescored on the whole brain before picking; optional ensemble. Numbers marked *(proposed)* there get fixed in `results/phase7/protocol.md` before any Phase 7 score.
- the search brief updated for Phase 7: asks for effect sizes and stimulation details, puts −1 rows first, and fixes the nonexistent "Dhanasiri et al. 2023" (it's Deere et al. 2023).
- Lucas's question this session: `fit5` was right on more train rows than Shiu's weights (97 vs 96 of 133) but scored lower, because balanced accuracy weights each −1 row about 9× a 0 row and `fit5` lost 3 of them.

## Benchmark round 2 literature search (2026-11-26, a separate session also called session 3, PR #4)

Lucas asked for every usable source for more benchmark rows (search brief: activate a named neuron type, record another named brain neuron type, sign +1/0/−1) and for model-parameter measurements (synaptic strength, membrane properties, transmitter/receptor identity, gap junctions, opto drive, large activity datasets), plus a list of PDFs he must download.

- **348 candidate papers** in `benchmark/candidates_round2.tsv` (A 95, B 185, C 68 by priority; 252 benchmark-only, 64 parameters-only, 32 both). DOIs checked: first author and year match OpenAlex for all 348.
- **0 rows extracted.** Nothing has been read figure-by-figure yet.
- Access: 170 I can get myself with figures (115 publisher PDFs + 55 PMC PDFs via NIH's AWS bucket `pmc-oa-opendata`); 132 text-only on PMC; 35 not reachable from here but free for Lucas; 11 paywalled. Download list for Lucas: `benchmark/download_list_round2.md`.
- Workspace reach found this session: eLife CDN PDFs (including reviewed preprints, `-v1.pdf`), PLOS, Frontiers, EMBO, open-access nature.com PDFs, Europe PMC REST, NCBI E-utilities, OpenAlex, `pmc-oa-opendata.s3.amazonaws.com`. Blocked: Cell Press, J Neurosci, J Neurophysiol, PNAS, Science/Sci Adv, OUP (Genetics), Wiley, bioRxiv PDFs (HTTP 429), and the PMC website (reCAPTCHA; not bypassed).
- The "Dhanasiri et al. 2023" paper in the search brief doesn't exist; its DOI 10.7554/eLife.84856 is Deere et al. 2023 (fixed in `benchmark/candidates.md`).

**Decision needed from Lucas before any new row is used:** the split was frozen this morning. Options: (a) keep `benchmark/split.csv` as is and make all round-2 rows a second held-out test set (papers never seen in fitting); (b) re-freeze one combined split before any fitting (allowed, since nothing has been scored yet), replacing the current file. Don't fit or score anything on round-2 rows until he picks.

Next for round 2: read the SELF/SELF_PMC_PDF papers (A first), extract rows into `benchmark/sources/<paper>_rows.csv` with figure panels, map cell types to v783, then the PDFs Lucas attaches.

## Where things stand

- **Phase 0 (setup): done.**
- **Phase 1 (reproduce Shiu): done.** 7 experiments on v630 and v783; `results/phase1/README.md`.
- **Phase 2 (fast simulator): done.** Matches Brian2 on all 7 (r ≥ 0.9995); subcircuits within target at 3–4 hops; `results/phase2/README.md`.
- **Phase 3 (sensitivity): done.** 8 sweeps × 6 experiments, robustness tests, ranked influential connections, one-page summary; `results/phase3/README.md`.
- **Phase 4 (benchmark): done.** 229 rows, 200 usable (+1: 47, 0: 139, −1: 14). Spot check done (`benchmark/spot_check.md`). **Split frozen 2026-11-26** (`benchmark/split.csv`, seed 2): 133 train (29 / 94 / 10 for +1 / 0 / −1), 67 test (18 / 45 / 4). (Earlier notes said 132 / 68; that was a typo. The per-class counts and the file were always 133 / 67.)
- **Phase 5 (five global weight corrections): train side done, not tested.** Protocol committed before any score (`results/phase5/protocol.md`, e0566ac), with amendments 1–3. Shiu's weights on train: balanced accuracy **0.829** (+1 24/29, 0 62/94, −1 10/10). `fit5` (CMA-ES, 40 generations, train rows, 4-hop subcircuits): fit loss 1.84 → 1.40, but balanced accuracy on train **0.727** (+1 22/29, 0 68/94, −1 7/10). Fitted: global 0.751 (at its lower bound), GABA 1.13, glutamate 0.91, count exponent 0.80, weak 0.93. The loss rewards smaller misses; the score counts classes, and turning the network down flipped 3 of 10 inhibition rows to 0. `fit5_low` (global down to 0.6, warm start from fit5, amendment 2), finished in session 4: fit loss 1.351, train balanced accuracy **0.705** (+1 22/29, 0 71/94, −1 6/10); fitted global 0.633, GABA 1.00, glutamate 0.88, count exponent 0.85, weak 0.96. **The shiu test call was stopped by hand before it produced a score** (score_log status `crashed_before_score`). Lucas chose to keep the 67 test rows unseen for the next model. No test score exists for any model.
- **Phase 6 (more benchmark data): not started.** Lucas runs the search in a separate session from the search brief.
- **Phase 7 (model v2): planned, not started.** Plan: `results/phase7/plan.md` (session 4). Ends with one test of every model at once.
- **Phase 8 (write-up, walkthrough, Colab): not started.** Lucas writes the write-up himself.

Full plan for Phases 6–8: the plan doc (artifact "Fly Brain Synaptic Strength Project: Full Plan and Instructions"), the README phase table, and for Phase 7 in detail `results/phase7/plan.md`. Draft PR: lucasisjacked/FlightCheck#5 (includes all of #3).

### Test set: rules still in force

- The 67 test rows have never been scored. Keep it that way until a final Phase 7 model is fixed by cross-validation and named in a committed protocol. Then test every model at once (Lucas, 2026-11-27): `shiu`, `fit5`, `fit5_low`, `phase7`. Primary comparison `phase7` vs `shiu`; the others secondary, Holm-corrected (`results/phase7/plan.md`, section 7).
- `src/score.py --test` allows one call per model id (`shiu`, `fit5`, `fit5_low`); a call that never produced a score can be retried. Phase 7 models need their ids added to `TEST_MODELS` through a protocol amendment. Phase 5's protocol allows at most two fitted models on test; testing three needs that amendment to say why.
- New Phase 6 rows get their own frozen split before any model touches them.

**Repo location:** GitHub `lucasisjacked/FlightCheck` (moved and renamed from `pkqv8s4w6w-cmyk/RankedLife`). **Private** as of 2026-11-26 (checked through the GitHub search API). PR #1 (the old Ranked Life app) is closed; its branch `ranked-life-gamification-akdmfg` still exists and only Lucas can delete it (the proxy blocks branch deletes).


## Session start checklist

```bash
git clone https://github.com/lucasisjacked/FlightCheck.git && cd FlightCheck
pip install --break-system-packages -r requirements.txt
bash scripts/get_data.sh     # ~1 min: Shiu repo, FlyWire annotations, benchmark sources, neuron table
nproc; free -h               # session 1: 2 cores, 7.8 GB; session 2: 4 cores, 15 GB; no GPU
```

All simulation outputs are committed (`results/spikes/` for Brian2, `results/phase2/`, `results/phase3/sweeps/`). Every runner skips work already saved.

## Phase 5 notes

- Background drive: 109.8 Hz × 2 mV on every readout neuron gives an isolated neuron 10 Hz (`results/phase5/background_calibration.json`). All Phase 5 inputs are pre-generated per neuron from the trial seed (`Drive` in `src/sim_fast.py`); the default path still gives Phase 2's rates bit for bit (`scripts/phase5_sim_check.py`).
- Timing on 4 cores: whole-brain train evaluation at 10 trials ~520 s; on 4-hop subcircuits ~35 s. 132 of 133 train rows match the whole brain at L4, the last at L5 (`fit_circuits.csv`).
- Five train runs have 8,400–9,400 active neurons on the whole brain at Shiu's weights (E-PG → PFNd, E-PG → GB-Eo, gallinule, peahen, peacock), hence amendment 1. On subcircuits every run stays under 5,000.
- Shiu's model calls 29 rows −1 for 10 real −1 rows; 7 false −1s are Fig. 2 screen rows, where behavior can't show inhibition (open question for Lucas: score −1 as a match for 0 on behavior-only rows? only by amendment, before any test score).
- 10.2 M of the 15.1 M connections have ≤ 2 synapses.

## Phase 1 notes

- Simulator wrapper `src/sim_brian.py`: builds Shiu's network once per chunk, store/restore between trials, seeded trials, 10-trial chunks. Two workers at once run out of memory; run serially (~3.5 GB per v783 run).
- Shiu's `results/example/sugarR.parquet` is a 200 Hz run, not 150 Hz (`results/phase1/v630_check.md`).
- 5 v630 IDs mapped to v783 by wiring similarity (`results/phase1/id_map_v630_to_v783.csv`).

## Phase 2 notes

- **Brian2 discards synaptic input to a refractory neuron** (and in the step it spikes) because Shiu's equations mark g "(unless refractory)". The fast simulator copies this; `scripts/phase2_two_neuron_test.py` shows identical spike steps.
- Fast simulator: 0.3–2.6 s per whole-brain trial; network cached at `data/cache/net_<version>.npz` (git-ignored, rebuilt automatically).

## Phase 3 notes

- Runaway activity at 1.25–1.5× global weight; MN9 silent at 0.5×. Robust: sugar → MN9, Ir94e lowers MN9, JO-CE → aBN1. Fragile: water → MN9, bitter suppression (needs glutamate and GABA inhibition), JO-F not driving aBN1 (needs weak connections).
- Any sublinear or saturating synapse-count rule (normalized at 1 synapse) silences feeding; fit count rule and global scale together in Phase 5.

## Phase 4 notes

- Sources: Franconville 2018 (46 usable; authors' released data + FBbt mapping), Shiu & Sterne 2022 (35 usable), Hampel 2015 (7 usable; aBN2 IDs from eLife 108044 Supplementary file 16), Shiu et al. 2024 (112 usable: 6 rows from Fig. 3d,e and 5h, plus 106 from the Fig. 2 screen).
- Calibration: the published Shiu 2024 Methods say "We chose W_syn such that activation of sugar GRNs at 100 Hz resulted in roughly 80% of maximal MN9 firing." Sugar GRN → MN9 rows would be calibration rows (train only); there are none.
- Shiu 2024 published paper read on PMC (PMC11446845). PMC's supplementary-file link returns a reCAPTCHA page to scripts; the same xlsx downloads from Springer (URL in `scripts/get_data.sh`). Supplementary Table 3 = Fig. 2 screen (only experimental columns copied, `src/benchmark_shiu2024_screen.py`); Table 9A = PER counts behind Fig. 3d,e.
- Screen outcome rule is the paper's: any extension (fraction > 0 of 10 flies) → +1. That gives 14 of 106, matching the text's "10 of 11" + 4. Screen stimulus IDs come from Shiu's `sez_neurons.pickle`. 64 of its v630 IDs aren't in v783 and were mapped by wiring similarity (`benchmark/mappings/id_map_v630_to_v783_benchmark.csv`, median cosine 0.999, minimum 0.884).
- Split rule changes made before freezing (see `src/split.py` docstring): screen rows grouped one per cell type, other Shiu 2024 rows grouped by figure; per-class test share capped at 40% (seed 0 had put 10 of 14 −1 rows in test).
- Hampel 2015 is a single split group and landed entirely in test (7 rows).
- Lucas uploaded the eLife PDFs in session 2 (not committed). To get them again: https://cdn.elifesciences.org/articles/79887/elife-79887-figures-v3.pdf (Shiu & Sterne 2022), https://cdn.elifesciences.org/articles/08758/elife-08758-figures-v2.pdf (Hampel 2015), https://cdn.elifesciences.org/articles/37017/elife-37017-figures-v2.pdf (Franconville 2018); drop `-figures` for the article PDF.

## Numbers that matter

- v783 model: 138,639 neurons, 15,091,983 connections. v630: 127,400 neurons.
- Shiu's signs vs current annotations' top_nt: 95.4% agree.
- Only 11 of Shiu's 21 "sugar" neurons are sugar types under the 2026 retyping (annotations v3.2.0).
- MN9 = FlyWire `CB0701`; aBN1 = `SAD093`; aBN2 = CB1740, CB3129, CB1779 (one neuron each).

## Waiting on Lucas

- **Pick split option (a) or (b) for round-2 rows** (see Session 3 above). Probably settled already: (b) is no longer possible, because `shiu` and `fit5` have train scores now, and the later Phase 5 notes give Phase 6 rows their own frozen train/test split. Lucas wants to train Phase 7 on the new papers, so all-test (a) doesn't fit either. Confirm with Lucas: own split for Phase 6 rows.
- **Download the round-2 PDFs** in `benchmark/download_list_round2.md` (Group 1 and 3A first).

- **Delete the old `ranked-life-gamification-akdmfg` branch** (GitHub → Branches → trash icon). PR #1 is already closed. Backup was sent to him.
- Run the Phase 6 literature search in a separate session with the search brief, then bring the results back.
- Decide how behavior-only rows (the Fig. 2 screen) score a −1 prediction (see Phase 5 notes). Must be settled before any test score, since it changes every model's score.
- Merge PR #5 (this branch) so new sessions start from it; it contains all of #3's commits, so #3 can be closed. (PR #2 and #4 are merged.)
