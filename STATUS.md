# Status

Finished for now (last updated 2026-12-08). The question was tested and answered, and the answer is negative: no fitted model beat Shiu's raw weights on the held-out experiments. The test permission is used up, so any further test needs a new written permission and a dated protocol amendment.

## Where things stand

| Phase | What | State |
|---|---|---|
| 0 | Setup, data script, neuron table | done |
| 1 | Reproduce Shiu et al. (v630, then v783) | done, `results/phase1/` |
| 2 | Fast simulator and subcircuits, checked against Brian2 | done, `results/phase2/` |
| 3 | Sensitivity analysis of the weight assumptions | done, `results/phase3/` |
| 4 | Benchmark of 200 usable experiments, split frozen 2026-11-26 | done, `benchmark/` |
| 5 | Five global weight corrections (`fit5`, `fit5_low`), fitted on train only | done, `results/phase5/` |
| 6 | Round-2 benchmark: 749 rows from 166 papers, 88 mapped to FlyWire, split frozen 2026-12-07 | done, `benchmark/round2/` |
| 7 | Richer models `v1` and `v2`, cross-validation, one final test of all five models | done, `results/phase7/` |
| 8 | Write-up, walkthrough, rerun notebook | not done |

## Final result

All five models were scored once on the 94 held-out rows (67 from the first benchmark, 27 from round 2), on 2026-12-08. Files are in `results/phase7/final_test/`.

| Model | Balanced accuracy, all 94 | First benchmark (67) | Round 2 (27) |
|---|---|---|---|
| Shiu | 0.554 | 0.644 | 0.307 |
| fit5 | 0.593 | 0.611 | 0.393 |
| fit5_low | 0.591 | 0.619 | 0.374 |
| v1 | 0.594 | 0.637 | 0.393 |
| v2 | 0.594 | 0.637 | 0.393 |

- Main comparison (v2 minus Shiu, all 94 rows): +0.040, 95% interval −0.013 to +0.122. The models make different calls on 5 rows; v2 alone is right on 2, Shiu alone on 1; sign test p = 1.0. The improvement rule was not met.
- The other three models also miss the rule (+0.037 to +0.040 each, intervals include 0, Holm-corrected).
- On round 2 alone, v2 is +0.085 ahead (interval 0.000 to 0.184, 27 rows). That was not the comparison fixed in advance, so it is a side note.
- Metrics that use the size of the change, computed afterward and with no part in the decision, say the same thing: v2 is nominally ahead on most, never past noise (`results/phase7/final_test/secondary_metrics_test*.csv`).
- Cross-validation on the 194 training rows, done before the test, had v2 below Shiu: 0.672 against 0.775 (difference −0.103, interval −0.172 to −0.041; `results/phase7/v2/cv_summary_v2g.json`). Version 1 was also below: 0.735 against 0.829 (`results/phase7/cv_summary.json`).

Why the fits lost: v1 turned true "no response" rows into false effects, partly through whole-brain runaway activity in some folds, which its 4-hop fitting circuits couldn't show. v2 added a runaway check and tighter bounds, and then mostly turned real effects into "no response". The fitted knobs stayed close to 1, so the small gains in the smoothed loss never became changed calls. Where Shiu's weights are wrong on training rows, 32 of 37 mistakes are rows with no real effect where the model predicted one.

## Decisions and dates

| Date | What |
|---|---|
| 2026-11-26 | First-benchmark split frozen (`benchmark/split.csv`, seed 2). Phase 5 protocol committed before any score (`results/phase5/protocol.md`). |
| 2026-11-26 | Phase 5 decisions marked in the protocol approved (they are labeled in `results/phase5/protocol.md`). |
| 2026-12-07 | Round-2 split frozen (`benchmark/split_round2.csv`, rule version 2 in `src/split6.py`): 61 train, 27 test. Not to be re-frozen. |
| 2026-12-07 | Scoring rule for −1 calls on Fig. 2 screen rows: the Phase 5 rule stays primary (a −1 call counts as a miss); the alternative is reported as a sensitivity value only. |
| 2026-12-07 | Version 2 approved, with a protocol committed before any v2 fit (`results/phase7/protocol_v2.md`). |
| 2026-12-08 | Permission for the one-time test typed and recorded (`results/phase7/final_test_permission.json`). Scoring ran from 2:20 to 6:43 PM CST, and the report was read only after all five models were scored. |

## Known issues

- 139 of the 253 `include = yes` round-2 rows are unmapped (the biggest block is Jeanne 2018, 40 rows, which needs a crosswalk from its own lateral horn cell classes to FlyWire types). 26 more were set aside on purpose, with the reason in `benchmark/round2/mapping/rows_map.csv`. The judgment calls in the mapping are listed in `benchmark/round2/mapping/README.md`.
- Rows whose notes start with `FIGURE READ` take the sign from a graph and have no quote from the text. They have not been checked independently.
- The round-2 rows have not had a spot check. The first benchmark did: 10 of 10 random rows matched their figures (`benchmark/spot_check.md`).
- The splits keep exact repeats together but can't separate rows that only share part of a circuit.
- The Fig. 2 screen can show extension but not inhibition, so a −1 call on those rows can't be verified.
- Papers still missing for a few round-2 rows: supplements for Tanaka & Clark 2020, Yaksi & Wilson 2010, Huang 2010, Liang 2013, Hong & Wilson 2015, Awata 2019 and Siju 2020, plus the Frank 2017 PDF and Pulver 2009.

## If this is picked up again

- Rebuild everything: `pip install -r requirements.txt`, then `bash scripts/get_data.sh` (about a minute for the downloads, 420 MB).
- Regenerate the final report from the saved predictions: `python3 src/final_report.py`.
- Whole-brain Brian2 runs use about 3.5 GB each, so run them one at a time. The fast simulator in `src/sim_fast.py` caches its network at `data/cache/` and rebuilds it on its own.
- Long jobs (`scripts/*_run_chain.sh`) save state every generation and resume where they stopped.
- Any new model has to be fitted on the train rows only. `src/data8.py` refuses test rows.
- Next steps with the most value: map the unmapped round-2 rows (Jeanne 2018 first), spot-check round 2, then write the paper up around the negative result and the error analysis.

## Numbers that come up

- v783 model: 138,639 neurons, 15,091,983 connections. v630: 127,400 neurons.
- Shiu's signs agree with the annotations' predicted neurotransmitter (`top_nt`, v3.2.0) in 95.4% of cases.
- Under the 2026 retyping in annotations v3.2.0, only 11 of Shiu's 21 "sugar" neurons are sugar types.
- MN9 is FlyWire type `CB0701`, aBN1 is `SAD093`, and aBN2 is CB1740, CB3129 and CB1779.
