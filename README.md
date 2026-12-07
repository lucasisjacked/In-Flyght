# flyconnectome-weights

**Status: in progress. Phases 0–4 done (benchmark of 200 usable experiments, train/test split frozen 2026-11-26). Phase 5 (five global weight corrections) finished on train: the fitted model scored below Shiu's weights on train (balanced accuracy 0.73 vs 0.83). A second fit with a lower bound on the global scale (`fit5_low`, global down to 0.6) scored lower still on train (0.70). No model has been tested: every model gets trained first, and then all of them are tested together, once, on the 67 held-out rows. Next: more benchmark data (Phase 6) and a richer model (Phase 7, plan in `results/phase7/plan.md`).** See `STATUS.md` for details.

## The question

The whole-brain fly model from Shiu et al. (Nature, 2024) gives every synapse in the FlyWire connectome the same strength: a connection's weight is its synapse count times one constant, with a sign set by the predicted neurotransmitter. This project tests whether learned corrections to those weights make the model predict real fly experiments better than raw synapse counts do.

What this project does **not** do: it does not measure real synaptic strength. Any corrections it learns are corrections that improve prediction on a benchmark of published experiments, and they get tested on experiments held out from fitting. If they don't beat the original weights on held-out data, that is the result, and it will be reported as such.

## Plan

| Phase | What | Status |
|---|---|---|
| 0 | Setup: data script, neuron table | done |
| 1 | Reproduce Shiu et al.'s results (v630, then v783) | done (`results/phase1/`) |
| 2 | Fast simulator and subcircuits, checked against Brian2 | done (`results/phase2/`) |
| 3 | Sensitivity analysis of the weight assumptions | done (`results/phase3/`) |
| 4 | Benchmark table of published experiments, frozen train/test split | done (`benchmark/`) |
| 5 | Five global weight corrections (CMA-ES), protocol committed before scoring | `fit5` done on train: lower fit loss, but lower balanced accuracy than Shiu (0.73 vs 0.83); `fit5_low` (global down to 0.6) done on train: 0.70; not tested (`results/phase5/`) |
| 6 | More benchmark data: new papers, new rows (−1 rows first, effect sizes recorded), their own frozen split (the search brief) | extraction done (749 rows, 166 papers); FlyWire mapping drafted for the `yes` rows (88 usable, `benchmark/round2/mapping/`); split frozen 2026-12-07 (61 train / 27 test, `benchmark/split_round2.csv`) |
| 7 | Model v2 (`results/phase7/plan.md`): reach analysis first; knobs in tiers (transmitter incl. signed modulators, transmitter confidence, receptor identity, pooled pathway scales, stimulus strength per method, adaptation); a smooth loss equal to the score in the limit; leave-one-paper-out nested cross-validation; surrogate rate model to fit many knobs, checked on the spiking model; optional ensemble. Ends with one test of every model at once (`shiu`, `fit5`, `fit5_low`, `phase7`) | version 1: cross-validation chain running (`results/phase7/chain.log`); not tested |
| 8 | Write-up, walkthrough, Colab notebook | not started |

## How to run

```bash
pip install -r requirements.txt
bash scripts/get_data.sh      # downloads pinned data into data/ and builds data/neurons.parquet
```

`get_data.sh` fetches two repositories at pinned commits (about 420 MB):

- Shiu et al.'s model code and connectome files: [philshiu/Drosophila_brain_model](https://github.com/philshiu/Drosophila_brain_model)
- FlyWire neuron annotations, release v3.2.0: [flyconnectome/flywire_annotations](https://github.com/flyconnectome/flywire_annotations)

Data files are never committed to this repo.

## Credits

- The model and connectome files come from Shiu, P. K. et al. (2024). A Drosophila computational brain model reveals sensorimotor processing. *Nature* 634, 210–219. Their code is MIT-licensed; any of it copied into this repo keeps their license notice.
- The connectome is FlyWire: Dorkenwald, S. et al. (2024). Neuronal wiring diagram of an adult brain. *Nature*.
- Neuron annotations: Schlegel, P. et al. (2024). Whole-brain annotation and multi-connectome cell typing of Drosophila. *Nature*, plus later updates in the flywire_annotations repo.


## License

MIT (see `LICENSE`).
