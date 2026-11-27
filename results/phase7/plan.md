# Phase 7 plan: model v2

Written 2026-11-27 (session 4). Lucas asked for the strongest framework we can set up, to get as close as this kind of model allows to the real experiments. This file is the plan, not the protocol. Numbers marked *(proposed)* get fixed in `results/phase7/protocol.md`, which is committed before the first Phase 7 score on any row. Nothing here has been run yet.

## Goal

Predict the sign (+1 / 0 / −1) of published experiments the model never saw better than Shiu's weights do, by a margin the test can detect. The score doesn't change from Phase 5: balanced accuracy with the same readout rule (`results/phase5/protocol.md`, sections 3–4: Δ ≥ 2 Hz and p < 0.01 → +1, Δ ≤ −2 Hz and p < 0.01 → −1, else 0).

## What Phase 5 taught us

1. **The loss didn't match the score.** `fit5` cut its loss from 1.84 to 1.40 and lost balanced accuracy on train (0.829 → 0.727). The loss was a hinge in Hz with no ceiling, so a few rows with large false effects counted most, and the cheapest fix was a quieter brain. That pushed 3 of the 10 −1 rows to 0.
2. **Counting rows isn't the score.** `fit5` was right on 97 of 133 train rows and Shiu's weights on 96. Balanced accuracy weights each −1 row about 9 times as much as a 0 row. The loss has to weight rows the way the score does.
3. **Global knobs only trade classes against each other.** Turning everything down removes false effects on 0 rows and weakens the real ones on ±1 rows. Fixing specific errors needs specific knobs.
4. **The fit and the score used different setups.** Fitting ran 10 trials on 4-hop subcircuits; scoring ran 30 different trials on the whole brain. Part of any gain can disappear in that switch.
5. **`fit5_low` repeated it.** With global allowed down to 0.6, the loss fell further (1.401 → 1.351) and the train score fell too (0.727 → 0.705), losing a 4th −1 row. Lowering the loss on this hinge and raising the score are different goals.

## 0. Before any fitting: measure what's out of reach

No weight model gets every row right, because some experiments depend on things the model doesn't contain. Measure this first, so the final score can be read against it.

- For every row: shortest path (hops) from the stimulated neurons to the readout neurons, and the number of paths of 2 and 3 hops. Rows whose readout is only reached through long chains are hard for this model whatever the weights.
- For every row: whether the paper's own text points to a mechanism the model lacks: gap junctions, slow neuromodulation (seconds), plasticity, hunger or arousal state. Phase 6 Part 2 data (gap junctions, receptor identity) feeds this.
- Where two papers or figures test the same pair of cell types, check whether they agree. The disagreement rate is a rough noise floor for the benchmark itself.
- Output: `results/phase7/reach.csv`. Flagged rows still count in every score. They're also reported separately, so we know how much of the remaining error a weight model could fix at all.

## 1. Data (Phase 6 feeds this)

- Phase 6 rows get their own frozen split before any model touches them: grouped by paper, stratified by class, same per-class test cap as Phase 4.
- **−1 rows matter most.** Train has 10 and test has 4, so one test −1 row moves the test score by about 0.08. Target *(proposed)*: at least 30 −1 rows in train and 15 in test.
- Record the **effect size** wherever the paper gives one (ΔF/F, Hz, % change, with units and n), plus **stimulation details** (reagent, light intensity, pulse protocol). The score stays on signs. Sizes are a secondary training signal (section 3) and help set stimulus strength (tier 4).
- Flag **behavior-only rows**, like the Shiu 2024 Fig. 2 screen.
- Keep `mapping_confidence` (now 152 high, 48 medium). Cross-validation tests whether down-weighting medium rows helps.

## 2. Model: knobs in tiers

Every knob starts at Shiu's value, and with all knobs at their defaults the weights are bit-for-bit Shiu's (same rule as `src/weights.py`). Tiers are added one at a time. A tier stays only if leave-one-paper-out cross-validation (section 4) says it helps.

**Tier 1: transmitter level (about 10 knobs).**
- A scale for each presynaptic transmitter: acetylcholine, GABA, glutamate, dopamine, serotonin, octopamine.
- **Modulatory neurons.** Shiu's model makes nearly all of them excitatory: 5,897 of 5,905 dopamine, 2,127 of 2,201 serotonin and 192 of 210 octopamine neurons (`data/neurons.parquet`, model sign vs `top_nt`). In flies these mostly act through slow receptors, and their effect can go either way. Each gets a signed knob s ∈ [−1, 1] (weight × s), so the data can pick the sign.
- Count exponent, weak-connection scale and global scale, as in Phase 5.

