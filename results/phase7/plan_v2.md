# Phase 7 version 2: draft plan (PROPOSED; nothing is fitted, nothing is frozen)

Drafted 2026-12-07 (session 7). This is a plan for Lucas to read. It becomes a protocol (`results/phase7/protocol.md`, a dated amendment) only after he agrees, and that protocol is committed before any version 2 fit starts. Version 1 (the 14-knob model) is still running its cross-validation chain, and that chain uses all 4 cores, so no version 2 fitting can start before it ends (about 8 to 9 PM CST on 2026-12-07 if there are no more restarts).

## Why a version 2

What the train rows say about Shiu's weights (descriptive, nothing fitted; see STATUS.md):
- Shiu is wrong on 37 of 133 train rows. 32 of those are rows where the experiment saw no effect and the model predicted one (19 as -1, 13 as +1).
- Shiu gets all 10 true -1 rows right, so on -1 it can only lose.
- False +1 calls are small (median 9.7 Hz against 42 Hz for correct +1 calls). False -1 calls are the same size as true -1 calls, so no global scale or cutoff separates them.
- Version 1 (global and per-transmitter scales, count exponent, weak-connection scale, confidence exponent, stimulus strength per method) stayed close to Shiu: in folds 1 and 2 it changed 4 of 55 held-out calls, and Shiu was right on 3 of those.

So the next version has to tell connections apart, not turn the whole brain up or down.

## What changes

1. **Knobs that depend on the connection (Tier 3 of `plan.md`, smallest useful piece).** One log-scale knob for each pair of presynaptic and postsynaptic `super_class` (10 super classes, so at most 100 pairs), refined to `cell_class` pairs (49 classes, 23% missing, so those fall back to `super_class`) where the data reaches. Rules from `plan.md` still hold: a knob exists only if the pair lies on the fitting circuits of at least 2 train rows; every knob has a prior pulling it toward its parent (the transmitter-level value); with all knobs at their defaults the weights are bit-for-bit Shiu's. The strength of the pull is chosen by cross-validation, not by hand.
2. **Receptor identity for glutamate and GABA (optional second step).** Only if the Phase 6 Part 2 data (185 rows mention receptors; `benchmark/round2/part2_parameters.csv`) gives usable expression by cell type. Not started; a data check comes first.
3. **More training rows.** Phase 4 train (133 rows, 10 at -1) plus round-2 train (61 rows: +1 39, 0 9, -1 13), so 194 rows with 23 at -1. Order of work: score Shiu's weights on the 61 round-2 train rows first (whole brain, 30 trials, about 45 minutes), so the reference exists before any version 2 number does. The 2 calibration rows (sugar GRNs to MN9) stay in the training set but are flagged, and every result is also reported without them.
4. **Cross-validation that matches the real test.** Keep leave-one-paper-out (comparable with version 1). Add leave-one-group-out inside papers (the same grouping rule as the frozen splits), because the real test holds out groups from papers that also appear in training and leave-one-paper-out can never show a circuit-specific fix working.
5. **Decision rule (unchanged):** bootstrap interval of the balanced-accuracy difference above 0 and sign test p < 0.05, on the pooled held-out calls of each scheme, against Shiu on the same rows. Anything else is reported as no improvement shown. A pooled paired bootstrap as an extra, pre-declared comparison is Lucas's decision.

## What does not change

- The score (balanced accuracy, same readout rule), the frozen splits, and the rule that no model is scored on any test row until Lucas types explicit permission.
- Secondary metrics stay descriptive (Amendment 1). Any secondary goal must be named in the protocol before the relevant scores exist.
- `src/score.py` and `src/metrics7.py` keep refusing test rows.

## Cost and risk

- Compute: about the same per fold as version 1 (about 45 to 110 minutes of fitting depending on machine speed, plus scoring), with more folds because of item 4: roughly 8 to 12 hours of 4-core time. Fits save every generation and scoring saves every 8 rows, so a restart costs minutes.
- Chance of a result that meets the rule: my estimate is 10 to 15% for version 2 on its own. Reasons it may fail: the false effects may be a limit of the model (gap junctions, slow neuromodulation, sensitivity of the experiments) and not of the weights; the test will still have only about 10 rows where two models differ, and the sign test needs roughly 9 to 1 among them.
- A "no improvement" result is still reported, with the error analysis, as the project's finding.

## Decisions needed from Lucas

1. Go or no go on version 2 (versus writing up version 1 and the analysis).
2. Whether to add the pooled paired bootstrap as an extra pre-declared comparison.
3. Whether to name one secondary metric as a goal before any version 2 score exists.
4. Whether the 2 calibration rows stay in training.
