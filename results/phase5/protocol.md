# Phase 5 protocol

Written and committed 2026-11-26, **before any score was computed** on train or test. The decisions marked *(Lucas)* were approved by Lucas on 2026-11-26 (session 2, recorded in `STATUS.md`) and are fixed. The items marked *(added)* fill in details the approved plan left open. They were written down here before scoring, without looking at any model output on the benchmark.

What had been run on benchmark rows before this file was committed: run-time measurements only (`python3 src/predict.py --timing`), which print seconds and no readouts. Nothing on the benchmark has been classified or compared with an outcome.

## 1. Benchmark

- Rows: `benchmark/experiments.csv`, `usable == yes` only (200 rows).
- Split: `benchmark/split.csv`, frozen 2026-11-26 (seed 2). Train: 133 rows (+1: 29, 0: 94, −1: 10). Test: 67 rows (+1: 18, 0: 45, −1: 4). *(STATUS.md said 132 / 68. The frozen file says 133 / 67, which matches its per-class counts, so the 132 / 68 was a typo in the notes.)*

## 2. Simulation of a row *(Lucas)*

- Model: Shiu et al.'s LIF model on the whole v783 brain, run with the fast simulator (`src/sim_fast.py`, checked against Brian2 in Phase 2), 1 s per trial.
- Stimulation: Shiu's Poisson input (68.75 mV per event, no refractory period for stimulated neurons) at **150 Hz** on the row's stimulated neurons, for every row: optogenetic, taste and the Fig. 2 screen alike. (Shiu used 50 Hz for his own Fig. 2 confusion matrix; one rule is kept everywhere.)
- Two-input rows (the `interaction == True` rows): sugar GRNs on the first input, the second set (bitter or Ir94e GRNs) at 150 Hz. Sugar rate: 150 Hz for the Shiu & Sterne 2022 rows; for the Shiu 2024 sucrose rows, **50 Hz = 50 mM and 200 Hz = 1 M**.
- Control = the same run without the stimulus. For interaction rows, control = sugar alone, at the same sugar rate.
- Background drive on every neuron of the row's readout type, in both the stimulus and the control run, with identical trains (same seeds): Poisson kicks of **w_bg = 2 mV** on v, normal refractory period, at **109.8 Hz**, the rate that makes an isolated model neuron fire 10 Hz (`scripts/phase5_background_calibration.py`, `results/phase5/background_calibration.json`). A two-neuron check in the same script confirms inhibitory input lowers the background rate and excitatory input raises it.
- *(added)* All Phase 5 inputs, stimulus included, are drawn per neuron from numpy's Generator seeded by (stream, trial seed, FlyWire root ID) (`Drive` in `src/sim_fast.py`). Same Poisson process as Shiu's input (an event with probability rate × dt in each 0.1 ms step), but a neuron's train depends only on the trial seed. So in an interaction row, sugar alone and sugar + bitter get identical sugar trains, and every weight setting in the fit sees the same inputs. `scripts/phase5_sim_check.py` confirms the default code path is unchanged (bit-for-bit Phase 2 rates) and that the pre-generated stimulus gives the same rates as Shiu's input path (sugar → whole brain: r = 0.9998 over neurons, MN9 82.8 vs 83.1 Hz).
- Trial seeds *(added)*: scoring uses 30 trials with seeds 5,000,000 … 5,000,029; fitting uses 10 trials with seeds 6,000,000 … 6,000,009, so the fit never sees the noise realizations it is scored on.

## 3. Readout rule *(Lucas)*

- Readout per trial = mean firing rate over the readout type's neurons.
- Δ = stimulus − control per trial; paired t-test over the 30 seed-matched trials.
- **+1** if mean Δ ≥ 2 Hz and p < 0.01; **−1** if mean Δ ≤ −2 Hz and p < 0.01; otherwise **0**. Also 0 when every trial difference is exactly 0.
- *(added)* If every trial difference is the same nonzero value (zero variance), p is taken as 0.

## 4. Score *(Lucas)*

- **Balanced accuracy**: mean recall over the outcome classes present among the rows scored. Reported with the confusion matrix and per-paper numbers.
- Implemented in `src/score.py`, tested on synthetic cases in `scripts/phase5_score_test.py`.

## 5. Weight-correction model *(Lucas)*

`src/weights.py`, on top of the Phase 3 `EdgeTable`. Five parameters:

