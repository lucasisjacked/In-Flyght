# Phase 9: can anything cheap beat Shiu's raw weights? (2026-12-12)

Lucas asked for a new model, new data or a new test that would beat Shiu's weights by a statistically significant margin. This folder records what was tried without touching any held-out row, and what the numbers say about how likely a significant win is.

## What was and wasn't done

- No test call was made. No saved test prediction was rescored, and no per-row file under `results/phase7/final_test/` was opened. The 94 held-out rows were used up on 2026-12-08, and a model designed after seeing their result could not be tested on them fairly anyway.
- Everything below uses the 194 training rows and the saved Shiu predictions on them.

## Two ideas checked on training rows (`scripts/phase9_train_only_checks.py`, output `train_only_checks.json`)

Grouped 3-fold cross-validation over split groups, repeated with random fold draws. Default rule: change of at least 2 Hz and p < 0.01. Shiu's balanced accuracy on these rows is 0.775.

| Idea | Cross-validated balanced accuracy | Draws that beat the default |
|---|---|---|
| Keep Shiu's weights, refit the readout cutoff (Hz and fraction of control rate) | 0.767 | 0 of 200 |
| Second-stage classifier on predicted size only | 0.712 | 0 of 60 |
| ... plus relative size | 0.728 | 1 of 60 |
| ... plus baseline rate | 0.719 | 2 of 60 |
| ... plus number of neurons active | 0.734 | 7 of 60 |

(The second-stage rows show the better of the two penalty strengths.) Neither idea beats the default rule. The 2 Hz cutoff is already the best cutoff on the training rows, because the false positives (41 of the 103 true "no response" rows) are about as large as the true inhibition effects, so no size cutoff separates them. The errors sit in the circuit predictions, not in the readout.

## Idea 3: wiring features in the second stage (`scripts/phase9_structural_check.py`, output `structural_check.json`)