**Tier 2: where the wiring data is unsure (2–4 knobs).**
- **Transmitter confidence.** 23,531 neurons have `top_nt_conf` below 0.5. Weight × conf^γ, with γ ≥ 0 and γ = 0 equal to Shiu. One knob lets the model trust low-confidence signs less.
- **Receptor identity.** If Phase 6 Part 2 gives receptor expression by cell type (for example Fly Cell Atlas: GluClα vs excitatory glutamate receptors, GABA-A vs GABA-B), glutamate and GABA synapses onto types without the inhibitory receptor get their own sign-and-scale knob. That uses measured biology instead of a free guess per cell type.

**Tier 3: finer levels, pooled (tens to a few hundred knobs).** Each level is pulled toward the one above it: global → transmitter → brain region → cell class → cell type.
- **Brain region × transmitter:** one scale per neuropil for GABA, glutamate and acetylcholine (about 240). This needs a neuropil label per connection. Shiu's `Connectivity_783.parquet` doesn't have one (checked). FlyWire's release connection table does, so add it to `scripts/get_data.sh` first.
- **Cell class pairs:** one scale per (presynaptic class → postsynaptic class) pair: `cell_class` where it's set (49 classes), `super_class` otherwise.
- **Cell types:** outgoing scales only for the most influential types from Phase 3 (`results/phase3/pair_influence.csv`), 50–200.
- **Only where the data reaches.** A knob exists only if it lies on the fitting circuits of at least 2 train rows. The rest stay at the level above.
- **Partial pooling:** log(knob) ~ Normal(log(its parent), τ²) at each level, with each τ chosen by cross-validation. A knob with little data stays at its parent's value. This is how hundreds of knobs can work on a few hundred rows without overfitting.

**Tier 4: non-weight parameters (about 10 knobs).**
- **Stimulus strength per stimulation method.** Now every row gets 150 Hz Poisson input. Instead: one input rate per method (CsChrimson with imaging, CsChrimson with behavior, taste, P2X2, TrpA1), fitted on train, with priors from Phase 6 Part 2 opto-drive measurements where they exist.
- **Spike-frequency adaptation:** strength and time constant, per super class at most (sensory, central, motor/descending). Shiu's model has none. It's the normal biological brake on runaway activity, which Phase 3 hit at 1.25× global weight.
- **Membrane time constant and threshold** per super class, with priors from Phase 6 Part 2 measurements.
- **Spontaneous background input** across the whole brain (one rate). Phase 5 put background drive only on the readout neurons.
- **Readout mapping per method** (1–2 knobs per method): how a firing-rate change maps to a calcium-imaging or behavior result. If it's used, Shiu's weights also get the same fitted readout, scored as a reference. Otherwise a win could come from the readout alone, not the weights.

**Tier 5 (only with specific data): gap junctions** between cell-type pairs that Phase 6 Part 2 names. FlyWire doesn't contain them, so they're added only where a paper shows them.

**Not in Phase 7:** plasticity and internal state. These rows are flagged in the reach analysis (section 0).

## 3. Loss: match the score

- **Per row: a smooth chance of landing in the right class.** It's computed from the fit trials' mean Δ and its standard error, using the same 2 Hz and p < 0.01 rule as the score. A temperature sets how smooth it is. As the temperature goes to 0, the loss becomes exactly 1 − balanced accuracy. The fit starts smooth and sharpens *(proposed)*. A row can't count for more than one row, however far off it is.
- **Class-balanced exactly like the score:** the mean over rows within each class, then the mean over classes.
- **Paper balance.** Shiu 2024's Fig. 2 screen is 106 of the 200 rows, and it's behavior-only. Cap any one paper's share of each class in the loss, with the cap chosen by cross-validation, so one paper can't set the weights for the whole brain.
- **Secondary terms,** each weighted by a value chosen by cross-validation: agreement with Phase 6 effect sizes (rank correlation, not Hz difference), the pooled prior, and the runaway penalty (Phase 5 amendment 1 rule).

## 4. Model selection: cross-validation by paper

- **Folds are papers,** because the test set contains whole papers the model never saw (Hampel 2015 is entirely in test). Random-row folds would put rows of the same paper on both sides and overstate how well the model generalizes. The screen rows are split into 5 folds by cell type *(proposed)*, so a single fold doesn't remove every behavior row at once.
- **Nested:** the outer folds estimate how well the whole procedure generalizes, and the inner folds pick the tier, τ, temperature schedule and paper cap.
- **The selection score is the real one:** balanced accuracy with the exact readout rule, whole brain, 30 scoring trials. Never the training loss.
- **Simplicity rule:** among settings within one standard error of the best cross-validation score, take the one with the fewest knobs.
- **Shiu's weights go through the same folds** (no knobs, so their cross-validation score is just their score on each fold). If no Phase 7 setting beats Shiu's weights in cross-validation, write that down before the test. The test still runs, as Lucas planned.

