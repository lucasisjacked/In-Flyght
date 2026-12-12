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
