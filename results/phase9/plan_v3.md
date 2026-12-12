# Phase 9, v3: the plan (written 2026-12-12, about 4:35 PM CST, before any label-dependent analysis)

Permission: `v3_permission.json` (Lucas, typed). This plan is committed first. Anything below that the data later contradicts is reported, not rewritten.

## 1. Goal, and what is honest to promise

Build the strongest model the training rows can support, then test it once. "Perfect" is not available: the benchmark has 193 usable training rows from a few dominant sources, the held-out rows have already been used five times, and every weight-knob model so far (fit5, fit5_low, v1, v2) changed about 5% of Shiu's calls and lost in cross-validation. My honest estimate that v3 beats Shiu by the project's own rule on the held-out rows is under 5%. The plan is built to give that small chance every fair opportunity and to give a true answer if it fails.

## 2. What the training rows already say (all from train rows, descriptive)

1. Weight knobs barely move calls. v2's fit lowered a smooth loss without changing calls.
2. Shiu's mistakes are mostly false positives: 41 of 103 true "no response" rows get an effect. Round-2 "no response" rows: Shiu gets none right (recall 0.0 on 9).
3. Those round-2 zeros are not about weight sizes. One is a label problem (Root 2008 row 005: the 0 is "a GABA-B blocker did not change the PN response", while the ORNs do drive those PNs). Three are Wang 2020 SAG to pC1c/d/e, where the paper says there are few or no direct inputs and the model reaches them by long indirect paths. Two are LC to P9 (long paths). One is a female aSP-f row near the cutoff (2.9 Hz).
4. A refit cutoff, a second-stage classifier and wiring features all lose to the default rule in grouped cross-validation (`train_only_checks.json`, `structural_check.json`). A pure size cutoff cannot separate false positives from true effects, and for Franconville's central complex the strongest predicted inhibitions are the wrong ones.
5. The model averages the response of all readout neurons, but papers record a defined cell or ROI. The simulator keeps per-neuron counts and throws them away. No earlier model used them.

So v3 is aimed at two things the weight knobs cannot reach: **how the response is read out** and **how far indirect paths are trusted**.

## 3. The model: Shiu's weights, plus two small, interpretable parts

v3 keeps Shiu's raw weights (no weight knobs; five fits showed they do nothing useful) and adds:

