# flyconnectome-weights

**Status: in progress. Phases 0–4 done (benchmark of 200 usable experiments, train/test split frozen 2026-11-26). Phase 5 (five global weight corrections) finished on train: the fitted model scored below Shiu's weights on train (balanced accuracy 0.73 vs 0.83), so it was not tested, and the 67 test rows are still unseen. Next: more benchmark data (Phase 6) and a richer model (Phase 7).** See `STATUS.md` for details.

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
| 5 | Five global weight corrections (CMA-ES), protocol committed before scoring | done on train: lower fit loss, but lower balanced accuracy than Shiu (0.73 vs 0.83); not tested (`results/phase5/`) |
| 6 | More benchmark data: new papers, new rows, their own frozen split (the search brief) | not started |
| 7 | Model v2: many knobs (per cell class / brain region / transmitter), non-weight parameters (stimulus strength, adaptation), a loss that matches the score; developed with cross-validation on train, tested once | not started |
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
