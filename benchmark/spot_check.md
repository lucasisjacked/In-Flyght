# Spot check (Phase 4, step 4)

Ten benchmark rows picked at random (pandas `sample`, `random_state=20261124`) from the usable rows of `benchmark/experiments.csv`, plus 8 flagged rows. **Done 2026-11-26.**

**How it was checked.** Lucas downloaded the published PDFs (Franconville 2018, Shiu & Sterne 2022, Hampel 2015: article + figures) and each row was compared with the published figure and legend. Shiu 2024 rows were checked against the published text (PMC11446845) and the fly counts in its Supplementary Table 9. Each check below says what was looked at.

**Result: 10 of 10 random rows OK.** The rule set before checking was "0–1 wrong: fix and go on; 2 or more: check 10 more random rows", so no second sample was needed.

| # | exp_id | Figure checked | Activated | Recorded | Benchmark says | Result |
|---|---|---|---|---|---|---|
| 1 | franconville2018_024 | Fig. 4—figure supplement 1 (matrix) | Delta7 | E-PG | inhibited (−1) | **OK**: dark blue cell (signed distance about −0.32) |
| 2 | shiu2022_032 | Fig. 3B | water on proboscis | Bract | no response (0) | **OK**: water trace flat, area near 0 (sugar is the only response) |
| 3 | hampel2015_003 | Fig. 6C | aJO (zones C/E) | aDN1 | excited (+1) | **OK**: clear sustained rise; text lists aDN1 among the significant responses |
| 4 | franconville2018_018 | Fig. 4—figure supplement 1 | P-F3N2d | PF-LCre | no response (0) | **OK**: pale cell, about 0.01 |
| 5 | shiu2022_001 | Fig. 5B | sugar GRNs (Gr5a) | Roundup | excited (+1) | **OK**: response at each light pulse, area 0.8–2.3 |
| 6 | franconville2018_056 | Fig. 4—figure supplement 1 | P-EN2 | P-EN1 | no response (0) | **OK**: pale cell, about 0.03 |
| 7 | shiu2022_033 | Fig. 3B | bitter on proboscis | Bract | no response (0) | **OK**: bitter trace flat |
| 8 | franconville2018_030 | Fig. 4—figure supplement 1 | Delta7 | PF-LCre | no response (0) | **OK**: pale cell, about 0.04 |
| 9 | franconville2018_005 | Fig. 4—figure supplement 1 | GL-N1 | L-Ei | excited (+1) | **OK**: light tan cell, about +0.10 (weak excitation) |
| 10 | franconville2018_023 | Fig. 4—figure supplement 1 | CreL-N2 | P-F3N2v | no response (0) | **OK**: pale cell, about 0.02 |

## Flagged rows

| exp_id | What was in doubt | Evidence | Decision |
|---|---|---|---|
| hampel2015_004 | aJO → aDN2 response called "weak" | Text: "We detected significant calcium responses in aBN1, aBN2, and aDN1 … but only a weak response in aDN2 even with high-intensity red light (Figure 6D)"; Fig. 7 draws JO → aDN2 as a dashed "weak and/or inconsistent" connection | **Excluded** (usable = no), same as aBN2 → aBN1 |
| shiu2022_004 | sugar GRNs → G2N-1 only implied by the text | Fig. 5C: strong response to Gr5a activation (area about 3), unchanged with Gr66a added, none to Gr66a alone | **Usable, +1** |
| shiu2024_001 | JO-CE → aBN1 | Published text: "JO-CE activated aBN1 robustly, but JO-F neurons did not (Fig. 5h)" | **Usable, +1**; panel is Fig. 5h in the published paper |
| shiu2024_002 | JO-F → aBN1 | Same sentence | **Usable, 0** |
| shiu2024_003 | Ir94e + 50 mM sucrose | Text: activation "was sufficient to inhibit the proboscis extension to 50 mM sucrose"; Supp. Table 9A: 24/26 → 3/26 flies extended (Fisher p < 0.001) | **Usable, −1** (Fig. 3e) |
| shiu2024_004 | bitter + 50 mM sucrose | Same sentence; 26/30 → 3/30 (p < 0.001) | **Usable, −1** (Fig. 3d) |
| shiu2024_005 | Ir94e + 1 M sucrose | Text: "but Ir94e activation did not (Fig. 3e)"; 25/26 → 20/26 (Fisher p = 0.099, not significant) | **Usable, 0** |
| shiu2024_006 | bitter + 1 M sucrose | Text: "Optogenetic bitter activation eliminated consumption of 1 M sucrose (Fig. 3d)"; 30/30 → 5/30 (p < 0.001) | **Usable, −1** |

## Checks beyond the sample

Because the PDFs covered whole figures, more rows were checked than the sample required:

- **All 46 usable Franconville rows** against Fig. 4—figure supplement 1. Cell colors were read from the rendered page and mapped through the colorbar (scratch script, not committed). Every +1/−1 row has the same sign in the matrix (23 of 23). Every 0 row is near zero (signed distance −0.05 to +0.055, against ≥ 0.048 in size for ±1 rows). Correlation with the benchmark's `outcome_size` is 0.87. Significance itself is only marked in Fig. 3D, as unlabeled circled points, so the benchmark's significance flags still come from the authors' released data.
- **All 30 Shiu & Sterne 2022 taste rows** against Fig. 3B (including Usnea responding only to water and Phantom to both water and sugar). Note: the Fig. 3 legend text has the colors swapped ("water (green), sugar (blue)"); the axis labels on the area plots settle which is which.
- **All Shiu & Sterne 2022 optogenetic rows** against Fig. 5B,C and Fig. 3—figure supplement 1A. Two rows were **added** from that supplement panel: water GRNs → Fdg (0) and bitter GRNs → Fdg (0).
- **All Hampel 2015 rows** against Fig. 6 and its text.
- **Shiu 2024 Fig. 2 screen (106 new rows)** come straight from Supplementary Table 3. Check against the paper's text: 14 cell types have non-zero extension, matching "10 of 11" predicted plus 4 of 95 not predicted; the cell types the text names as causing extension (Phantom, Tentacular, Usnea) are +1. Lucas did not spot-check these rows individually.
