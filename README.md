# In-Flyght

The whole-brain fly model from Shiu et al. (Nature, 2024) assumes every synapse in the FlyWire connectome has the same strength. In Shiu's model, a connection's weight is its synapse count times one constant, and the sign comes from the predicted neurotransmitter. The goal of this project is simple: Using machine learning, can you create a model that predicts real fly experiments better than raw synapse counts do?

Short answer: Inconclusive. Because a lack of data to test on, I was unable to definitively say which model was more accurate.

## What was tested

The benchmark has 288 usable experiments from 36 published papers. In each one, a researcher stimulated a group of neurons and recorded another. Each paper reports excitation (+1), inhibition (−1) or no response (0). Every row gives its paper, figure and the FlyWire neurons on both sides. Sources are in [SOURCES.md](SOURCES.md).

194 rows were used for fitting and 94 were held out for testing. The test rows were frozen and committed before any model was fitted. Rows that repeat the same stimulus and readout are kept together on one side (rules in `src/split.py` and `src/split6.py`).

I used Shiu's raw weights as a starting point. Four fitted versions were compared against them: `fit5` (five global scale factors), `fit5_low` (the same model as fit5 with a lower bound on the global scale), and two richer versions, `v1` and `v2`, with separate knobs for transmitter type, presynaptic class and a few other things. All were fitted with CMA-ES on the training rows only.

Every model was scored once on the 94 held-out rows. I decided the threshold for statistically significant improvement before starting training or testing. I decided that the 95% confidence interval of the balanced-accuracy test has to not include 0, and an exact sign test has to give p < 0.05.

## Result

Balanced accuracy scores on the 94 test rows (67 from the first benchmark, 27 from round 2):

| Model | All 94 | First benchmark (67) | Round 2 (27) |
|---|---|---|---|
| Shiu's weights | 0.554 | 0.644 | 0.307 |
| fit5 | 0.593 | 0.611 | 0.393 |
| fit5_low | 0.591 | 0.619 | 0.374 |
| v1 | 0.594 | 0.637 | 0.393 |
| v2 | 0.594 | 0.637 | 0.393 |

The main comparison to look at is v2 vs Shiu on all 94 rows. v2 performed 0.040 better, but the confidence interval runs from −0.013 to +0.122 (includes zero). The rule for significant improvement was not met.

In other words, because of a lack of data to test on, I cannot say for certain which model is better at predicting fruit-fly behavior.

The full results are in `results/phase7/final_test/final_report.md`. The cross-validation files are in `results/phase7/` and `results/phase7/v2/`, and every phase has its own folder under `results/`.

## Other results

- Shiu's model reproduces on the v783 connectome. The sugar, bitter and antennal grooming experiments match the paper's claims, and water drives the feeding motor neuron only weakly at 150 Hz. The v630 sugar run matches the repo's saved output when run at 200 Hz, which is the rate that file was actually made with (`results/phase1/`).
- I created a faster simulator (Saccade Mayflower) that matches Brian2's accuracy (r ≥ 0.9995) and runs a whole-brain trial in 0.3 to 2.6 seconds (`results/phase2/`).
- Sensitivity analysis. The model only works in a narrow band of global weights. Three of the six predictions checked are fragile and depend on inhibition and on weak connections (`results/phase3/`).
- 749 candidate experiment rows read from 166 papers, of which 88 could be mapped to FlyWire neurons (`benchmark/round2/`).

## Limitations

- The benchmark is small. Because of a lack of data, it is very difficult to get statistically significant findings.
- Rows that share part of a circuit without being exact repeats can still end up on opposite sides of the split.
- Some round-2 neuron groups are pooled stand-ins for a driver line (all ORNs, all GABAergic local neurons). Those rows are marked medium confidence.
- Only 94 rows were held out. Differences of a few rows move the scores by several points.

## Running it

```bash
pip install -r requirements.txt
bash scripts/get_data.sh      # downloads pinned data into data/ and builds data/neurons.parquet
python3 src/final_report.py   # rebuilds the final test report from the saved predictions
```

`get_data.sh` fetches two repositories at pinned commits (about 420 MB):

- Shiu et al.'s model code and connectome files: [philshiu/Drosophila_brain_model](https://github.com/philshiu/Drosophila_brain_model)
- FlyWire neuron annotations, release v3.2.0: [flyconnectome/flywire_annotations](https://github.com/flyconnectome/flywire_annotations)

## Layout

| Folder | Contents |
|---|---|
| `src/` | simulators, fitting code, scoring, split rules |
| `scripts/` | data download, run chains, literature search tools |
| `benchmark/` | experiment tables, frozen splits, FlyWire mappings |
| `results/` | outputs and protocols for each phase |
| `figures/` | plots from phases 1 to 5 |
| `third_party/` | Shiu et al.'s license |

## AI disclosure

All model architecture, major decisions, research, data analysis, and public-facing text was created by humans (me!). Artificial intelligence tools were used for coding the model itself.

## Credits

- The model and connectome files come from Shiu, P. K. et al. (2024). A Drosophila computational brain model reveals sensorimotor processing. *Nature* 634, 210–219. Their code is MIT-licensed, and anything copied from it keeps their license notice.
- The connectome is FlyWire: Dorkenwald, S. et al. (2024). Neuronal wiring diagram of an adult brain. *Nature*.
- Neuron annotations: Schlegel, P. et al. (2024). Whole-brain annotation and multi-connectome cell typing of Drosophila. *Nature*, plus later updates in the flywire_annotations repo.
- Spiking simulations use Brian2: Stimberg, M., Brette, R. & Goodman, D. F. M. (2019). *eLife* 8, e47314.

The full list of benchmark papers is in [SOURCES.md](SOURCES.md).

## License

MIT (see `LICENSE`).
