# Phase 7 protocol (version 1)

Written and committed 2026-11-28, **before any Phase 7 model was fitted or scored on any benchmark row.** It fills in the numbers marked *(proposed)* in `results/phase7/plan.md` and says what this first version does and does not contain. Nothing here uses the 67 test rows.

## What had been run before this file was committed

- `src/reach.py` → `results/phase7/reach.csv`: wiring-only measures (hops, path counts, direct synapses) and flags taken from each row's method and notes. It reads outcome labels only to count how often rows that test the same cell-type pair agree. No simulation and no model output.
- `scripts/phase7_surrogate_gate.py` → `results/phase7/surrogate_gate.*`: a rate-model surrogate compared with the spiking model's own classes (`results/phase5/baseline_train.csv`, already committed in Phase 5) on the 133 train rows. Outcomes were not used. **The gate failed: 116 of 133 rows agree (87.2%, gate 90%).** The plan says the surrogate and tier 3 are then dropped. I did not adjust the surrogate to pass.
- Timing runs and synthetic checks (`scripts/phase7_checks.py`, `scripts/phase7_loss_test.py`). `phase7_checks.py` simulates 12 train rows at Shiu's weights for 3 trials to confirm `Predictor7` gives exactly Phase 5's per-trial differences; those differences were compared with Phase 5's, not with outcomes.
- Phase 5's train scores (`shiu` 0.829, `fit5` 0.727, `fit5_low` 0.705) were known before this file was written.

## 1. What this version contains

Knobs (`src/weights7.py`, `src/predict7.py`). Every knob equals Shiu's value at its default, and at all defaults the weights are bit-for-bit Shiu's (`scripts/phase7_checks.py`).

