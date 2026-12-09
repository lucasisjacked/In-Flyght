# Fly brain synapse weights

The whole-brain fly model from Shiu et al. (Nature, 2024) gives every synapse in the FlyWire connectome the same strength. A connection's weight is its synapse count times one constant, and the sign comes from the predicted neurotransmitter. This project asks a narrow question: if you let a fit adjust those weights a little, does the model predict real fly experiments better than the raw synapse counts do?

Short answer: no. None of the fitted versions beat Shiu's weights on the held-out experiments.

This is not a measurement of real synaptic strength. Any "correction" here is just whatever improved prediction on a set of published experiments, and it was only believed if it also worked on experiments that were kept out of the fit.

## What was tested

The benchmark has 288 usable experiments from 36 published papers. In each one someone stimulated a group of neurons and recorded another, and the paper reports excitation (+1), inhibition (−1) or no response (0). Every row gives its paper, figure and the FlyWire neurons on both sides. Sources are in [SOURCES.md](SOURCES.md).

194 rows were used for fitting and 94 were held out. The split was frozen and committed before any model was fitted (first-benchmark rows on 2026-11-26, round-2 rows on 2026-12-07). Rows that repeat the same stimulus and readout are kept together on one side (rules in `src/split.py` and `src/split6.py`).

Shiu's raw weights were the baseline. Four fitted versions were compared against them: `fit5` (five global scale factors), `fit5_low` (the same with a lower bound on the global scale), and two richer versions, `v1` and `v2`, with separate knobs for transmitter type, presynaptic class and a few other things. All were fitted with CMA-ES on the training rows only.

Every model was scored once on the 94 held-out rows. The rule for "better" was written down beforehand: the 95% interval of the balanced-accuracy difference has to sit above 0, and an exact sign test has to give p < 0.05.

## Result

Balanced accuracy on the 94 held-out rows (67 from the first benchmark, 27 from round 2):

| Model | All 94 | First benchmark (67) | Round 2 (27) |
|---|---|---|---|
| Shiu's weights | 0.554 | 0.644 | 0.307 |
| fit5 | 0.593 | 0.611 | 0.393 |
| fit5_low | 0.591 | 0.619 | 0.374 |
| v1 | 0.594 | 0.637 | 0.393 |
| v2 | 0.594 | 0.637 | 0.393 |

The main comparison is v2 against Shiu on all 94 rows. v2 comes out 0.040 higher, but the 95% interval runs from −0.013 to +0.122. The two models make different calls on only 5 rows: v2 is the only one right on 2, Shiu the only one right on 1 (sign test p = 1.0). The rule was not met. The other three models look the same: about +0.04 each, with intervals that include 0 and sign tests nowhere near significant.

In other words, the test can't separate the fitted models from Shiu's weights. They change very few calls, and the small edge in the point estimates is within noise.

Cross-validation on the training rows, run before the test, pointed the other way. With groups of rows held out, v2 scored 0.672 against 0.775 for Shiu (difference −0.103, interval −0.172 to −0.041). Version 1, with whole papers held out, scored 0.735 against 0.829. Both fits lowered their own training loss without improving the held-out calls: v1 turned true "no response" rows into false effects, and v2 mostly turned real effects into "no response". Every model scores lower on held-out rows than on training rows. Shiu's weights go from 0.829 on the first benchmark's training rows to 0.644 on its test rows.

The full numbers are in `results/phase7/final_test/final_report.md`. The cross-validation files are in `results/phase7/` and `results/phase7/v2/`, and every phase has its own folder under `results/`.

## Other results

- Shiu's model reproduces on the v783 connectome. The sugar, bitter and antennal grooming experiments match the paper's claims, and water drives the feeding motor neuron only weakly at 150 Hz. The v630 sugar run matches the repo's saved output when run at 200 Hz, which is the rate that file was actually made with (`results/phase1/`).
- A fast simulator that matches Brian2 (r ≥ 0.9995 on every Phase 1 experiment) and runs a whole-brain trial in 0.3 to 2.6 seconds (`results/phase2/`).
- A sensitivity analysis. The model only works in a narrow band of global weights. Three of the six predictions checked are fragile and depend on inhibition and on weak connections (`results/phase3/`).
- 749 candidate experiment rows read from 166 papers, of which 88 could be mapped to FlyWire neurons (`benchmark/round2/`).

## Limitations

- The benchmark is small and uneven. 106 of the 288 rows come from one screen in Shiu et al. (2024), where behavior can show extension but not inhibition, so a −1 prediction there can't be checked.
- Rows that share part of a circuit without being exact repeats can still end up on opposite sides of the split.
- Some round-2 neuron groups are pooled stand-ins for a driver line (all ORNs, all GABAergic local neurons). Those rows are marked medium confidence.
- Rows whose notes start with `FIGURE READ` take the sign from a graph, with no quote from the text, and were not independently checked.
- Only 94 rows were held out. Differences of a few rows move the scores by several points.

Not done: a written paper, a plain-language walkthrough and a rerun notebook. The remaining 165 round-2 rows were not mapped (26 were set aside on purpose, 139 could not be matched), and the round-2 rows did not get the spot check that the first benchmark did (`benchmark/spot_check.md`).

## Running it

```bash
pip install -r requirements.txt
bash scripts/get_data.sh      # downloads pinned data into data/ and builds data/neurons.parquet
python3 src/final_report.py   # rebuilds the final test report from the saved predictions
```

`get_data.sh` fetches two repositories at pinned commits (about 420 MB):

- Shiu et al.'s model code and connectome files: [philshiu/Drosophila_brain_model](https://github.com/philshiu/Drosophila_brain_model)
- FlyWire neuron annotations, release v3.2.0: [flyconnectome/flywire_annotations](https://github.com/flyconnectome/flywire_annotations)

Data files are never committed here. Simulation runs skip any work already saved, so rerunning a phase only redoes what is missing. `STATUS.md` has the current state and `results/*/README.md` explain each phase.

## Layout

| Folder | Contents |
|---|---|
| `src/` | simulators, fitting code, scoring, split rules |
| `scripts/` | data download, run chains, literature search tools |
| `benchmark/` | experiment tables, frozen splits, FlyWire mappings |
| `results/` | outputs and protocols for each phase |
| `figures/` | plots from phases 1 to 5 |
| `third_party/` | Shiu et al.'s license |

## Credits

- The model and connectome files come from Shiu, P. K. et al. (2024). A Drosophila computational brain model reveals sensorimotor processing. *Nature* 634, 210–219. Their code is MIT-licensed, and anything copied from it keeps their license notice.
- The connectome is FlyWire: Dorkenwald, S. et al. (2024). Neuronal wiring diagram of an adult brain. *Nature*.
- Neuron annotations: Schlegel, P. et al. (2024). Whole-brain annotation and multi-connectome cell typing of Drosophila. *Nature*, plus later updates in the flywire_annotations repo.
- Spiking simulations use Brian2: Stimberg, M., Brette, R. & Goodman, D. F. M. (2019). *eLife* 8, e47314.

The full list of benchmark papers is in [SOURCES.md](SOURCES.md).

## License

MIT (see `LICENSE`).