Same cross-validation on the 133 first-benchmark training rows (Shiu's balanced accuracy there is 0.829), adding features computed from the wiring alone (`results/phase7/reach.csv`: direct connection or not, direct synapse count, inhibitory share, method flags, set sizes). Every version lost: 0.73 with size only, 0.71 with direct-connection features, 0.65 to 0.68 with the flags and set sizes added, and no fold draw beat the default.

Where the errors are, descriptively (training rows, exploratory, not a result): Shiu is wrong on 23 of 47 directly connected rows and on 14 of 77 two-hop rows. Of the 23 directly connected "no response" rows, 20 are false positives, and 14 of those 23 come from Franconville 2018 (central complex), where pairs with up to 2,868 direct synapses showed no response. Synapse count looks like a poor stand-in for functional strength there.

## How many fresh rows a real test would need (`src/power9.py`, output `power.csv`)

Power of the rule fixed in Phase 5 and Phase 7 (95% interval above 0 and exact sign test p < 0.05), by simulation. The fitted models have changed about 5% of calls (v2: 11 of 194 in cross-validation, 5 of 94 on the held-out rows).

| Share of calls changed | Share of changes that are correct | 100 fresh rows | 200 | 400 | 800 |
|---|---|---|---|---|---|
| 5% | 70% | 3% | 13% | 34% | 58% |
| 5% | 80% | 8% | 32% | 61% | 92% |
| 10% | 80% | 36% | 61% | 92% | 100% |
| 20% | 80% | 62% | 91% | 98% | 100% |

Rows are treated as independent here, so real power is a little lower. The point: a model that stays this close to Shiu's weights cannot be shown better by any test set this project can collect (a few dozen new rows at most). A significant win needs a model that changes many more calls and gets most of them right, and nothing tried so far (fit5, fit5_low, v1, v2, a refit cutoff, a second-stage classifier) does that on training rows.

## Could a deep literature search supply enough rows? (2026-12-12)

Short answer: probably not. Searches for a bulk source (a screen reporting hundreds of stimulus-and-response pairs in FlyWire cell types, or paired recordings across many types) found none beyond Franconville 2018 (70 central-complex pairs), which is already in the benchmark. Behavior screens exist (descending-neuron grooming and flight work) but their readout is behavior, which the model can't score for inhibition.

Supply, from round 2: 166 papers screened gave 749 candidate rows, 253 kept, 88 mapped (0.53 mapped rows per paper, 0.12 per candidate row). About 750 more papers would be needed for 400 more mapped rows, and the best-matched papers were screened first. A realistic extra yield is on the order of 100 to 200 rows, plus about 27 from the remapping in `remap_feasibility.md`.

Demand: if v2 were right twice as often as Shiu on the rows where they differ (2 to 1, which is the 2 vs 1 seen on the held-out rows, not an established effect), the sign test first reaches p < 0.05 at 25 vs 12, so 37 differing rows. At 5% disagreement that is about 740 rows; at 10%, about 370. If v2 has no real edge, no number of rows will show one.

One legitimate way to use more data without changing any model: freeze v2 exactly as fitted, collect fresh rows under a size and rule written beforehand, and pool them with the 94 already scored. This is a replication with a fixed extension, not a new test of the same rows.

## Reanalysis of the saved test predictions, with Lucas's typed permission (2026-12-12)

Plan and permission were committed first (`protocol_reanalysis.md`, `reanalysis_permission.json`); one run of `src/reanalysis9.py`; all comparisons are in `reanalysis/reanalysis_results.csv`. It is post hoc, so it cannot overturn the pre-registered verdict.

The new score is a class-balanced, paired, size-aware score on all 94 rows (log of the predicted change, signed toward the true answer, penalizing movement on "no response" rows). Result:

| Comparison with Shiu (all 94 rows) | Difference | 95% interval | p (permutation) |
|---|---|---|---|
| v2 (primary) | +0.018 | -0.115 to +0.141 | 0.82 |
| v1 | +0.103 | -0.044 to +0.258 | 0.19 (Holm 0.57) |
| fit5 | -0.010 | -0.186 to +0.204 | 0.92 (Holm 1.0) |
| fit5_low | -0.028 | -0.214 to +0.204 | 0.80 (Holm 1.0) |

No model meets the rule (interval above 0 and p < 0.05). v2's tiny total hides opposite moves by class: it scores higher on +1 rows (+0.38) and lower on 0 rows (-0.12) and -1 rows (-0.21), which cancel.

Disclosure on the descriptive splits (12 of them, no decision role): one has p < 0.05, v1 against Shiu on the first-benchmark rows alone (p = 0.018), but its interval runs from -0.020 to +0.210, and with 12 looks about one is expected below 0.05 by chance. It is not a finding.

## v3: Shiu's weights with a different readout and path order (2026-12-12 to 12-13)

Lucas typed permission to build one new "best" model and to score it once on the held-out rows if it passed its gates (`v3_permission.json`). Plan: `plan_v3.md`, committed before any label-dependent analysis. v3 keeps Shiu's raw weights and changes only how the answer is read from the simulation: a statistic of the per-neuron changes (mean, trimmed means, median, or a responder-fraction rule) and a path-order weight that turns down effects arriving through long indirect routes. 84 configurations; chosen by nested grouped cross-validation on the 194 training rows (200 random fold draws), against five gates (gain of at least 0.03 balanced accuracy, at least 90% of draws ahead, gain survives dropping each large source, no class loses more than 0.10 recall, same with the Root_2008_Neuron_005 row). If no family passed, v3 is Shiu and nothing is scored.

Per-neuron measurements of Shiu's weights on the training rows: `src/baseline9.py` (whole brain and path circuits L1, L2, L3). Gates: `src/gate9.py`.

**First run, 5 trials (not accepted).** Three families passed as written, but against a weakened default: Shiu's rule on 5 trials agrees with the saved 30-trial Shiu calls on only 92.3% of rows and scores 0.686 (0.775 on 30 trials). The nested score of the passing families, about 0.744, was below the real Shiu. I treated that as a flaw in my plan, wrote a dated amendment before any new number existed (`plan_v3.md`, section 9), and kept the outputs as `v3/gate_results_5trial.json`, `gate_table_5trial.csv` and `v3_spec_5trial_superseded.json`.

**Second run, 30 trials on Shiu's own seeds (the one that counts).** The default reproduces the saved Shiu train calls on 100% of rows (balanced accuracy 0.775; 0.777 without the Root row). Nested cross-validation, gain over the real Shiu (without the Root row; with it the numbers are within 0.001):

| Family | Mean gain | Draws ahead of Shiu | Passes |
|---|---|---|---|
| F1, readout statistic only | -0.031 | 0% | no |
| F2, path order only | -0.017 | 0% | no |
| F3, both | -0.023 | 0% | no |
| all 84 configurations | -0.038 | 0% | no |

In sample, only 2 of the 84 configurations score above the default (best 0.785 against 0.777, the responder-fraction rule with 2 Hz and 10%), and that edge disappears once the choice has to be made without seeing the held-out fold. `v3/v3_spec.json`: no candidate passed, v3 is Shiu's rule.

**Consequence.** No v3 test was run and no held-out row was touched. Amendment 10 (`plan_v3.md`) records Lucas's instruction not to show a doubled p-value in a v3 report; it is moot because no report exists. Reading: Shiu's false positives are rows where the model is confident, so a different way of reading the same simulated response, or a discount on indirect paths, does not separate them from the true effects.

## Fresh data: what is and isn't available

- The 139 unmapped round-2 rows are unmapped for reasons the mapping README already gives. Jeanne 2018 (40 rows) needs a morphology crosswalk that can't be made from this repo.
- A search for newer FlyWire-aligned functional data found leads (Okuno et al. 2025 on functional versus structural connectivity; a 2026 Tuthill-lab preprint; a connectome-constrained spontaneous-activity preprint), but no ready table of stimulus, readout and sign. Turning them into rows means a new extraction round under `benchmark/round2/EXTRACTION_SPEC.md`.
- Any new held-out set needs a frozen split and a dated amendment before anything is scored, and Lucas's typed go-ahead for both.
