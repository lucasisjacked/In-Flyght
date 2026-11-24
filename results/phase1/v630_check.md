# Phase 1 step 1: v630 sugar run vs Shiu et al.'s saved output

Date: 2026-11-23. Brian2 2.11.0, Python 3.13, Shiu model code @ 91bdd1e, unchanged.
Numbers: `results/phase1/v630_check.csv`. Figure: `figures/phase1_v630_check.png`.

## Result

The model reproduces Shiu's saved output to within trial noise **once the input rate matches the rate the file was actually made with**.

| Our run | Compared with | Pearson r | Top-20 unstimulated overlap | Neurons within 2 SE | MN9 (ours / ref) |
|---|---|---|---|---|---|
| 200 Hz, 30 trials | repo `results/example/sugarR.parquet` | 0.9998 | 20/20 | 96% | 93.6 / 93.3 Hz |
| 100 Hz, 30 trials | repo `results/example/sugarR_100Hz.parquet` | 0.9997 | 20/20 | 98% | 66.6 / 67.0 Hz |
| 150 Hz, 30 trials | repo `results/example/sugarR.parquet` | 0.9949 | 19/20 | 4% | 83.0 / 93.3 Hz |
| 150 Hz, 30 trials | Shiu's printed notebook output, commit 3fcc161 | – | – | – | 13,658 vs 13,698 spikes/trial; 433 vs 433 active neurons |

## The mismatch and its explanation

The plan says to run the example "exactly as written" (150 Hz) and compare with `sugarR.parquet`. That comparison fails: every rate is about 13% low, and the stimulated sugar neurons fire at 148.5 Hz vs 196.8 Hz in the file. A Poisson input at 150 Hz can't make them fire near 197 Hz in this model, so the file can't be a 150 Hz run.

What was checked:

1. **Brian2 version.** Shiu's `environment.yml` pins Brian2 2.5.1. Rerunning 3 trials under Brian2 2.5.1 (Python 3.10 venv) gave 13,919 spikes/trial and sugar neurons at 149.9 Hz, the same as Brian2 2.11.0. Not the cause.
2. **Model code and data.** `model.py` has had only comment changes since 2023-05-09, and the v630 data files haven't changed since 2023-04-30. The reference file was saved on 2023-06-08. Not the cause.
3. **Input rate.** At 200 Hz the model matches `sugarR.parquet` neuron by neuron (row 1). At 100 Hz it matches `sugarR_100Hz.parquet` (row 2). Shiu's notebook output at commit 3fcc161 shows the 150 Hz run with 410,933 spikes over 30 trials and 433 active neurons, which matches our 150 Hz run (row 4).

Best guess at the cause: `example.ipynb` edits the shared `default_params` dict in place (`params['r_poi'] = 200 * Hz` in an earlier version of the notebook), so a rerun of the sugar cell in the same session would have used 200 Hz while still being labeled `sugarR`. This is a guess about how the file was made; the measured part is that the file matches a 200 Hz run.

Consequences for this project:

- The model code works as published under current Brian2. Phase 1 can go on to v783.
- `src/experiments.py` copies `default_params` before changing it, so this can't happen here.
- Any comparison against Shiu's `sugarR.parquet` should treat it as a 200 Hz run.

## Notes

- Trials here are seeded (seed = base_seed + trial index); Shiu's are not. The network is built once per chunk and reset with Brian2 `store`/`restore` between trials, which gives each trial the same starting state as a fresh build.
- Two parallel workers ran out of memory (6.5 GB peak on a 7.8 GB machine), so trials run serially: about 6 s (100 Hz) to 10 s (200 Hz) per trial on v630.
