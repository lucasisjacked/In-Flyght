# Phase 9: one reanalysis of the saved final-test predictions

Written 2026-12-12 (about 3:20 PM CST) and committed **before any number in this analysis was computed**. Permission: `reanalysis_permission.json` (Lucas, typed in chat). It amends `results/phase7/protocol_v2.md` (Amendment 2 said any further test needs new typed permission and a dated amendment; this is both).

## What this is, and what it can't be

- **Post hoc.** The 94 held-out rows were scored on 2026-12-08 and the result was read: the improvement rule was not met (v2 minus Shiu +0.040, interval -0.013 to +0.122, sign test p = 1.0). That verdict is the pre-registered result. Nothing below can overturn it.
- The size-aware metrics already computed (`results/phase7/final_test/secondary_metrics_test.txt`: AUCs, Spearman, quadratic kappa, MCC, within-paper size correlation) all stayed inside noise. This reanalysis adds one test of a different kind, chosen on the grounds below and not by looking at per-row test scores. The only test numbers read before writing this were the aggregate ones in STATUS.md and that metrics file.
- Reading: if the new test is significant, it says v2's predicted response sizes are on average closer to the published outcomes on these 94 rows under this particular score. It does not say v2 satisfies the improvement rule, and it does not carry the weight of a test fixed before the data were seen. It will be reported that way. If it is not significant, that is reported the same way.

## Scope (narrow on purpose)

Reads the saved per-row files `results/phase7/final_test/{shiu,v2,v1,fit5,fit5_low}_test.csv` only. No simulation, no fit, no new split, no row scored that was not already scored. Every number below is computed once by `src/reanalysis9.py`, which refuses to run unless this file and the permission file are committed unchanged. Whatever it prints is reported, including every comparison listed here (none is dropped).

## Why a new test at all

The primary rule looks only at the rows where two models make different calls (5 of 94). The weights differ everywhere, so response sizes differ on every row. A paired score that uses every row can see that. It must not let a model gain just by predicting smaller effects everywhere, so it is class-balanced.

## The score (fixed now)

For each row, with mean change `D` in Hz from the saved file and true sign `y`:

- `u = sign(D) * log1p(|D|)` (log scale so a few 150 to 250 Hz rows don't decide it)
- `s = u` if `y = +1`, `s = -u` if `y = -1`, `s = -|u|` if `y = 0`

Higher is better: confident and right, or quiet where nothing happened. For a pair of models, `d_i = s_i(model) - s_i(Shiu)`. The test statistic is the class-balanced mean difference: the average of the per-class mean of `d_i` over the classes present (+1, 0, -1), the same weighting as balanced accuracy.

## Inference (fixed now)

- 95% interval: bootstrap, 10,000 resamples of the 61 split groups, seed 0 (the primary scheme).
- p value: sign-flip permutation test on the per-group sums of the weighted `d_i`, 200,000 flips, seed 0, two-sided.
- A model counts as better under this score only if the interval is above 0 **and** p < 0.05.

## Comparisons (fixed now)

- **Primary for this reanalysis:** v2 vs Shiu, all 94 rows.
- **Secondary:** v1, fit5, fit5_low each vs Shiu, p values Holm-corrected over those three. A secondary counts only if the interval is above 0 and Holm-adjusted p < 0.05.
- **Descriptive only (no decision role):** each test set alone (67 first-benchmark rows, 27 round-2 rows); the version that counts a negative `D` on a Fig. 2 screen row as 0 (behavior can't show inhibition there; the primary -1 rule stays as in Phase 5); the unweighted mean of `d_i`; the share of rows where each model scores higher than Shiu.

## Shrinkage check (fixed now)

A model that merely shrinks every effect toward 0 could look better on the 0-class rows and worse on the others. The class balance is there to stop that gaining for free. Per-class mean differences are reported next to the total, so a result driven by one class is visible.