| Parameter | Effect | Bounds |
|---|---|---|
| global | all weights × s | [0.75, 1.2] |
| gaba | inhibitory weights from GABA neurons × s | [0.25, 4] |
| glutamate | inhibitory weights from glutamate neurons × s | [0.25, 4] |
| count_exp | w = sign · n^a · c · w_syn, c = Σn / Σn^a, so total \|weight\| equals Shiu's | [0.5, 1.25] |
| weak | connections of ≤ 2 synapses × s | [0, 2] |

- Transmitter classes: the presynaptic neuron's `top_nt` in the current FlyWire annotations (as in Phase 3). Inhibitory neurons with another `top_nt` are not scaled by gaba or glutamate.
- Prior penalty: λ · Σ(log s)² over global, gaba, glutamate, + λ · (a − 1)², + *(added)* λ · (s_weak − 1)² for the weak-connection scale, whose bound includes 0 where log is undefined.
- *(added)* **λ = 0.5.** In the loss's units (Hz, class-averaged), doubling the GABA scale costs 0.24, the same as a 0.72 Hz drop in one class's mean hinge. Chosen before any loss was computed.
- At Shiu's parameters (all 1) the weights are bit-for-bit Shiu's.

## 6. Fit *(Lucas, with added details)*

- `src/fit.py`: CMA-ES (`cma`, version pinned in `requirements.txt`) on **train rows only**, 10 seed-matched trials per run (fit seeds above).
- Loss, class-balanced: for each class, the mean over its train rows of the hinge, then the mean over the three classes. Hinges: +1 rows relu(2 − Δ), −1 rows relu(Δ + 2), 0 rows relu(|Δ| − 2), with Δ the mean over the 10 trials. Plus the prior, plus **1000** if any run of any train row has more than 5,000 active neurons (neurons that spike at least once in a trial; the run stops early when it passes 5,000).
- *(added)* Optimizer coordinates: each parameter mapped to [0, 1] within its bounds (log space for the three scales). Start at Shiu's parameters, σ₀ = 0.25, population 8 (CMA-ES's default for 5 parameters), bounds enforced by `cma`'s boundary handling. The CMA state is saved every generation in `results/phase5/fit_state/` and the fit resumes from it.
- *(added)* Budget: at most **40 generations** (320 loss evaluations), stopping earlier on `cma`'s default termination criteria. The fitted model is the best-loss parameter set evaluated (`xbest`), not the distribution mean.
- Circuits for fitting *(Lucas's rule)*: subcircuits are used only if they give the same sign as the whole brain on every train row at Shiu's weights. Checked with the scoring trials (30, scoring seeds), against the whole-brain Shiu baseline on train. *(added, a fallback for when one cut size does not match everywhere)*: each train row is fitted on the smallest subcircuit L ∈ {4, 5} hops whose class at Shiu's weights equals the whole-brain class, and on the whole brain if neither does. Every train row's fitting circuit therefore agrees with the whole brain at Shiu's weights. The per-row choice is written to `results/phase5/fit_circuits.csv` before the fit starts.
- Scoring, train or test, always uses the whole brain and 30 trials.

## 7. Models named for the test set *(Lucas: at most two fitted models, named here first)*

| Model id | What | Fitted? |
|---|---|---|
| `shiu` | Shiu's weights (all five parameters at 1) | no (baseline) |
| `fit5` | the five-parameter CMA-ES fit above (`results/phase5/fit_result.json`) | yes (fitted model 1) |

The second fitted-model slot is unused. It can only be filled by a dated amendment to this file, committed before that model's test score, saying why. Any such model must be fitted on train rows only.

## 8. Test set *(Lucas)*

- Each model is scored on test **once**, after fitting is finished and committed. `src/score.py --test` needs `benchmark/split.csv`, logs every call to `results/phase5/score_log.csv`, refuses a second test call per model id, and refuses model ids not in the table above.
- Comparison `fit5` vs `shiu` on test *(Lucas, with added details)*:
  - bootstrap over test split groups (`split_group` in `benchmark/split.csv`): 10,000 resamples of groups with replacement, seed 0; the difference in balanced accuracy (fit5 − shiu), with its 95% percentile interval;
  - two-sided exact sign test on the rows where the two models' predicted classes differ: rows where only fit5 is right vs rows where only shiu is right.
- *(added)* fit5 counts as an improvement only if the 95% bootstrap interval is above 0 **and** the sign test gives p < 0.05. Anything else is reported as no improvement. With 67 test rows (4 of them −1), power is limited. A difference within noise is reported as no improvement.

## Amendments

### Amendment 1 (2026-11-26, after the Shiu baseline on train, before the fit; no test score exists)

**Change:** the runaway penalty in section 6. Before: 1000 if any run has more than 5,000 active neurons. Now: 1000 if any run passes its own limit, **max(5,000, 1.5 × that run's active-neuron count at Shiu's weights)**, measured on the run's fitting circuit with the fit trials just before the fit starts. A run stops when it passes its limit, as before. The limits are saved to `results/phase5/fit_runaway_limits.csv`.

**Why:** the whole-brain baseline on train (`baseline_train.csv`) shows five runs already above 5,000 active neurons at Shiu's weights: E-PG → PFNd (9,360), E-PG → GB-Eo (9,352), and the screen rows gallinule (8,599), peahen (8,497) and peacock (8,445). Median over train runs: 86. With a flat 5,000, every parameter set near Shiu's would carry the penalty. Any change that quieted those few runs would then gain 1000, and their readouts would be cut off partway. The penalty would steer the fit instead of the data. The rule is meant to catch runaway caused by weight changes. In Phase 3, runaway meant 11,000–31,000 active neurons, at 1.25–1.5× global weight. A limit relative to each run's own baseline keeps that meaning.

**What it does not change:** the loss on the data, the readout rule, the scoring, the models named for test. Only train results were looked at.

### Amendment 2 (2026-11-27, during the fit5 fit, at generation 34 of 40; no test score exists)

**Change:** a second fitted model fills the open slot in section 7.

| Model id | What | Fitted? |
|---|---|---|
| `fit5_low` | same as `fit5`, but the global scale's lower bound is **0.6** instead of 0.75 (`results/phase5/fit_result_low.json`) | yes (fitted model 2) |

- Same loss, prior (λ = 0.5), fit trials, fitting circuits (`fit_circuits.csv`) and runaway limits (`fit_runaway_limits.csv`) as `fit5`; train rows only.
- Warm start: CMA-ES starts at `fit5`'s fitted parameters (σ₀ = 0.15 in the new unit coordinates, population 8, seed 1, at most 25 generations). The start point is evaluated in the first generation, so `fit5_low`'s train loss can't be worse than `fit5`'s.
- **No test call for any model until both `fit_result.json` and `fit_result_low.json` are committed** (`src/score.py` enforces this). Nothing from a test score can feed into `fit5_low`.
- **Reporting:** `fit5` vs `shiu` stays the primary comparison, fixed before any result was seen. `fit5_low` vs `shiu` is reported as a secondary comparison, labeled as a model added after seeing the train fit, with the same improvement criterion. Testing two fitted models gives two chances at a lucky result, so a secondary "improvement" alone is not called a finding.

**Why:** in the `fit5` fit, the best train loss sits at the global scale's lower bound, 0.75 (`fit_log.csv`: from generation 29 on, the best point has global 0.750–0.757). Lucas asked to see whether a lower bound fits better. Phase 3 found MN9 silent at 0.5× global weight, so 0.6 stays above that.

### Amendment 3 (2026-11-27, after the fit5 fit finished, before any test score)

**Change:** the timing rule in amendment 2. `shiu` and `fit5` may be scored on test once `fit_result.json` is committed and `fit5` has been scored on train. They no longer wait for `fit5_low`. `fit5_low` is scored on test once `fit_result_low.json` is committed.

**Why this keeps `fit5_low` separate from the test set:** its whole setup was fixed and committed in amendment 2 (commit 008dab8: bounds, start point, σ₀, budget, seeds, circuits, loss) before any test score existed, and its fit reads train rows only. No setting of `fit5_low` may change after this point. If one had to change, `fit5_low` would no longer count as a named model. Lucas approved this order on 2026-11-27.

## 9. Order of runs

1. Shiu baseline on train, whole brain, 30 trials → `results/phase5/baseline_train.csv`.
2. Subcircuit check at Shiu's weights on train (L = 4, then 5 where needed) → `results/phase5/fit_circuits.csv`.
3. Fit → `results/phase5/fit_result.json`, `results/phase5/fit_log.csv`.
4. Fitted model on train, whole brain, 30 trials → `results/phase5/fit5_train.csv`.
5. Commit. Then test, once per model → `results/phase5/test_scores.csv`.
6. `results/phase5/README.md` reports whatever the result is.