**R, readout statistic.** The set response `Delta` for a row is a statistic of the per-neuron changes `d_i` (mean over trials of stimulus minus control, per readout neuron). Candidates: mean (Shiu's rule), 10% trimmed mean, 25% trimmed mean, median, and a responder-fraction rule (call +1 if at least a fraction `phi` of readout neurons have `d_i >= tau` and more of them rise than fall; -1 symmetric; else 0; `tau` in {1, 2, 5} Hz, `phi` in {0.1, 0.25, 0.5, 0.75}). For the Hz statistics the call rule is Shiu's (|Delta| at least `c` Hz, c in {2, 3, 5}, and p < 0.01 on the per-trial paired differences of that statistic).

**P, path-order response (parameter `rho`).** Run the row on nested path circuits at Shiu's weights: L1, L2, L3 (neurons on stimulus-to-readout paths of at most 1, 2, 3 connections, `src/circuits.py`) and the whole brain W. Let `Delta_L` be the R-statistic on each. Components `c1 = Delta_L1`, `c2 = Delta_L2 - Delta_L1`, `c3 = Delta_L3 - Delta_L2`, `c4 = Delta_W - Delta_L3`. The path-order response is `c1 + rho*c2 + rho^2*c3 + rho^3*c4`, with `rho` in {0, 0.25, 0.5, 0.75, 1.0, 1.25}. `rho = 1` is Shiu's whole-brain response exactly. `rho < 1` trusts indirect paths less (the pC1d/e and LC to P9 pattern); `rho > 1` trusts them more.

Why this and not more knobs: two to three parameters in a small grid, each with a physical reading, chosen by nested cross-validation. More freedom than that cannot be told apart from noise on 193 rows.

Candidate families (all compared with the default on identical rows): F0 default; F1 R only; F2 P only (mean statistic); F3 R x P (Hz statistics only). About 100 configurations.

## 4. Measurements (Shiu's weights, train rows, no labels used)

- `src/baseline9.py`: whole brain, every readout neuron's counts, 5 fit trials (`FIT_SEEDS`), 194 rows. Running when this plan was written.
- The same for circuits L1, L2, L3 (`--circuit`), written before the gates are run.
Fit seeds only; the scoring seeds are kept for the one final scoring.

## 5. Selection protocol (train rows only, fixed now)

- Evaluation rows: the 194 train rows minus **Root_2008_Neuron_005** (label problem above). Every gate is computed with and without that row; a candidate must pass both ways, so the choice does not depend on my judgment about that row.
- Cross-validation: 3 folds over split groups, 200 random fold draws. Nested: within each draw, the configuration is chosen on the two training folds (best balanced accuracy, ties to the simpler / closer to Shiu) and applied to the held-out fold. Pooled balanced accuracy over the held-out folds is the draw's score; the default (F0) is scored on the same rows. The default rule is applied to the same 5-trial data (its balanced accuracy there is reported next to the 30-trial 0.775).
- **Adoption gates, all required** (for the best family, nested estimate):
  1. mean CV balanced accuracy is at least 0.03 above the default;
  2. at least 90% of the 200 draws beat the default;
  3. the gain stays positive when each of franconville2018, shiu2024 and shiu2022 is dropped in turn (the gain must not come from one source);
  4. no class loses more than 0.10 recall against the default;
  5. the same holds with Root_2008_Neuron_005 included.
- The chosen configuration is then re-picked on all 193 rows (same rule) and written to `results/phase9/v3_spec.json`.
- If no family passes all five gates, **v3 is Shiu's rule**: nothing is scored on test rows and the result is reported as "no model in this family improves on Shiu on training rows".

## 6. The one test (only if a family passes, after `v3_spec.json` is committed)

- `src/test_v3.py` (to be written and committed first) runs the 94 held-out rows at Shiu's weights with per-neuron counts on whole brain, L1, L2, L3, scoring seeds (30 trials). It refuses to run unless this plan, the permission file and `v3_spec.json` are committed unchanged. It also recomputes Shiu's default calls from the same runs and checks them against the saved `shiu_test.csv`; a mismatch is reported.
- Primary: v3 vs Shiu, all 94 rows, the project's rule (95% interval of the balanced-accuracy difference over split groups above 0 AND exact sign test p < 0.05). Descriptive: each test set alone; the class-balanced size-aware score of `protocol_reanalysis.md`; the ablations "Shiu with v3's readout only" and "Shiu with v3's path order only", so any gain is attributed.
- Multiplicity and reuse, stated up front: these rows have scored five models and their aggregate results are known. v3 is a sixth use. Both the unadjusted p and p x 2 (v2 and v3 as the two candidates) are reported. The decision rule itself does not change.
- Test information already seen before this plan: aggregate scores and per-class means of the five earlier models; no per-row test output was used in any design choice here, and none will be opened before `v3_spec.json` is committed.

## 7. Compute and checkpoints

Everything resumes from saved partial files and is pushed to the PR branch as it finishes. Gate analysis needs no simulation. The one scoring run is roughly an hour.

## 8. What would change the plan

Only a failure that is mine (a crash, a bug): fixed and recorded as a dated deviation in this file. A gate failing is not a reason to change a gate.

## 9. Amendment of 2026-12-12 (about 4:05 PM CST): the gate reference is measured at 30 trials

Written before any number from the re-measurement exists, and before any test row is touched. This is a deviation of mine from sections 4 and 5, recorded as section 8 requires.

**What happened.** The first gate run (5 fit-seed trials, as section 4 said) finished on 2026-12-12. By the letter of section 5, three families passed all five gates (F1, F2 and "all"; the F1 candidate would have been the responder-fraction rule with tau 2 Hz, phi 0.25). I did not write that candidate into `v3_spec.json`. The first run's outputs are kept as `gate_results_5trial.json`, `gate_table_5trial.csv` and `v3_spec_5trial_superseded.json` (marked superseded).

**Why I do not accept that pass.** On 5 trials, Shiu's own rule (2 Hz and p < 0.01) is a different, noisier rule than on 30 trials: it reproduces the saved 30-trial Shiu calls on only 92.3% of train rows and scores balanced accuracy 0.686 on all 194 rows (0.688 without the Root row), against 0.775 (0.777) for the real Shiu rule on its 30 trials. The "gain" of 0.056 to 0.063 was a gain over that weakened copy. The nested-CV balanced accuracy of the passing families is about 0.744, which is below the real Shiu's 0.777. A pass of that kind does not show that v3 beats Shiu. Section 4 said the 5-trial default would be reported next to 0.775, but I set no gate on that difference. That is a flaw in my plan, found after I saw the gate output.

**What changes.** Only the measurement. The 194 train rows are re-measured on the 30 scoring seeds (`SCORE_SEEDS`, the same seeds the saved Shiu baseline used), whole brain and circuits L1, L2, L3, with `src/baseline9.py --trials 30` (files tagged `_T30`). A two-row smoke test reproduced the saved Shiu mean changes exactly (-9.17 Hz and 0.00 Hz). The gates are then run with `src/gate9.py --trials 30`, whose default is Shiu's rule on its own 30 trials. One check is added: the default must reproduce the saved Shiu train calls on at least 98% of rows; if it does not, nothing is adopted.

**What does not change.** The 84 configurations, the folds and 200 draws, the tie-breaks, the five gates and their thresholds, the single test of section 6, the permission record, and the rule that if no family passes, v3 is Shiu and nothing is scored. If the 5-trial and 30-trial gate results disagree, the 30-trial result counts. `v3_spec.json` is written only by the 30-trial run.

**Disclosure.** I chose to re-measure after seeing a pass, not a failure, and I saw which configurations led in the first run (responder-fraction rules in F1, path weight 0.5 in F2) before deciding. The grid is not narrowed to them, and selection stays nested over the whole grid, so nothing from the first run enters the re-run except the decision to use 30 trials. The direction of the change makes passing harder, not easier, because the reference becomes the real Shiu rule.

## 10. Amendment of 2026-12-12 (about 4:25 PM CST): no doubled p-value in the report

Lucas typed: "I don't want you to show the p-value times 2 in it" (and, earlier, "I think we should just keep the p-values the same"). Section 6 said the unadjusted p and p x 2 would both be reported. That is withdrawn. The report of the one v3 test shows the plain exact sign-test p-value and the 95% interval, judged by the unchanged project rule (interval of the balanced-accuracy difference above 0 AND plain p below 0.05). No doubled or otherwise adjusted p-value is computed or shown.

The report still states, in words, that these held-out rows had already scored five models before v3 and that v3 is a sixth use, because that is a fact about the data and not a p-value. Written before any test row is touched. Nothing else in this file changes.
