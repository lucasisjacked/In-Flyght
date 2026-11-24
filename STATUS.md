# STATUS

Notes on where the project stands.

Last updated: 2026-11-24 02:08 CST (session 1, still running)

## Where things stand

- **Phase 0 (setup): done.**
- **Phase 1 (reproduce Shiu): done.** 7 experiments on v630 and v783 (sugar, water, sugar+bitter, sugar+Ir94e, all JO, JO-CE, JO-F); `results/phase1/README.md`.
- **Phase 2 (fast simulator): done.** Matches Brian2 on all 7 (r ≥ 0.9995); subcircuits within target at 3–4 hops; `results/phase2/README.md`.
- **Phase 3 (sensitivity): in progress.** Pair-influence ranking done (`results/phase3/pair_influence.csv`, `top_influential_pairs.csv`). Weight sweeps partly done: resume with `python3 src/sensitivity.py --max-minutes 9` (repeat until "remaining points: 0"), then `python3 src/phase3_figures.py`, then write `results/phase3/README.md` (one-page summary). Early finding: the model tips into brain-wide runaway activity at 1.25–1.5× Shiu's w_syn (active neurons ~450 → 11,000–17,000); at 0.5× MN9 goes silent.
- Phases 5 and 6: not started. Phase 5 also needs the frozen split (after Lucas's spot check).

**Repo location:** the project lives in the GitHub repo `pkqv8s4w6w-cmyk/RankedLife` (Lucas had it wiped and reused on 2026-11-23, after a backup of the old Ranked Life app was sent to him). The repo is **public** right now, against ground rule 9's keep-private-until-Phase-1 plan, because repo settings can't be changed from here (the proxy blocks settings writes and branch deletes). If it gets renamed to `flyconnectome-weights`, update the clone URL below.

## Session start checklist

```bash
git clone https://github.com/pkqv8s4w6w-cmyk/RankedLife.git flyconnectome-weights && cd flyconnectome-weights
pip install --break-system-packages -r requirements.txt
bash scripts/get_data.sh     # ~1 min: Shiu repo, FlyWire annotations, benchmark sources, neuron table
nproc; free -h               # was 2 cores, 7.8 GB RAM, no GPU
```

Simulation output (spike chunks) is committed under `results/spikes/`, so finished trials don't need rerunning. `bash scripts/run_phase1.sh` reruns only missing trials.

## Phase 1 details

**Simulator wrapper:** `src/sim_brian.py` builds Shiu's network once per chunk, resets it between trials with Brian2 store/restore, seeds each trial, and saves 10-trial chunks. Two parallel workers ran out of memory (6.5 GB), so trials run serially: about 6 s per trial on v783 at 150 Hz (3.4 GB peak).

**Step 1 result (v630 sugar):** see `results/phase1/v630_check.md`. The model matches Shiu's saved output to within trial noise (r = 0.9998, 96% of neurons within 2 SE, MN9 93.6 vs 93.3 Hz) **at 200 Hz**. Shiu's `results/example/sugarR.parquet` is a 200 Hz run, not the 150 Hz his notebook states. At 150 Hz our run matches the numbers his notebook printed in 2023 (13,658 vs 13,698 spikes/trial; 433 vs 433 active neurons). Brian2 2.5.1 (his version) gives the same result as 2.11.0.

**v630 → v783 IDs:** 5 IDs in Shiu's sets are missing from v783. Each was mapped by wiring similarity (cosine ≥ 0.993, runner-up ≤ 0.79, cell type consistent with its set): `results/phase1/id_map_v630_to_v783.csv`, script `src/map_v630_to_v783.py`. All Shiu sets copied from `figures.ipynb` are in `results/phase1/shiu_v630_sets.json`.

**Experiments (all 30 trials, 150 Hz, both connectomes):** `src/experiments.py` defines sugarR, waterR, sugarR_bitter, sugarR_ir94e, JON_all, JON_CE, JON_F on v630 and v783. Readouts: MN9 (feeding) and aBN1 (grooming). `src/phase1_summary.py` makes the per-experiment figures and CSVs once all runs exist.

**Done when (plan):** v630 sugar matches (done), ≥3 experiments on v783 with a figure each, every mismatch written down. Remaining: finish the run queue, run `python3 src/phase1_summary.py`, look at figures, write `results/phase1/README.md` with mismatches.

## Phase 2 details

- **Key finding:** Brian2 discards synaptic input to a neuron while it is refractory (and in the step it spikes), because Shiu's equations mark g "(unless refractory)". A first fast version without this fired 20–35% too fast downstream. `scripts/phase2_two_neuron_test.py` shows identical spike steps after the fix.
- Fast simulator: numba event loop, only updates neurons that have received input; whole-brain trial 0.4–0.8 s (Brian2 6–50 s). Network cached at `data/cache/net_<version>.npz`.
- Results: `results/phase2/fast_vs_brian.csv`, `results/phase2/subcircuits.csv`, figures `figures/phase2_*.png`.
- **Memory:** Brian2 on v783 uses ~3.5 GB; running a second big job alongside got the JON_all_v783 trials 20–29 chunk killed. Rerun it with `python3 src/sim_brian.py JON_all_v783` when nothing else is running.

## Phase 4 details

- `benchmark/candidates.md`: candidate papers and status.
- `src/benchmark_franconville.py` → `benchmark/sources/franconville2018_pairs.csv` (70 pairs) and `benchmark/mappings/franconville2018_types.csv`. Sign and significance follow the authors' own website code (signif1 = p<0.01; sign of integNorm at 20 pulses). 18 of 24 cell types map to FlyWire through FBbt synonyms; 46 non-self pairs have both types mapped (39 high confidence on both sides).
- `benchmark/sources/hampel2015_pairs.csv`: 9 pairs from Hampel et al. 2015 Fig. 6 (8 usable). aBN1 = FlyWire `SAD093` (Shiu's ID). aBN2, aDN1, aDN2 and the aJO-C/E group still need FlyWire mapping (try Eichler et al. 2024 eLife, grooming circuit in FAFB).
- Next: Shiu, Sterne et al. 2022 (eLife 79887, XML already fetchable), Tobin 2017, Dhanasiri 2023; then `benchmark/experiments.csv` in the plan's format; then Lucas's 10-row spot check; then freeze the split.

## Numbers that matter

- v783 model: 138,639 neurons, 15,091,983 connections. v630: 127,400 neurons.
- Shiu's signs vs current annotations' top_nt: 95.4% agree (123,756 of 129,764 ACh/GABA/Glu neurons).
- Under the 2026 taste-neuron retyping (annotations v3.2.0), only 11 of Shiu's 21 "sugar" neurons are sugar types (9 LB3c, 2 LB3b); 5 are LB3d (high salt/heavy metal), 4 are LB4b (putative attractive). Phase 1 keeps Shiu's set; matters for Phase 4 and the write-up.
- Shiu's "right" sets are `side = left` in the annotations (and his "left" set is `right`): a naming convention difference, not an error.
- MN9 = FlyWire `CB0701`; aBN1 = `SAD093`.

## Open questions

- Which experiments did Shiu et al. use to choose w_syn? Needed to keep them out of the test set. Requires reading the Shiu 2024 methods (blocked, see below).

## Waiting on Lucas

- **Make the repo private** (GitHub → RankedLife → Settings → General → Danger Zone → Change visibility). Remind him every session until it's done.
- **Delete the old `ranked-life-gamification-akdmfg` branch** and close PR #1 (the proxy blocks deleting branches). Backup was sent to him.
- **Approve reading the Shiu 2024 paper** at https://pmc.ncbi.nlm.nih.gov/articles/PMC11446845/ (the fetch tool asks him for approval for that URL), or attach the PDF. Needed for expected outcomes and for which experiments set w_syn.
- Optional: rename the repo to `flyconnectome-weights` (same Settings page).
