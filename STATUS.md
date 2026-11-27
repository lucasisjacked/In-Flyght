# STATUS

Notes on where the project stands.

Last updated: 2026-11-26 (end of session 3)

## Session 3 (2026-11-26): literature search for benchmark round 2 and Part 2 parameters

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
- **Phase 4 (benchmark): done.** 229 rows, 200 usable (+1: 47, 0: 139, −1: 14). Spot check done (`benchmark/spot_check.md`). **Split frozen 2026-11-26** (`benchmark/split.csv`, seed 2): 132 train (29 / 94 / 10 for +1 / 0 / −1), 68 test (18 / 45 / 4).
- **Phase 5 (weight-correction model): not started.** Lucas said to stop after freezing and start Phase 5 in a new session. Nothing has been scored yet, on train or test.
- **Phase 6: not started.**

Plan doc checklist (artifact): Data script, Reproduction, Fast simulator, Sensitivity, Benchmark = Done; GitHub repo = Done.

**Repo location:** GitHub `lucasisjacked/FlightCheck` (moved and renamed from `pkqv8s4w6w-cmyk/RankedLife`). **Private** as of 2026-11-26 (checked through the GitHub search API). PR #1 (the old Ranked Life app) is closed; its branch `ranked-life-gamification-akdmfg` still exists and only Lucas can delete it (the proxy blocks branch deletes).


## Session start checklist

```bash
git clone https://github.com/lucasisjacked/FlightCheck.git && cd FlightCheck
pip install --break-system-packages -r requirements.txt
bash scripts/get_data.sh     # ~1 min: Shiu repo, FlyWire annotations, benchmark sources, neuron table
nproc; free -h               # session 1: 2 cores, 7.8 GB; session 2: 4 cores, 15 GB; no GPU
```

All simulation outputs are committed (`results/spikes/` for Brian2, `results/phase2/`, `results/phase3/sweeps/`). Every runner skips work already saved.

## Next steps: Phase 5, in order

The plan was approved by Lucas on 2026-11-26 (session 2). The decisions below are his and are fixed. Write them into `results/phase5/protocol.md` and **commit it before any score is computed**.

1. `src/sim_fast.py`: optional **background input** for readout neurons, pre-generated per neuron from the trial seed (CSR arrays of event steps, numpy Generator), kick size `w_bg` added to v, normal refractory period. With the default (no background) the code path must stay unchanged. Check: rerun `sugarR_v783` with seed `base_seed + 7` (see `src/phase2_check.py`), and the rates must equal `results/phase2/rates_fast_sugarR_v783.parquet` exactly. Shiu's own Poisson input can't be reused: it adds w_syn × f_poi = 68.75 mV per event and forces a spike whatever the inhibition.
2. `scripts/phase5_background_calibration.py`: kick 2 mV; find the rate that makes an isolated model neuron fire 10 Hz. Also check on a toy two-neuron net that inhibitory input lowers it.
3. `results/phase5/protocol.md` (commit before scoring):
   - Stimulation: Shiu Poisson input at 150 Hz for 1 s, whole v783 brain, for every row: optogenetic, taste, and the Fig. 2 screen alike. (Shiu used 50 Hz for his own Fig. 2 confusion matrix; we keep 150 Hz everywhere to keep one rule.) Two-input rows put the second set on `exc2` at 150 Hz. Shiu 2024 sucrose rows: sugar at 50 Hz = 50 mM, 200 Hz = 1 M; Ir94e or bitter at 150 Hz.
   - Control = the same run without the stimulus. For interaction rows (X + sugar vs sugar), control = sugar alone.
   - Background drive on every neuron of the row's readout type, in both stimulus and control runs, identical trains (same seeds).
   - Readout = mean rate over the readout type's neurons per trial. Δ = stimulus − control, paired t-test over 30 seed-matched trials. +1 if Δ ≥ 2 Hz and p < 0.01; −1 if Δ ≤ −2 Hz and p < 0.01; else 0 (also 0 when every trial difference is exactly 0).
   - Score = balanced accuracy (mean recall over classes present) + confusion matrix + per-paper numbers; usable == yes rows only.
   - Test set: scored once per model, after fitting is finished and committed. At most two fitted models on test, both named in the protocol first. Compare with a bootstrap over split groups plus a sign test on rows where the two models disagree. With 68 test rows (only 4 of them −1), power is limited, and a difference within noise is reported as no improvement.
4. `src/score.py` (readout rule, balanced accuracy, test lock: `--test` needs `benchmark/split.csv`, logs to `results/phase5/score_log.csv`, refuses a second test call per model id) and `scripts/phase5_score_test.py` (synthetic cases: +2.5 Hz with small p → +1; +1.1 Hz → 0; −3 Hz → −1; all-zero → 0; a hand-worked balanced accuracy; test lock).
5. `src/weights.py` on top of `EdgeTable` (`src/sensitivity.py`). Five parameters with bounds from Phase 3:
   - global scale ∈ [0.75, 1.2]
   - GABA scale ∈ [0.25, 4]
   - glutamate scale ∈ [0.25, 4]
   - count exponent a ∈ [0.5, 1.25], normalized so total |weight| equals Shiu's
   - weak-connection (≤ 2 synapses) scale ∈ [0, 2]

   Prior penalty λ·Σ(log scale)² + λ·(a − 1)², with λ fixed in the protocol.
6. `src/predict.py`: rows → unique conditions; whole brain or cached subcircuits (`src/circuits.py`, precompute kept-edge indices); 4 worker processes. Use subcircuits for fitting only if they give the same sign as the whole brain on every train row at Shiu's weights.
7. `src/fit.py`: CMA-ES (`cma`, pin it in requirements.txt), train rows only, 10 seed-matched trials. The loss is class-balanced: +1 rows relu(2 − Δ), −1 rows relu(Δ + 2), 0 rows relu(|Δ| − 2), plus the prior and a large penalty if any condition has more than 5,000 active neurons. Save the CMA state every generation in `results/phase5/fit_state/`. Time one objective evaluation first, then set the budget.
8. Runs: Shiu baseline on train (whole brain, 30 trials) → `results/phase5/baseline_train.csv`; fit; fitted on train; then test once each → `results/phase5/test_scores.csv`; `results/phase5/README.md` reports whatever the result is.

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

- **Pick split option (a) or (b) for round-2 rows** (see Session 3 above).
- **Download the round-2 PDFs** in `benchmark/download_list_round2.md` (Group 1 and 3A first).

- **Delete the old `ranked-life-gamification-akdmfg` branch** (GitHub → Branches → trash icon). PR #1 is already closed. Backup was sent to him.