| Tier | Knob | Meaning | Bounds | Scale |
|---|---|---|---|---|
| 1 | `global` | all weights × s | 0.6 – 1.25 | log |
| 1 | `ach`, `gaba`, `glu` | connections from acetylcholine, GABA, glutamate neurons × s | 0.5 – 2, 0.25 – 4, 0.25 – 4 | log |
| 1 | `da`, `ser`, `oct` | connections from dopamine, serotonin, octopamine neurons × s (signed: Shiu's model makes nearly all of them excitatory, and the data may flip that) | −1 – 2 | linear |
| 1 | `count_exp` | w ∝ n^a, total \|weight\| unchanged | 0.5 – 1.25 | linear |
| 1 | `weak` | connections of ≤ 2 synapses × s | 0 – 2 | linear |
| 2 | `conf_gamma` | weight × (transmitter confidence)^γ, total \|weight\| unchanged | 0 – 2 | linear |
| 2 | `sign_update` | connections whose Shiu sign disagrees with the presynaptic neuron's current `top_nt` (acetylcholine +, GABA/glutamate −) × (1 − 2m) | 0 – 1 | linear |
| 4 | `f_opto_imaging`, `f_opto_behavior`, `f_taste` | factor on the 150 Hz input rate for rows of that method class (two-input rows: second set only) | 0.25 – 2 | log |

14 knobs. Method classes come from each row's `method` text: taste stimulation → taste; behavior readout without imaging → opto_behavior; everything else → opto_imaging.

**Not in this version:** tier 3 (region/class/type scales; dropped by the failed surrogate gate), spike-frequency adaptation, membrane parameters, whole-brain spontaneous background, readout mapping, gap junctions, receptor identity (no expression data yet), and the Phase 6 rows (no new papers have been extracted). Adaptation and readout mapping are written as plan items but were not built. No tier-by-tier ablation is run: all 14 knobs are fitted together.

## 2. Simulation and scoring rules

Unchanged from `results/phase5/protocol.md` sections 2–4: v783 whole brain, Shiu's Poisson input at 150 Hz on the stimulated neurons (50 Hz = 50 mM and 200 Hz = 1 M for the Shiu 2024 sucrose rows), background drive on the readout neurons (109.8 Hz × 2 mV), readout = mean rate of the readout type, Δ = stimulus − control, paired t-test, +1 if Δ ≥ 2 Hz and p < 0.01, −1 if Δ ≤ −2 Hz and p < 0.01, else 0; score = balanced accuracy. Scoring always uses the whole brain and the 30 scoring trials (seeds 5,000,000 …). The open question about counting −1 predictions on behavior-only rows is **not** settled here; the score below uses the Phase 5 rule.

## 3. Fit

- CMA-ES (`cma` 4.6.0), train rows only, coordinates mapped to [0, 1] within the bounds (log scale where listed). Start at Shiu's values, σ₀ = 0.15, population 10, seed 1, **20 generations** (200 evaluations), Shiu's own point evaluated in generation 1.
- **5 fit trials** per evaluation (seeds 6,000,000 – 6,000,004, never the scoring seeds), on each row's fitting circuit (`results/phase5/fit_circuits.csv`: 4-hop or 5-hop subcircuits that match the whole brain at Shiu's weights). Measured cost: about 15 s per evaluation on 4 cores.
- Loss = smooth loss + prior + runaway penalty.
  - **Smooth loss** (`src/loss7.py`): per row, 1 − P(true class), with P from logistic gates on the 2 Hz size rule and the p < 0.01 evidence rule; as the temperatures go to 0 the loss equals 1 − balanced accuracy (checked in `scripts/phase7_loss_test.py`). Temperatures (T_hz, T_t): **(0.75, 0.5)** for generations 1–10 and **(0.35, 0.25)** for generations 11–20.
  - **Weights:** class-balanced like the score; a paper holds at most **0.5** of a class's total weight (`cap`). Papers are the `group` column (franconville2018, shiu2022, shiu2024, where shiu2024 includes the Fig. 2 screen).
  - **Prior:** λ = **0.01** × the sum of squared distances from Shiu's values (log distance for the four scales and the three stimulus factors, plain distance for the rest). In this loss's units, flipping the dopamine sign (da: 1 → −1) costs 0.04, doubling GABA costs 0.005.
  - **Runaway:** + **10** if any run passes its limit, max(5,000, 1.5 × its active-neuron count at Shiu's weights), the limits file from Phase 5 (`results/phase5/fit_runaway_limits.csv`).
- λ and the cap are fixed here, not chosen by cross-validation (the plan wanted CV to pick them; the compute budget doesn't allow a nested search).
- The fitted model is the best member of stage 2 (generations 11–20) by that stage's loss.

## 4. Cross-validation

- **Folds:** leave one paper out of the fit, **three folds**: franconville2018 (32 train rows), shiu2022 (23), shiu2024 (78, including the Fig. 2 screen as one paper). Hampel 2015 has no train rows. (The plan proposed splitting the screen by cell type; with one setting and this compute budget, whole-paper folds are used.)
- Each fold's fit uses the other two papers' train rows only. The fold's held-out rows are scored with the real rule (whole brain, 30 scoring trials) at the fold's fitted knobs.
- **CV score:** balanced accuracy over all 133 train rows, each predicted by the fold that never saw its paper, plus per-paper numbers. Shiu's weights have no fitted knobs, so their CV prediction for a row is their normal prediction (`results/phase5/baseline_train.csv`).
- **Comparison:** v1 vs Shiu on the same 133 rows: difference in balanced accuracy, with a bootstrap over `split_group` (10,000 resamples, seed 0) and the sign test on rows where the two disagree (`src/score.py` functions).
- **Decision rule, fixed now:** v1 is called an improvement in cross-validation only if the bootstrap interval is above 0 and the sign test gives p < 0.05. Otherwise the result is "no improvement shown in cross-validation". The final fit is made either way (Lucas wants every model tested together), and the cross-validation result is reported next to it.

## 5. The model named for the test, and the test

- Final model `phase7_v1`: the same 20-generation fit on **all 133 train rows**, scored on train (in-sample, whole brain, 30 trials) → `results/phase7/phase7_v1_train.csv`.
- **Test set:** untouched. `src/score.py` is not changed and does not accept `phase7_v1`. Adding it to `TEST_MODELS` needs a dated amendment to this file, committed before any test call, together with Lucas's go-ahead (STATUS.md: every model is tested together, at the end, and only when he says so). Phase 6 rows will need their own frozen split first.

## 6. Order of runs

1. Fold fits and held-out scoring: `v1_fold_franconville2018`, `v1_fold_shiu2022`, `v1_fold_shiu2024`.
2. Final fit and train score: `v1_final`.
3. `src/cv7.py` → `results/phase7/cv_summary.json`.
4. `results/phase7/README.md` reports whatever the result is.

## Amendments

### Amendment 1 (2026-12-07, during the fold-1 fit at generation 19 of 20; metrics list CONFIRMED by Lucas the same day, −1 rule decided below; no test score exists)

**Change:** adds secondary metrics (`src/metrics7.py`), reported next to balanced accuracy for every model on the same rows. Unchanged: the primary score, the readout rule, the fit, and the improvement rule (bootstrap interval above 0 and sign test p < 0.05, on balanced accuracy).

**Why:** balanced accuracy keeps only whether the thresholded call is right. It ignores false calls inside a class, treats +1 vs −1 the same as +1 vs 0, depends on the 2 Hz and p < 0.01 cutoffs, and with 4 held-out −1 rows one row moves it by about 8 points. This was asked for to make the comparison more informative, not because of any result.

**Added:** plain accuracy and per-class recall; macro-F1 and multiclass MCC (a model that calls −1 too often loses here); quadratic weighted kappa (ordinal: +1 vs −1 costs four times +1 vs 0); count of opposite-sign errors; one-vs-rest ROC AUC and their mean, computed from the mean change in Hz so they do not depend on the 2 Hz or p cutoffs; Spearman correlation of the mean change with the true sign; within-paper Spearman correlation of the mean change with the measured effect size (papers with at least 8 sized rows and 3 distinct sizes).

**How they are used:** descriptive. Each gets a value per model and, for model minus Shiu, a 95% interval from resampling split groups (10,000 resamples, seed 0). They are not corrected for multiplicity and none of them can turn "no improvement shown in cross-validation" into an improvement; only the primary rule does that.

**The −1 rule on behavior-only rows (open question, still Lucas's decision):** the Fig. 2 screen rows (72 of the 133 train rows, 106 of 200 overall) record only whether the fly extended its proboscis, so they can show +1 or 0 but not −1. Until he decides, both versions are reported: the primary as it stands (a −1 call on a screen row is a miss) and the alternative (a −1 call on a screen row counts as 0, as `balanced_accuracy_alt_minus1_rule`). The other four behavior-only rows (Ir94e and bitter with sucrose, PER) measure a drop from a baseline, so the alternative does not apply to them. **Decision (Lucas, 2026-12-07, before any fold result was seen): the primary score keeps the Phase 5 rule, so a −1 call on a screen row stays a miss.** He did not want to adopt the version that raises Shiu's score. The alternative is still reported next to it for every model, so a reader can see how much the choice matters. Keeping the rule from Phase 5 is also the pre-existing, unchanged setting, not a switch made after seeing results. On the train rows the alternative changes balanced accuracy by +0.025 for `shiu` (0.829 to 0.854), +0.011 for `fit5` and +0.003 for `fit5_low`.

**What was known when this was written:** the Phase 5 per-row train outputs (`shiu`, `fit5`, `fit5_low`), on which the module was checked (`results/phase7/secondary_metrics_train.csv`, train rows only). No Phase 7 fold result had been seen, and no model has been scored on any test row.

**Test:** `src/metrics7.py` refuses any test-side row. Producing these metrics on the test set means adding them to the test path of `src/score.py` by a further amendment, and the test call itself still needs Lucas's explicit permission.

### Amendment 2 (2026-12-07, during the fold-1 held-out scoring; no test score exists)

**Change:** none to the version 1 plan. This records that the round-2 split is frozen (`benchmark/split_round2.csv`, rule version 2 in `src/split6.py`; 88 usable rows, 61 train / 27 test). Lucas had said to freeze it if I judged it optimal; the version-1 proposal was not (twin rows across papers and one repeat of a Phase 4 test row), so rule version 2 was written and applied before any model saw these rows. Details are in STATUS.md, Session 7.

**Version 1 does not use round-2 rows.** The fits and scores in this protocol are on the 133 Phase 4 train rows. Round-2 train rows (61) may enter a later version only after a protocol for that version is written and committed before fitting. Round-2 test rows (27) are never scored by any model until Lucas gives explicit typed permission, and they would join the one final test of all models together with the Phase 4 test rows. `src/score.py` does not read the round-2 split.

**Known limit:** the round-2 train rows include two calibration rows (sugar GRNs to MN9). Shiu chose W_syn using that relation, so Shiu's calls on them are not independent of the benchmark; any version that trains on round-2 rows must say how those two rows are treated in the score.
