# STATUS

Notes on where the project stands.

Last updated: 2026-12-02 (session 6: 39 C papers read, figure pass on the flagged rows, round 2 now 749 benchmark rows, combined CSV `benchmark/round2/round2_all.csv`)

## Session 6 (2026-12-02): C papers, figure pass, combined CSV

- **Branch:** `round2-extraction-session6` (from main 61b4e77). Lucas approved push to a branch in chat; main untouched. Nothing is public.
- **C papers read:** the 39 unread C papers went through the same trimmed-text method (verbatim quotes, `validate_one.py`, `check_quotes.py`, `merge_batches.py`; 5 batches, about 183–218k tokens per batch of 7-8). Result: **5 papers gave rows** (Gordon & Scott 2009: 2, Lehnert 2013: 4, Frank 2017: 9, Siju 2020: 4, Pacheco 2021: 2 = 21 rows), **26 gave Part 2 only** (108 parameter rows), **8 rejected** (no usable data, larval, or atlas/anatomy only). Of the 21 rows: 3 yes, 12 check, 6 no (after the figure pass).
- **Totals now:** `papers_checked.csv` 166 papers (95 rows, 57 part2 only, 13 rejected, 1 needs file); `rows_part1.csv` **749 rows**: include yes 253 (+1: 166, 0: 46, -1: 41), check 415, no 81; `part2_parameters.csv` 722 rows (activity dataset 201, transmitter/receptor 179, synaptic strength 131, membrane 101, opto drive 78, gap junctions 32). All 504 quotes are found in the paper text; 246 rows have no quote (PR #7's paraphrase-only rows, the figure-read rows, a few others).
- **Figure pass** (`tools/apply_figure_pass.py`, log in `figure_pass_log.csv`): I rendered the PDF pages with `pdftoppm`, looked at the figure panels, and wrote the result into the rows. These rows have `notes` starting `FIGURE READ 2026-12-02` and no quote: the sign is my reading of the graph, no effect size is recorded. **They are not independently checked; include them in Lucas's spot check.** Resolved: Root 2008 (+1), Fujiwara 2022 (+1), Kim 2025 LHN2 (+1), Liang 2019 EB-R2 (+1; 3 new clock-neuron 0 rows, check), Bidaye 2020 (LC10, LC16, LC17 0; LC11 has two lines that disagree), Li 2025 (+1, starved vs refed), Yaksi & Wilson 2010 (+1), Cohn 2015 (4 pooled rows replaced by 16 per-compartment rows, F01-F16: 12 yes, 4 check by their trend notes), Siju 2020 and Pacheco 2021 (no: the figures show regression coefficients or mixed ROIs, not one sign). Part 2: Joesch 2008 resting potential confirmed as -45 mV (-55 mV corrected); Taisz 2023 ED50 values assigned by matching the printed RSE (ORN 2.2, lPN 2.4, lvPN 1.5 mm).
- **Not resolved by the figure pass:** Tanaka & Clark 2020 (needs Fig. S5C in the supplement, Document S1), Frank 2017 rows 003 and 004 (Fig. 3J; only the PMC web page was read, the PDF PMC5600489 is not in `FlightCheck_papers`), supplement-only checks listed in `figure_pass_log.csv` (Yaksi & Wilson, Huang 2010, Liang 2013, Hong & Wilson, Awata 2019, Siju 2020), Marin 2020 Table 1 transmitter column (garbled text; lineage-based predictions, not measurements), Clemens 2015 Table 1 (Part 2 only). `Zhang_SX_2025_Nature`: the candidate list's own DOI is the mouse paper, so no fly paper is missing unless Lucas knows which one was meant. `Turner_Evans_2021` is a correction notice only. Pulver 2009 (PMC2694103, `J00071-9.pdf`) still not downloaded.
- **Combined CSV:** `benchmark/round2/round2_all.csv` (built by `tools/build_combined_csv.py`): 1,637 lines = 749 benchmark rows + 722 parameter rows + 166 paper-log lines, with a `record_type` column. `stim_flywire_ids`, `readout_flywire_ids` and `mapping_confidence` are present and **empty**: rows carry the driver line or cell-type name the paper gives, not FlyWire v783 IDs. Mapping is a later step (below). `needs_figure.csv` from session 5 was renamed `needs_figure_session5.csv` (stale now).
- **Rules still in force:** no `--test` call on any model; no round-2 row has been mapped, split or seen by any model; round-2 rows need their own frozen split before any fitting.
- **Bug fixed on the way:** `apply_figure_pass.py` crashed once while writing and truncated `rows_part1.csv` to 471 rows; I restored the three CSVs from the session-5 finals, re-merged, and made the writer atomic (temp file, then rename). Counts were re-verified after.

## Session 5 (2026-11-30): round-2 extraction, new approach

- **Why:** Lucas reported the old way didn't scale: one chat took over an hour per paper reading whole PDFs, and parallel readers used up his 5-hour limit before finishing one. New approach: a script does the mechanical part, and row extraction reads only short per-paper snippets (figure legends + Results sentences), not whole PDFs or figure images.
- **`scripts/literature/extract_text.py`** (no model, no extra packages; needs `pdftotext`). Lucas OK'd running this one on his PC (11/30), so it runs in a local Linux machine (his folder is mounted at `$HOME/mnt/FlightCheck_papers`), not in the cloud machine. 46 s for all 168 sources. Rerun: `cd $HOME/mnt/FlightCheck_papers && python3 extract_text.py` (skips PDFs already done; `--force` redoes all).
- **Outputs, on Lucas's PC only** (paper text is copyrighted, so not in the repo): `FlightCheck_papers/text/<stem>.txt` (full text, pages split by form feed, for checking quotes), `snippets/<stem>.md` (legends that mention activation/recording + Results sentences with activation and response terms, with page numbers), `screen.csv`, `extract_log.txt`. A copy of `screen.csv` (keyword counts only) is in the repo as `benchmark/round2_screen.csv`.
- **Screen result:** 168 sources (161 PDFs in `pdfs/` + 7 PMC `article.html`). Categories (keyword counts, not a judgment of the paper): A likely 94, B maybe 29, C unlikely 44, X no text 1. Snippet text: A 873k characters, B 129k (about 2–3k tokens per A paper). `round2_screen.csv` is sorted A → B → C, then by inhibition + no-change term counts, which is the suggested reading order.
- **Known issues:** `pdfs/nihms974276.pdf` is a duplicate of `Jeanne_2018_Neuron.pdf` (same text; skip it). `Turner_Evans_2021_Neuron_correction_notice_only` has no content. Legends weren't split out for `Falt_2026_bioRxiv`, `Alpert_2020_Curr_Biol`, `Mauss_2014_J_Neurosci` (the layout runs legends into body text); their Results sentences are still in the snippets and the legends are in `text/`. Six papers mention larvae a lot (`larval_flag`): Mohammad 2017, Jones 2025, Randel 2025, Eschbach 2025, Talay 2017, Diao 2015; check the experiment is in adults before taking a row. A C category doesn't prove a paper has no rows. All 167 real text files checked: no scanned or garbled extraction.
- ~~**Next (round-2 rows):** continue in `round2_screen.csv` order~~ Superseded by the trimmed-text run below (done later the same day). Still true: round-2 rows need cell type → FlyWire matching and their own frozen split before any model sees them.
- **PR #7 (another session, merged 11/30) already started round-2 extraction**: 14 antennal lobe papers, 213 rows, in `benchmark/round2/` (`rows_part1.csv`, `part2_parameters.csv`, `papers_checked.csv`; rules in `tools/the extraction rules`; `tools/validate_one.py` and `tools/addrows.py` / `addp2.py` assume the layout `/home/user/work/{index.json,rows_part1.csv,papers_checked.csv,part2_parameters.csv,batch_out/}`). Its `batches.json` groups all papers by area for readers; only the 14 in `papers_checked.csv` are done. Its STATUS.md wasn't updated. Its 213 rows have paraphrased evidence only, so `check_quotes.py` can't check them; they rely on Lucas's spot check.
- **Pilot (session 5), 5 papers in about 5 minutes:** Mauss 2014, Hattori 2017, Jacobs 2024, Inada 2017, Hong & Wilson 2015, read from snippets plus a few targeted greps in `text/` (no parallel readers, no figure images). 25 rows: 17 include yes (+1: 10, −1: 5, 0: 2), 6 check, 2 no; plus 7 Part 2 rows. Same format and tools as PR #7. Rough cost about 6–8k tokens per paper (snippet 3–5k + greps + writing), not measured exactly.
- **`benchmark/round2/tools/check_quotes.py`** (new): every "double-quoted" phrase in a row's evidence must appear in `text/<paper_key>.txt` (ignores case, spacing, punctuation, line-break hyphens). Run on Lucas's PC: `python3 check_quotes.py rows_out/*.json`. Pilot: 26 of 26 quotes found. From now on each row's evidence carries a short verbatim quote (under 15 words) with page number so it can be checked.
- Per-paper JSONs for the pilot are on Lucas's PC in `FlightCheck_papers/rows_out/`; the combined CSVs in the repo include them (238 rows total).
- **GitHub:** the 11/30 session could not push (permission check refused twice); its work was saved as a patch in `FlightCheck_papers/session5_results/`. Session 6 (12/02) re-applied it by hand (new files only; the patch did not apply cleanly) and pushed.

### Session 5, later 11/30: trimmed-text run on every A/B paper

- **Why the change:** snippets missed things (3 of the 5 pilot papers needed greps in the full text). New pipeline: `scripts/literature/trim_text.py` (no model) cuts each paper to abstract + Results + all figure legends + the Methods paragraphs about stimulation/recording (references, Introduction, Discussion and the rest of Methods removed; median 35k characters, about 9k tokens; 6.0M of 13.8M characters kept over all 168). Readers read that, one batch of papers each, and write one JSON per paper. Outputs on Lucas's PC in `FlightCheck_papers/trimmed/` and `trim_report.csv`; `bundle_for_cloud.tgz` is what was copied to the cloud machine.
- **Bug fixed in `extract_text.py`:** NIH author manuscripts print "Author Contributions" on page 1, which switched the reader into "references" for good, so 17 papers (mostly Nature) lost their main text in the snippets. Headings for author contributions, acknowledgements and supplementary information now skip only a short block (`walk()`, `ADMIN_CHARS`). Three papers changed screen category (Wang 2020 B→A, Lyu 2022 and Frank 2015 C→B). `screen.csv` was regenerated (A 95, B 30, C 42, X 1); the old one is `screen_before_admin_fix.csv`. The repo copy `benchmark/round2_screen.csv` is from before the fix.
- **Reading rules:** the extraction rules. Every row needs a verbatim quote (under 15 words, with page) in `evidence`; a row that only a figure can settle gets `include = check` and `NEEDS FIGURE p<N>` at the start of `notes`. Readers read trimmed text only, no PDFs or images.
- **Run:** 108 unread A/B papers in batches of 6, 3 and 8 papers (two at a time). Then a second read of the 19 papers done earlier (the 5 pilot papers and PR #7's 14): `tools/compare_recheck.py` finds rows the first read missed, `tools/add_recheck_rows.py` adds them as `<paper_key>_R01...` with notes starting `RECHECK:` (61 rows added; old rows unchanged). `tools/merge_batches.py` merges a finished batch into the CSVs (validates first; skips papers already logged).
- **Result:** `papers_checked.csv` has 127 papers (90 rows, 31 part2 only, 5 rejected, 1 needs file). `rows_part1.csv` has **706 rows**: include yes 229 (+1: 149, 0: 43, −1: 37), check 407, no 70. `part2_parameters.csv` has 614 rows (activity dataset 154, transmitter/receptor 150, synaptic strength 115, membrane 92, opto drive 77, gap junctions 26). All 485 quotes in the rows that have one are found in the paper text (`check_quotes.py`); 222 rows have no quote (PR #7's 213 paraphrase rows plus 9 mostly figure-only rows). These are not mapped to FlyWire, no split is frozen, and no model has seen them.
- **Most rows are `check`** (407 of 706): the stimulus is often a driver line that labels several cell types, a feeding event or a generic odor, the readout is a pooled or unnamed set, the result is silencing, or only a supplement shows it. Which `check` rows to use is a decision for Lucas before FlyWire mapping.
- **Cost, measured:** about 215–255k tokens per batch of 6–8 papers (about 30–40k per paper; batches of 3 cost more per paper, about 55k, because each reader re-reads its instructions). That is about 4 times the first estimate. Seven batches in a row used up Lucas's 5-hour limit (about 3 pm; reset 6:10 pm); no work was lost because each paper is saved when finished. The C papers (42) are not read yet; about 1.3M tokens if run the same way.
- **Needs a figure or file:** `benchmark/round2/needs_figure.csv` lists 12 rows (page and what to look for). Tanaka & Clark 2020 is `needs file` (Fig. S5C). Other papers list supplement-only checks in their row notes (for example Yaksi & Wilson Figs S1, S3, S4; Huang 2010 Figs S3, S4; Liang 2013 Figs S2, S5, S6; Hong & Wilson Suppl. Table 1; Awata 2019 SI Figs S3H and S6G).
- **Known issues to resolve at the spot check:** (1) Second-read rows can duplicate an earlier row written with different wording (e.g. "a/b" vs "alpha/beta" Kenyon cells); dedupe by stimulus, readout and sign after FlyWire mapping. (2) Where the first and second read disagree, both are kept: Mauss 2014 T4/T5 → LPTC (first read +1 only; second read adds the delayed −1 hyperpolarization), Liang 2013 vlpr/iPN rows (first read +1, second read −1 or 0), Yaksi & Wilson 2010 eLN rows in the mutant. (3) `Joesch_2008_Curr_Biol` Part 2 resting potential was stored as −45 mV because the text extraction turned the minus sign into a "2" (`245 mV`); check page 2 of the PDF. Also lost minus signs: Turner-Evans 2020 p-values, Ribeiro 2018 degree signs. (4) Liang 2019 rows 001 and 002 were set to `check` by hand (sign taken from the abstract, not the text). (5) `Zhang_SX_2025_Nature`: the file is a mouse hypothalamus paper, not a fly paper; logged as rejected. The intended paper is still missing. (6) Salman 2026 and Pool 2014 have small text/legend/Methods mismatches (serotonin dose, MN11 driver NP543 vs NP534), noted in their Part 2 rows. (7) Taisz 2023 Fig. 2D–F panel labels in the legend don't match the text, so the three ED50 values can't be assigned with certainty.
- **Four larval-flagged papers** were checked for adults: Jones 2025, Randel 2025, Eschbach 2025 and Mohammad 2017 are larval or tool papers and were rejected. Talay 2017 and Diao 2015 are in the C list.
- **Not done:** the figure-only second pass (12 rows), C papers, Part 2 from the second read (not merged), cell type → FlyWire matching, the round-2 split, Lucas's 10-row spot check (include some of PR #7's paraphrase-only rows and some `check` rows), and a push to GitHub (still refused).

## Session 5 (2026-11-28): Phase 7 version 1

- **Branch:** `beautiful-ptolemy-8wvyda`, which includes everything from `blissful-meitner-wywof6` (Phase 5 and the Phase 7 plan). GitHub says the repo moved to `lucasisjacked/In-Flyght`; the old URL still redirects, the remote was not changed.
- **Protocol first:** `results/phase7/protocol.md` was committed (99f9411) before any Phase 7 fit or score. It lists what had been run before it (reach analysis, surrogate gate, timing, synthetic tests) and fixes every number.
- **Reach analysis** (`src/reach.py`, `results/phase7/reach.csv`): every one of the 200 usable rows has its readout within 3 connections of the stimulated neurons (1 hop: 78, 2: 111, 3: 11). 122 rows have no direct connection (86 train, 36 test). 110 of 200 are behavior-only rows, 35 are in food-deprived flies. Only 2 duplicate cell-type pairs exist across papers, and one of them disagrees (Ir94e + sugar → MN9, −1 vs 0).
- **Surrogate gate failed:** the rate model agreed with the spiking model on 116 of 133 train rows (87.2%; gate 90%), so by the plan tier 3 (hundreds of region/class/type scales) is dropped. Not tuned to pass.
- **Built:** `src/weights7.py` (11 weight knobs; defaults give Shiu's weights bit for bit), `src/loss7.py` (smooth loss equal to 1 − balanced accuracy when sharpened, class- and paper-balanced), `src/predict7.py` (adds a stimulus-rate factor per method class), `src/fit7.py`, `src/cv7.py`, `scripts/phase7_run_chain.sh`. Checks: `scripts/phase7_checks.py`, `scripts/phase7_loss_test.py`.
- **Not built:** spike-frequency adaptation, membrane parameters, whole-brain background, readout mapping, gap junctions, receptor identity, any Phase 6 row. No tier ablation.
- **Runs:** `bash scripts/phase7_run_chain.sh` fits three leave-one-paper-out folds, writes `results/phase7/cv_summary.json`, then fits `v1_final` on all 133 train rows. It resumes from `results/phase7/fit_state/` and commits after each step. Test set untouched; `src/score.py` does not accept `phase7_v1`.
- **PDFs:** `FlightCheck_papers` is listed in Remote Control but his computer doesn't serve it to cloud sessions (`not_available`). Google Drive works instead: PDFs there are readable from a cloud session (`read_file_content` returns the text and figure legends, not the figure images).
- **Round 2 first pass (21 papers, 4 helpers), then stopped:** Lucas said another session will extract all the rows, so extraction here was stopped. Output: `benchmark/round2_rows.csv` (18 verified benchmark rows from Dolan 2018, Guo 2018, Kohl 2013, Sayin 2019, Sun 2022; 19 lines with the header), `round2_rows_review.csv` (1 held-back row: a Guo 2018 zero inferred from "only X responded"), `round2_params.csv` (82 parameter rows), `round2_rejected.csv` (51 entries). Rules: `benchmark/round2/EXTRACTION_SPEC.md`; checker: `src/round2_verify.py` (confirms each evidence quote is in the saved paper text; it can't confirm the sign or cell types). 18 parameter rows (Cao 2008, Joesch 2008, Schnell 2017) come from text a helper re-typed, so their quote check isn't independent. None of these rows are mapped to v783 or split; they are not part of any Phase 5 or Phase 7 train or test set.
- **Drive contents:** of 247 PDFs synced at the time, only about 21 were fly-circuit papers; the rest were unrelated Cell Press articles. `benchmark/drive_inventory*.csv` (local, git-ignored) lists them. 495 more files were still uploading. The `PIIS0896627321002828` file (Turner-Evans 2021) is only a correction notice, so the real paper was not in Drive yet.

## Session 4 (2026-11-27)

- Lucas decided not to test any model yet: not `shiu`, not `fit5` (global bound 0.75), not `fit5_low` (bound 0.6), not the Phase 7 model. He will train all of them first and test them all at the same time. **Run no `--test` call until he says so.**
- This branch (`blissful-meitner-wywof6`) merges PR #3 (Phase 5) with main (PR #4, round 2 search).
- `fit5_low` finished: 25 generations, fit loss 1.401 → 1.351, fitted global 0.633 (not at its 0.6 bound), GABA 1.00, glutamate 0.88, count exponent 0.85, weak 0.96 (`results/phase5/fit_result_low.json`). **Train balanced accuracy 0.705** (+1 22/29, 0 71/94, −1 6/10; `results/phase5/fit5_low_train.csv`), below `fit5` (0.727) and Shiu (0.829). By count it's right on the most train rows of the three (99 vs 97 vs 96 of 133), but it loses a 4th −1 row (shiu2024_006, on top of franconville2018_058, shiu2024_003, shiu2024_004 that `fit5` already lost). Same pattern as `fit5`: a quieter brain trades inhibition rows for 0 rows. Test set not touched.
- **Phase 7 plan written** at Lucas's request ("as close to the ceiling as possible"): `results/phase7/plan.md`. In short: measure what's out of reach first; knobs in tiers, each kept only if leave-one-paper-out cross-validation says it helps (transmitter scales with signed knobs for dopamine, serotonin and octopamine, which Shiu's model makes excitatory; transmitter-confidence discount; receptor identity if Phase 6 finds expression data; pooled pathway scales; stimulus strength per method; adaptation); a smooth loss that equals 1 − balanced accuracy in the limit, class- and paper-balanced; a surrogate rate model to fit many knobs, gated against the spiking model; top candidates rescored on the whole brain before picking; optional ensemble. Numbers marked *(proposed)* there get fixed in `results/phase7/protocol.md` before any Phase 7 score.
- the search brief updated for Phase 7: asks for effect sizes and stimulation details, puts −1 rows first, and fixes the nonexistent "Dhanasiri et al. 2023" (it's Deere et al. 2023).
- Lucas's question this session: `fit5` was right on more train rows than Shiu's weights (97 vs 96 of 133) but scored lower, because balanced accuracy weights each −1 row about 9× a 0 row and `fit5` lost 3 of them.

## Benchmark round 2 literature search (2026-11-26, a separate session also called session 3, PR #4)

Lucas asked for every usable source for more benchmark rows (search brief: activate a named neuron type, record another named brain neuron type, sign +1/0/−1) and for model-parameter measurements (synaptic strength, membrane properties, transmitter/receptor identity, gap junctions, opto drive, large activity datasets), plus a list of PDFs he must download.

- **348 candidate papers** in `benchmark/candidates_round2.tsv` (A 95, B 185, C 68 by priority; 252 benchmark-only, 64 parameters-only, 32 both). DOIs checked: first author and year match OpenAlex for all 348.
- **0 rows extracted.** Nothing has been read figure-by-figure yet.
- Access: 170 I can get myself with figures (115 publisher PDFs + 55 PMC PDFs via NIH's AWS bucket `pmc-oa-opendata`); 132 text-only on PMC; 35 not reachable from here but free for Lucas; 11 paywalled. Download list for Lucas: `benchmark/download_list_round2.md`.
- Workspace reach found this session: eLife CDN PDFs (including reviewed preprints, `-v1.pdf`), PLOS, Frontiers, EMBO, open-access nature.com PDFs, Europe PMC REST, NCBI E-utilities, OpenAlex, `pmc-oa-opendata.s3.amazonaws.com`. Blocked: Cell Press, J Neurosci, J Neurophysiol, PNAS, Science/Sci Adv, OUP (Genetics), Wiley, bioRxiv PDFs (HTTP 429), and the PMC website (reCAPTCHA; not bypassed).
- The "Dhanasiri et al. 2023" paper in the search brief doesn't exist; its DOI 10.7554/eLife.84856 is Deere et al. 2023 (fixed in `benchmark/candidates.md`).

**Decision needed from Lucas before any new row is used:** the split was frozen this morning. Options: (a) keep `benchmark/split.csv` as is and make all round-2 rows a second held-out test set (papers never seen in fitting); (b) re-freeze one combined split before any fitting (allowed, since nothing has been scored yet), replacing the current file. Don't fit or score anything on round-2 rows until he picks.

Next for round 2: read the SELF/SELF_PMC_PDF papers (A first), extract rows into `benchmark/sources/<paper>_rows.csv` with figure panels, map cell types to v783, then the PDFs Lucas attaches.

## Where things stand

- **Phase 0 (setup): done.**
- **Phase 1 (reproduce Shiu): done.** 7 experiments on v630 and v783; `results/phase1/README.md`.
- **Phase 2 (fast simulator): done.** Matches Brian2 on all 7 (r ≥ 0.9995); subcircuits within target at 3–4 hops; `results/phase2/README.md`.
- **Phase 3 (sensitivity): done.** 8 sweeps × 6 experiments, robustness tests, ranked influential connections, one-page summary; `results/phase3/README.md`.
- **Phase 4 (benchmark): done.** 229 rows, 200 usable (+1: 47, 0: 139, −1: 14). Spot check done (`benchmark/spot_check.md`). **Split frozen 2026-11-26** (`benchmark/split.csv`, seed 2): 133 train (29 / 94 / 10 for +1 / 0 / −1), 67 test (18 / 45 / 4). (Earlier notes said 132 / 68; that was a typo. The per-class counts and the file were always 133 / 67.)
- **Phase 5 (five global weight corrections): train side done, not tested.** Protocol committed before any score (`results/phase5/protocol.md`, e0566ac), with amendments 1–3. Shiu's weights on train: balanced accuracy **0.829** (+1 24/29, 0 62/94, −1 10/10). `fit5` (CMA-ES, 40 generations, train rows, 4-hop subcircuits): fit loss 1.84 → 1.40, but balanced accuracy on train **0.727** (+1 22/29, 0 68/94, −1 7/10). Fitted: global 0.751 (at its lower bound), GABA 1.13, glutamate 0.91, count exponent 0.80, weak 0.93. The loss rewards smaller misses; the score counts classes, and turning the network down flipped 3 of 10 inhibition rows to 0. `fit5_low` (global down to 0.6, warm start from fit5, amendment 2), finished in session 4: fit loss 1.351, train balanced accuracy **0.705** (+1 22/29, 0 71/94, −1 6/10); fitted global 0.633, GABA 1.00, glutamate 0.88, count exponent 0.85, weak 0.96. **The shiu test call was stopped by hand before it produced a score** (score_log status `crashed_before_score`). Lucas chose to keep the 67 test rows unseen for the next model. No test score exists for any model.
- **Phase 6 (more benchmark data): extraction mostly done, mapping not started.** 166 papers read; 749 benchmark rows (253 yes) and 722 parameter rows in `benchmark/round2/` (`round2_all.csv` has everything). Not mapped to FlyWire, no split, no model has seen them. Done when (plan): usable rows mapped with confidence, spot check passed, split frozen.
- **Phase 7 (model v2): planned, not started.** Plan: `results/phase7/plan.md` (session 4). Ends with one test of every model at once.
- **Phase 8 (write-up, walkthrough, Colab): not started.** Lucas writes the write-up himself.

Full plan for Phases 6–8: the plan doc (artifact "Fly Brain Synaptic Strength Project: Full Plan and Instructions"), the README phase table, and for Phase 7 in detail `results/phase7/plan.md`. Draft PR: lucasisjacked/FlightCheck#5 (includes all of #3).

### Test set: rules still in force

- The 67 test rows have never been scored. Keep it that way until a final Phase 7 model is fixed by cross-validation and named in a committed protocol. Then test every model at once (Lucas, 2026-11-27): `shiu`, `fit5`, `fit5_low`, `phase7`. Primary comparison `phase7` vs `shiu`; the others secondary, Holm-corrected (`results/phase7/plan.md`, section 7).
- `src/score.py --test` allows one call per model id (`shiu`, `fit5`, `fit5_low`); a call that never produced a score can be retried. Phase 7 models need their ids added to `TEST_MODELS` through a protocol amendment. Phase 5's protocol allows at most two fitted models on test; testing three needs that amendment to say why.
- New Phase 6 rows get their own frozen split before any model touches them.

**Repo location:** GitHub `lucasisjacked/In-Flyght` as of 2026-11-30 (earlier `lucasisjacked/FlightCheck`, before that `pkqv8s4w6w-cmyk/RankedLife`). PR #5 is merged into main. **Private** as of 2026-11-26 (checked through the GitHub search API). PR #1 (the old Ranked Life app) is closed; its branch `ranked-life-gamification-akdmfg` still exists and only Lucas can delete it (the proxy blocks branch deletes).


## Session start checklist

```bash
git clone https://github.com/lucasisjacked/In-Flyght.git && cd In-Flyght
pip install --break-system-packages -r requirements.txt
bash scripts/get_data.sh     # ~1 min: Shiu repo, FlyWire annotations, benchmark sources, neuron table
nproc; free -h               # session 1: 2 cores, 7.8 GB; session 2: 4 cores, 15 GB; no GPU
```

All simulation outputs are committed (`results/spikes/` for Brian2, `results/phase2/`, `results/phase3/sweeps/`). Every runner skips work already saved.

## Phase 5 notes

- Background drive: 109.8 Hz × 2 mV on every readout neuron gives an isolated neuron 10 Hz (`results/phase5/background_calibration.json`). All Phase 5 inputs are pre-generated per neuron from the trial seed (`Drive` in `src/sim_fast.py`); the default path still gives Phase 2's rates bit for bit (`scripts/phase5_sim_check.py`).
- Timing on 4 cores: whole-brain train evaluation at 10 trials ~520 s; on 4-hop subcircuits ~35 s. 132 of 133 train rows match the whole brain at L4, the last at L5 (`fit_circuits.csv`).
- Five train runs have 8,400–9,400 active neurons on the whole brain at Shiu's weights (E-PG → PFNd, E-PG → GB-Eo, gallinule, peahen, peacock), hence amendment 1. On subcircuits every run stays under 5,000.
- Shiu's model calls 29 rows −1 for 10 real −1 rows; 7 false −1s are Fig. 2 screen rows, where behavior can't show inhibition (open question for Lucas: score −1 as a match for 0 on behavior-only rows? only by amendment, before any test score).
- 10.2 M of the 15.1 M connections have ≤ 2 synapses.

## Phase 1 notes

- Simulator wrapper `src/sim_brian.py`: builds Shiu's network once per chunk, store/restore between trials, seeded trials, 10-trial chunks. Two workers at once run out of memory; run serially (~3.5 GB per v783 run).
- Shiu's `results/example/sugarR.parquet` is a 200 Hz run, not 150 Hz (`results/phase1/v630_check.md`).
- 5 v630 IDs mapped to v783 by wiring similarity (`results/phase1/id_map_v630_to_v783.csv`).

## Phase 2 notes

- **Brian2 discards synaptic input to a refractory neuron** (and in the step it spikes) because Shiu's equations mark g "(unless refractory)". The fast simulator copies this; `scripts/phase2_two_neuron_test.py` shows identical spike steps.
- Fast simulator: 0.3–2.6 s per whole-brain trial; network cached at `data/cache/net_<version>.npz` (git-ignored, rebuilt automatically).

## Phase 3 notes

- Runaway activity at 1.25–1.5× global weight; MN9 silent at 0.5×. Robust: sugar → MN9, Ir94e lowers MN9, JO-CE → aBN1. Fragile: water → MN9, bitter suppression (needs glutamate and GABA inhibition), JO-F not driving aBN1 (needs weak connections).
- Any sublinear or saturating synapse-count rule (normalized at 1 synapse) silences feeding; fit count rule and global scale together in Phase 5.

## Phase 4 notes

- Sources: Franconville 2018 (46 usable; authors' released data + FBbt mapping), Shiu & Sterne 2022 (35 usable), Hampel 2015 (7 usable; aBN2 IDs from eLife 108044 Supplementary file 16), Shiu et al. 2024 (112 usable: 6 rows from Fig. 3d,e and 5h, plus 106 from the Fig. 2 screen).
- Calibration: the published Shiu 2024 Methods say "We chose W_syn such that activation of sugar GRNs at 100 Hz resulted in roughly 80% of maximal MN9 firing." Sugar GRN → MN9 rows would be calibration rows (train only); there are none.
- Shiu 2024 published paper read on PMC (PMC11446845). PMC's supplementary-file link returns a reCAPTCHA page to scripts; the same xlsx downloads from Springer (URL in `scripts/get_data.sh`). Supplementary Table 3 = Fig. 2 screen (only experimental columns copied, `src/benchmark_shiu2024_screen.py`); Table 9A = PER counts behind Fig. 3d,e.
- Screen outcome rule is the paper's: any extension (fraction > 0 of 10 flies) → +1. That gives 14 of 106, matching the text's "10 of 11" + 4. Screen stimulus IDs come from Shiu's `sez_neurons.pickle`. 64 of its v630 IDs aren't in v783 and were mapped by wiring similarity (`benchmark/mappings/id_map_v630_to_v783_benchmark.csv`, median cosine 0.999, minimum 0.884).
- Split rule changes made before freezing (see `src/split.py` docstring): screen rows grouped one per cell type, other Shiu 2024 rows grouped by figure; per-class test share capped at 40% (seed 0 had put 10 of 14 −1 rows in test).
- Hampel 2015 is a single split group and landed entirely in test (7 rows).
- Lucas uploaded the eLife PDFs in session 2 (not committed). To get them again: https://cdn.elifesciences.org/articles/79887/elife-79887-figures-v3.pdf (Shiu & Sterne 2022), https://cdn.elifesciences.org/articles/08758/elife-08758-figures-v2.pdf (Hampel 2015), https://cdn.elifesciences.org/articles/37017/elife-37017-figures-v2.pdf (Franconville 2018); drop `-figures` for the article PDF.

## Numbers that matter

- v783 model: 138,639 neurons, 15,091,983 connections. v630: 127,400 neurons.
- Shiu's signs vs current annotations' top_nt: 95.4% agree.
- Only 11 of Shiu's 21 "sugar" neurons are sugar types under the 2026 retyping (annotations v3.2.0).
- MN9 = FlyWire `CB0701`; aBN1 = `SAD093`; aBN2 = CB1740, CB3129, CB1779 (one neuron each).

## Waiting on Lucas

- **Which `check` rows to keep (415 of 749)** before FlyWire mapping, so the mapping only covers rows he will use. Suggested start: map the 253 `yes` rows, then add `check` rows he approves.
- **10-row spot check** against the paper figures. Include some figure-read rows (notes start `FIGURE READ`), some PR #7 paraphrase-only rows and some `check` rows.
- **Files for the open items:** Tanaka & Clark 2020 supplement (Document S1, Fig. S5C); the Frank 2017 PDF (PMC5600489) for Fig. 3J; Pulver 2009 (PMC2694103, `J00071-9.pdf`); supplements for Yaksi & Wilson 2010, Huang 2010, Liang 2013, Hong & Wilson 2015 (Suppl. Table 1), Awata 2019 (SI), Siju 2020 (Figs S5E-F). Tell me which fly paper was meant for `Zhang_SX_2025_Nature` (the DOI on the list is a mouse paper).
- **Split for round-2 rows:** confirm they get their own frozen split (all-test and re-freezing are no longer options, see Session 3). Must be committed before any fitting.
- Decide how behavior-only rows (the Fig. 2 screen) score a -1 prediction (see Phase 5 notes). Must be settled before any test score.
- **Delete the old `ranked-life-gamification-akdmfg` branch** (GitHub -> Branches -> trash icon). PR #1 is already closed.
- Review and merge the session 6 branch `round2-extraction-session6` (ask me for a PR). Dedupe second-read rows after FlyWire mapping (see Session 5 known issues).
