# Spot check for Lucas (Phase 4, step 4)

Ten benchmark rows picked at random (pandas `sample`, `random_state=20261124`) from the usable rows of `benchmark/experiments.csv`. For each one, open the paper, find the figure, and check that the outcome column matches what the figure shows. Mark each row OK or WRONG with a short note, then report back.

| # | exp_id | Paper | Figure | Activated | Recorded | Benchmark says | OK? |
|---|---|---|---|---|---|---|---|
| 1 | franconville2018_024 | https://elifesciences.org/articles/37017 | Fig. 4 and Fig. 4—figure supplement 1 (values from the authors' released data) | Delta7 (Delta7:42) | E-PG (EPG:47) | inhibited (−1) | |
| 2 | shiu2022_032 | https://elifesciences.org/articles/79887 | Fig. 3B (and 3A schematic) | water taste on proboscis (model: water GRNs) | Bract | no response (0) | |
| 3 | hampel2015_003 | https://elifesciences.org/articles/08758 | Fig. 6C | aJO (zones C/E) | aDN1 | excited (+1) | |
| 4 | franconville2018_018 | https://elifesciences.org/articles/37017 | Fig. 4 and Fig. 4—figure supplement 1 (values from the authors' released data) | P-F3N2d (PFNd:40) | PF-LCre (PFL1:14) | no response (0) | |
| 5 | shiu2022_001 | https://elifesciences.org/articles/79887 | Fig. 5B | sugar GRNs (Gr5a) | Roundup | excited (+1) | |
| 6 | franconville2018_056 | https://elifesciences.org/articles/37017 | Fig. 4 and Fig. 4—figure supplement 1 (values from the authors' released data) | P-EN2 (PEN_b(PEN2):22) | P-EN1 (PEN_a(PEN1):20) | no response (0) | |
| 7 | shiu2022_033 | https://elifesciences.org/articles/79887 | Fig. 3B (and 3A schematic) | bitter taste on proboscis (model: bitter GRNs) | Bract | no response (0) | |
| 8 | franconville2018_030 | https://elifesciences.org/articles/37017 | Fig. 4 and Fig. 4—figure supplement 1 (values from the authors' released data) | Delta7 (Delta7:42) | PF-LCre (PFL1:14) | no response (0) | |
| 9 | franconville2018_005 | https://elifesciences.org/articles/37017 | Fig. 4 and Fig. 4—figure supplement 1 (values from the authors' released data) | GL-N1 (GLNO:4) | L-Ei (ER1:29) | excited (+1) | |
| 10 | franconville2018_023 | https://elifesciences.org/articles/37017 | Fig. 4 and Fig. 4—figure supplement 1 (values from the authors' released data) | CreL-N2 (LNO1:4) | P-F3N2v (PFNv:21) | no response (0) | |

Tips:
- Franconville rows: the interactive site lets you click a pair and see its traces and whether it was significant. Rows marked "no response" are pairs the paper did not find significant (p < 0.01 vs controls).
- Shiu & Sterne 2022 "taste" rows come from Fig. 3B, where the fly's proboscis was touched with sugar, water or bitter solution.
