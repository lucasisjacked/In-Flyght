# In-Flyght

The whole-brain fly model from Shiu et al. (Nature, 2024) assumes every synapse in the FlyWire connectome has the same strength. In Shiu's model, a connection's weight is its synapse count times one constant, and the sign comes from the predicted neurotransmitter. The goal of this project is simple: Using machine learning, can you create a model that predicts real fly experiments better than raw synapse counts do?

## Result

Balanced accuracy on 94 held-out experiments:

| Model | All 94 | First benchmark (67) | Round 2 (27) |
|---|---|---|---|
| Shiu's weights | 0.554 | 0.644 | 0.307 |
| fit5 | 0.593 | 0.611 | 0.393 |
| fit5_low | 0.591 | 0.619 | 0.374 |
| v1 | 0.594 | 0.637 | 0.393 |
| v2 | 0.594 | 0.637 | 0.393 |

The main comparison to look at is v2 vs Shiu on all 94 rows. v2 scored 0.04 higher, but the 95% confidence interval runs from -0.013 to +0.122, which includes zero. The two models only disagree on 5 rows, and the exact sign test gives p = 1.0. The rule for a significant improvement was not met, and it wasn't met for any of the other three versions either.

In other words, because of a lack of data to test on, I cannot say for certain which model is better at predicting fruit-fly behavior.

A later attempt kept Shiu's weights and changed only how the answer is read from the simulation. It did not beat Shiu on the training rows, so no new test was run.

## The models

All four versions start from Shiu's weights and change them with a small number of shared settings (knobs), fitted with CMA-ES on training rows only. With every knob at its default, the weights are exactly Shiu's.

| Model | Knobs | What they change |
|---|---|---|
| fit5 | 5 | overall weight size, inhibitory GABA weights, inhibitory glutamate weights, how weight grows with synapse count, very weak connections (1 or 2 synapses) |
| fit5_low | 5 | the same as fit5, with a lower limit on the overall weight size |
| v1 | 14 | weight size for each transmitter type, synapse count and weak connections, confidence of the transmitter prediction, updated transmitter annotations, and input strength for each stimulation method |
| v2 | 19 | v1 plus four presynaptic classes (sensory, central, ascending or descending, visual) and one more stimulation method |

The fitted values are in `models/`. fit5, fit5_low and v1 were fitted on the first benchmark's training rows. v2 also used the round-2 training rows.

## The benchmark

288 usable experiments from 36 published papers. In each one, a researcher stimulated a group of neurons and recorded another. Each paper reports excitation (+1), inhibition (-1) or no response (0). Every row gives its paper, figure and the FlyWire neurons on both sides.

194 rows are for fitting and 94 were held out for testing. Rows that repeat the same stimulus and readout are kept together on one side. The 67 test rows from the first benchmark were frozen and committed before any model was fitted. The 27 round-2 test rows were frozen before v2 was fitted (the other versions never use round-2 rows). Every model was scored once on the 94 test rows.

A model calls a row +1 if the readout firing rate rises by at least 2 Hz with p < 0.01 across trials, -1 if it falls that much, and 0 otherwise. The bar for a significant improvement was set before testing: the 95% confidence interval of the balanced-accuracy difference has to stay above 0, and an exact sign test has to give p < 0.05.

## Other findings

- Shiu's model reproduces on the v783 connectome. The sugar, bitter and antennal grooming experiments match the paper's claims, and water drives the feeding motor neuron only weakly at 150 Hz.
- The model only works in a narrow band of overall weight sizes. Three of the six predictions checked are fragile and depend on inhibition and on weak connections.

## Limitations

- The benchmark is small. Because of a lack of data, it is very difficult to get statistically significant findings.
- Rows that share part of a circuit without being exact repeats can still end up on opposite sides of the split.
- Some round-2 neuron groups are pooled stand-ins for a driver line (all ORNs, all GABAergic local neurons). Those rows are marked medium confidence.
- Only 94 rows were held out. Differences of a few rows move the scores by several points.

## Running it

You need Python 3, git and about 420 MB of disk space for the data.

```bash
pip install -r requirements.txt
bash get_data.sh                                   # Shiu et al.'s model files and the FlyWire annotations
python3 -m in_flyght.score                         # the results table, from the saved test predictions
python3 -m in_flyght.predict v2 --out v2_test.csv  # simulate the test rows again
python3 -m in_flyght.train v2                      # fit v2 again on the training rows
```

The model names for `predict` are `shiu`, `fit5`, `fit5_low`, `v1` and `v2`. Simulating and fitting use the whole brain, so they take a while.

| Folder | Contents |
|---|---|
| `in_flyght/` | simulator, weight models, fitting, prediction and scoring |
| `models/` | fitted knob values and what fitting needs |
| `benchmark/` | the experiments, the train/test split and the saved test predictions |
| `third_party/` | Shiu et al.'s license |

The simulator here is [Saccade](https://github.com/lucasisjacked/Saccade) Mayflower, which was written for this project. It matches Brian2's firing rates (r of at least 0.9995). It is now a legacy version, and new work should use Saccade Myriad. It stays in this repo so the numbers above come out the same.

## AI disclosure

Artificial intelligence tools were used for parts of the development of this project.

## Credits

- The model and connectome files come from Shiu, P. K. et al. (2024). A Drosophila computational brain model reveals sensorimotor processing. *Nature* 634, 210-219. Their code is MIT-licensed, and anything copied from it keeps their license notice.
- The connectome is FlyWire: Dorkenwald, S. et al. (2024). Neuronal wiring diagram of an adult brain. *Nature*.
- Neuron annotations: Schlegel, P. et al. (2024). Whole-brain annotation and multi-connectome cell typing of Drosophila. *Nature*, plus later updates in the flywire_annotations repo.
- Brian2: Stimberg, M., Brette, R. & Goodman, D. F. M. (2019). *eLife* 8, e47314.

The 36 benchmark papers are listed in [CREDITS.md](CREDITS.md).

## License

MIT (see `LICENSE`).
