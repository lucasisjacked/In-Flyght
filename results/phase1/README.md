# Phase 1: reproducing Shiu et al. (2024)

Date: 2026-11-24. Model code: Shiu et al. repo @ 91bdd1e, unchanged. Brian2 2.11.0. All runs: 30 one-second trials, seeded, default parameters (150 Hz Poisson input, w_syn = 0.275 mV) unless stated.

## Summary

| Check | Result | Files |
|---|---|---|
| v630 sugar run vs Shiu's saved output | Matches within trial noise at the input rate the file was made with (r = 0.9998, 96% of neurons within 2 SE). Shiu's `sugarR.parquet` is a 200 Hz run, not 150 Hz. | `v630_check.md`, `v630_check.csv`, `figures/phase1_v630_check.png` |
| Sugar GRNs → MN9, v783 | MN9 fires: 83.3 ± 4.5 Hz (v630: 83.0 ± 5.4) | `figures/phase1_sugarR.png`, `top_neurons_sugarR.csv` |
| Water GRNs → MN9, v783 | MN9 fires weakly at 150 Hz: 6.4 ± 3.0 Hz (v630: 6.3 ± 3.1) | `figures/phase1_waterR.png`, `top_neurons_waterR.csv` |
| Sugar + bitter GRNs → MN9, v783 | Bitter lowers MN9 from 83.3 to 8.0 ± 3.6 Hz (v630: 83.0 to 7.7) | `figures/phase1_sugarR_bitter.png`, `top_neurons_sugarR_bitter.csv` |
| Sugar + Ir94e GRNs → MN9, v783 | Ir94e lowers MN9 from 83.3 to 46.2 ± 7.4 Hz (v630: 46.1) | `figures/phase1_sugarR_ir94e.png` |
| All antennal JO neurons → aBN1 (grooming), v783 | aBN1 fires: 49.1 ± 2.7 Hz (v630: 49.8) | `figures/phase1_JON_all.png` |
| JO-CE → aBN1, v783 | aBN1 fires: 51.2 ± 2.4 Hz (v630: 51.4) | `figures/phase1_JON_CE.png` |
| JO-F → aBN1, v783 | aBN1 barely responds: 1.1 ± 0.8 Hz (v630: 1.1), vs 51 Hz for JO-CE. The paper reports JO-F does not activate aBN1. | `figures/phase1_JON_F.png` |

Agreement between connectome versions (non-stimulated neurons with the same root ID in both): Pearson r ≥ 0.9996 in all seven experiments. Numbers: `v630_vs_v783.csv`, `readouts.csv`.

"Fires" means a mean rate of at least 1 Hz over the 30 trials.

## What the figures compare

The plan asks for this run's rates "next to the paper's". The paper's published figure values aren't available here (the published article needs Lucas's approval to fetch; the preprint was read only through a summarizing tool). So each figure puts the v783 run next to the same experiment on v630, the connectome the paper's figures used, run with Shiu's unchanged code. Step 1 showed that this code reproduces Shiu's own saved output. The paper's qualitative claims checked here: sugar activates MN9; bitter and Ir94e lower it; JO-CE activates aBN1 and JO-F doesn't (or barely does, see below).

## Mismatches and their likely causes

1. **Shiu's saved sugar output is a 200 Hz run, labeled 150 Hz.** At 150 Hz our rates are about 13% lower than `results/example/sugarR.parquet`; at 200 Hz they match neuron by neuron, and `sugarR_100Hz.parquet` matches a 100 Hz run. Brian2 version (2.5.1 vs 2.11.0), model code and data files were ruled out. Likely cause: the notebook edits the shared `default_params` dict in place (`params['r_poi'] = 200 * Hz` in an earlier version), so a rerun used 200 Hz. Details: `v630_check.md`.
2. **Root IDs that changed between v630 and v783.** In each experiment about 25–55 active neurons have an ID that exists in only one version. Their rates pair up across versions (for sugar, the fastest v630-only ID fires at 112.3 Hz and the fastest v783-only ID at 111.2 Hz), consistent with the same cells under new IDs after proofreading. Not a model difference; correlations are computed over shared IDs.
3. **5 of Shiu's stimulated neurons are missing from v783.** One each from the sugar, bitter, JO-CE and left-sugar sets and one of the "three inhibitory" neurons. Each was mapped to the v783 neuron with the most similar wiring (cosine ≥ 0.993; runner-up ≤ 0.79; cell type consistent): `id_map_v630_to_v783.csv`.
4. **Water drives MN9 only weakly at 150 Hz** (about 6 Hz, vs about 83 Hz for sugar). Not necessarily a mismatch: the paper ran water GRNs from 20 to 260 Hz, and its water claims are about which neurons respond and are needed, not MN9 rate at 150 Hz. To revisit with a frequency sweep in Phase 3.
5. **More neurons respond to Ir94e on v783** (754 active vs 482 on v630; 125 active v783-only IDs vs 59 v630-only). Neurons present in both versions agree (r = 0.9996), so the extra responders are likely neurons whose connections to the Ir94e pathway were added in later proofreading. MN9 is unaffected (46.2 vs 46.1 Hz).
6. **JO-F gives aBN1 about 1 Hz, not zero.** The paper's experiment found no aBN1 response to JO-F. The model's 1.1 Hz is 2% of the JO-CE response; whether that counts as "no response" depends on a threshold that has to be fixed before scoring (Phase 4/5), not chosen after seeing results.
7. **The sugar set no longer matches current cell typing.** Under the 2026 taste-neuron retyping in the FlyWire annotations (v3.2.0, following Tastekin et al. 2026), 11 of Shiu's 21 "sugar" neurons are sugar types (LB3c, LB3b), 5 are LB3d (high salt/heavy metal) and 4 are LB4b (putative attractive). Phase 1 keeps Shiu's set to reproduce his results. Shiu's "right" sets are `side = left` in the annotations (a naming convention, not an error).

## How to rerun

```bash
bash scripts/get_data.sh
bash scripts/run_phase1.sh          # skips trials already saved in results/spikes/
python3 src/phase1_v630_check.py
python3 src/phase1_summary.py
```