## 5. Fitting

- **Compute is the limit.** On 4 cores, one train evaluation (133 rows, 10 trials, 4-hop subcircuits) takes about 20–35 s. CMA-ES is practical here up to about 20–30 knobs. Tier 3 needs another method.
- **Stage A, surrogate.** A differentiable stand-in for the same network, fitted by gradient descent on the smooth loss, in JAX or PyTorch. First choice: a rate model, where each neuron's rate comes from the LIF f-I curve of its mean input, solved to a fixed point. Second choice: surrogate-gradient spiking on the subcircuits. A GPU (Colab) speeds this up a lot. It's used only if, at Shiu's weights, it gives the spiking model's class on at least 90% of train rows *(proposed gate)*. If it fails the gate, tier 3 is dropped and CMA-ES fits tiers 1, 2 and 4.
- **Stage B, spiking model.** CMA-ES on the spiking model over the tier 1, 2 and 4 knobs, starting from the surrogate's answer, with the tier 3 knobs held at the surrogate's values.
- **Stage C, full-setup check.** The top 5 candidates are rescored on the whole brain with 30 scoring trials before one is picked. This closes the fit-vs-score gap from Phase 5.
- **20 fit trials instead of 10** where the budget allows, since trial noise in Δ was part of that gap.
- **Subcircuits** are re-checked at the candidate weights, not only at Shiu's: each row's fitting circuit must give the whole-brain class.
- **More cores help almost linearly** (runs are independent). Use a bigger machine for Phase 7 if one is available.

## 6. Ensemble

The candidate final model averages Δ over the fits from the outer cross-validation folds, then applies the readout rule. Cross-validation decides between the single fit and the ensemble. Whichever wins is the model named for the test, before the test.

## 7. Test: once, every model together (Lucas, 2026-11-27)

- **Models:** `shiu`, `fit5`, `fit5_low` and `phase7` (one id, single or ensemble, whichever cross-validation picked). A protocol amendment names them before any test call, and `TEST_MODELS` in `src/score.py` changes in the same commit. Phase 5's protocol allows at most two fitted models on test, so the amendment has to say why there are three.
- **Primary comparison:** `phase7` vs `shiu`, fixed in advance. Secondary: `fit5` vs `shiu` and `fit5_low` vs `shiu`, Holm-corrected. A secondary win alone isn't reported as a finding.
- **Improvement rule** as in Phase 5: bootstrap over split groups with the 95% interval above 0, and a sign test with p < 0.05.
- **Test sets:** the original 67 rows and the Phase 6 test rows, each reported alone and combined. The combined set is primary *(proposed)*.
- **Decide before any test score:** whether a −1 prediction counts as matching 0 on behavior-only rows, where behavior can't show inhibition (open question in `STATUS.md`; Shiu's weights make 7 false −1 calls there on train).
- **Report the reach analysis** (section 0) next to every score.

## 8. Order of work

1. Phase 6: rows extracted, mapped to v783, split frozen.
2. Reach analysis (section 0) → `results/phase7/reach.csv`.
3. Code. Each change keeps Shiu's results bit-for-bit at default settings:
   - a neuropil label per connection (`scripts/get_data.sh`);
   - the smooth loss;
   - the new knobs in `src/weights.py`;
   - adaptation in `src/sim_fast.py`, off by default, with Phase 2 rates unchanged (`scripts/phase5_sim_check.py`);
   - stimulus rate per method in `src/predict.py`.
4. Build the surrogate and run the gate.
5. Write `results/phase7/protocol.md` with every *(proposed)* number fixed, and commit it before any Phase 7 score.
6. Cross-validation runs, tier by tier.
7. Final fit on all train rows with the chosen setting (and the ensemble if chosen); score it on train.
8. Protocol amendment naming the test models, then test them all at once.

## Phase 5 models this plan starts from

- `shiu`: train balanced accuracy 0.829.
- `fit5` (global ≥ 0.75): train 0.727; fitted global 0.751, GABA 1.13, glutamate 0.91, count exponent 0.80, weak 0.93.
- `fit5_low` (global ≥ 0.6): train 0.705; fitted global 0.633, GABA 1.00, glutamate 0.88, count exponent 0.85, weak 0.96. Fit loss 1.351, lower than `fit5`'s 1.401, and right on more train rows (99 vs 97 vs Shiu's 96), but it lost a 4th −1 row. A lower Hz-hinge loss bought a worse score twice, which is the case for the score-matched loss in section 3.
