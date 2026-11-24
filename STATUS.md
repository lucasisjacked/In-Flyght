# STATUS

Notes on where the project stands.

Last updated: 2026-11-24 03:15 CST (end of session 1)

## Where things stand

- **Phase 0 (setup): done.**
- **Phase 1 (reproduce Shiu): done.** 7 experiments on v630 and v783; `results/phase1/README.md`.
- **Phase 2 (fast simulator): done.** Matches Brian2 on all 7 (r ≥ 0.9995); subcircuits within target at 3–4 hops; `results/phase2/README.md`.
- **Phase 3 (sensitivity): done.** 8 sweeps × 6 experiments, robustness tests, ranked influential connections, one-page summary; `results/phase3/README.md`.
- **Phase 4 (benchmark): waiting on Lucas.** 121 rows, 85 usable, 8 to check. Spot-check list ready (`benchmark/spot_check.md`). Split *proposed* (`benchmark/split_proposed.csv`), not frozen.
- **Phase 5 (weight-correction model): not started.** Blocked until the split is frozen.
- **Phase 6: not started.**

Plan doc checklist (artifact): Data script, Reproduction, Fast simulator, Sensitivity = Done; GitHub repo, Benchmark = In progress.

**Repo location:** GitHub `pkqv8s4w6w-cmyk/RankedLife` (Lucas had it wiped and reused on 2026-11-23, after a backup of the old Ranked Life app was sent to him). The repo is **public** right now, against ground rule 9's keep-private plan, because repo settings can't be changed from here (the proxy blocks settings writes and branch deletes). If it gets renamed to `flyconnectome-weights`, update the clone URL below.

## Session start checklist

```bash
git clone https://github.com/pkqv8s4w6w-cmyk/RankedLife.git flyconnectome-weights && cd flyconnectome-weights
pip install --break-system-packages -r requirements.txt
bash scripts/get_data.sh     # ~1 min: Shiu repo, FlyWire annotations, benchmark sources, neuron table
nproc; free -h               # was 2 cores, 7.8 GB RAM, no GPU
```

All simulation outputs are committed (`results/spikes/` for Brian2, `results/phase2/`, `results/phase3/sweeps/`). Every runner skips work already saved.

## Next steps, in order

1. When Lucas returns the spot check (`benchmark/spot_check.md`): fix any wrong rows in `benchmark/sources/*`, set the 8 "check" rows to yes/no (in the source CSVs or `src/benchmark.py`), rerun `python3 src/benchmark.py`.
2. Rerun `python3 src/split.py`, show Lucas the proposal, then `python3 src/split.py --freeze` and commit `benchmark/split.csv` with the date. **No fitting, and no scoring of any model on the benchmark, before this.**
3. Phase 5: write `src/score.py` (balanced accuracy of predicted sign; how a model readout becomes +1/0/−1 has to be fixed *before* looking at any score, see "Decisions still open"), score Shiu's baseline on train only, then fit corrections with CMA-ES on train rows using subcircuits.

## Decisions still open (for Phase 5, decide before scoring anything)

- How a model prediction becomes +1 / 0 / −1 for a benchmark row: e.g. readout rate change vs the readout's spontaneous rate, with a threshold. Phase 1 found JO-F → aBN1 at 1.1 Hz vs 51 Hz for JO-CE, so the threshold matters.
- Franconville rows are calcium imaging (ΔF/F) in an explant; the model gives spike rates. A rate increase above threshold = +1, decrease = −1.
- How to simulate "taste on the proboscis" (Shiu & Sterne 2022 Fig. 3B) and "50 mM vs 1 M sucrose" (Shiu 2024 Fig. 3): proposed, GRN set at a fixed rate (150 Hz; 50 mM = lower rate, 1 M = higher rate), chosen before scoring.
- Baseline neurons that are silent in the model can't be inhibited: a −1 row whose readout is silent at baseline is unscorable unless background input is added. Count how many such rows exist before scoring.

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

- Sources: Franconville 2018 (46 usable; authors' released data + FBbt mapping), Shiu & Sterne 2022 (32 usable), Hampel 2015 (7 usable; aBN2 IDs from eLife 108044 Supplementary file 16), Shiu 2024 preprint (6 rows, all "check").
- Calibration rule: per the Shiu preprint Methods, w_syn was chosen so sugar GRNs at 100 Hz give ~80% of max MN9 firing. Sugar GRN → MN9 rows are calibration rows (train only). None in the current table.
- The published Shiu 2024 paper (PMC) couldn't be read (needs Lucas's approval); the bioRxiv preprint was read only through a summarizing fetch. Its Fig. 2 screen (106 SEZ cell types → MN9) could add ~100 rows if the figure can be read.

## Numbers that matter

- v783 model: 138,639 neurons, 15,091,983 connections. v630: 127,400 neurons.
- Shiu's signs vs current annotations' top_nt: 95.4% agree.
- Only 11 of Shiu's 21 "sugar" neurons are sugar types under the 2026 retyping (annotations v3.2.0).
- MN9 = FlyWire `CB0701`; aBN1 = `SAD093`; aBN2 = CB1740, CB3129, CB1779 (one neuron each).

## Waiting on Lucas

- **Make the repo private** (GitHub → RankedLife → Settings → General → Danger Zone → Change visibility). Remind him every session until it's done.
- **Spot check** the benchmark: `benchmark/spot_check.md` (10 random rows + 8 rows that need a check).
- **Delete the old `ranked-life-gamification-akdmfg` branch** and close PR #1. Backup was sent to him.
- **Approve reading the Shiu 2024 paper** at https://pmc.ncbi.nlm.nih.gov/articles/PMC11446845/ (or attach the PDF), to verify the 6 Shiu 2024 rows and possibly extract the Fig. 2 screen.
- Optional: rename the repo to `flyconnectome-weights`.
