# STATUS

Notes on where the project stands.

Last updated: 2026-11-23 (session 1)

## Where things stand

**Phase 0 (setup): done.** Passed the "done when" check from a fresh clone (see below).
**Next: Phase 1 (reproduce Shiu's results).** Phase 4 (benchmark) can start in parallel.

**Repo location:** the project lives in the GitHub repo `pkqv8s4w6w-cmyk/RankedLife` (it was wiped and reused on 2026-11-23, after a backup of the old Ranked Life app was sent to him). The repo is **public** right now, against ground rule 9's keep-private-until-Phase-1 plan, because repo settings can't be changed from here. If it gets renamed to `flyconnectome-weights`, update the clone URL below.

## Session start checklist

```bash
git clone https://github.com/pkqv8s4w6w-cmyk/RankedLife.git flyconnectome-weights && cd flyconnectome-weights
pip install --break-system-packages -r requirements.txt
bash scripts/get_data.sh     # ~20 s, ~420 MB into data/
nproc; free -h               # was 2 cores, 7.8 GB RAM, no GPU on 2026-11-21
```

## What's done

- `scripts/get_data.sh` fetches two repos at pinned commits into `data/` (git-ignored) and builds the neuron table:
  - Shiu model + connectome: `philshiu/Drosophila_brain_model` @ `91bdd1e` (2024-09-14)
  - FlyWire annotations: `flyconnectome/flywire_annotations` tag `v3.2.0` @ `a83b277` (2026-09-29)
- `src/build_neuron_table.py` writes `data/neurons.parquet`: one row per model neuron with root ID, model index, the sign Shiu's model uses, in/out synapse totals, and annotation columns (super class, cell class/sub class, cell type, hemibrain type, side, top_nt and confidence). Column docs are in the script's docstring.
- `requirements.txt` pinned (Python 3.13.18, brian2 2.11.0).
- README stub with credits; MIT LICENSE; Shiu's license in `third_party/LICENSE-Shiu`.

## Numbers that matter

- v783 model: 138,639 neurons (row order of `Completeness_783.csv` = model index), 15,091,983 connections, synapse counts 1 to 2,405 per connection.
- Every presynaptic neuron has a single sign in `Connectivity_783.parquet` (checked). 634 neurons have no outgoing connections.
- 138,625 of 138,639 model neurons are in the v3.2.0 annotations. 14 aren't (IDs printed by the build script; not yet investigated).
- **Shiu's signs vs current annotations:** for neurons whose `top_nt` is ACh, GABA or glutamate, the model's sign agrees with `top_nt` for 123,756 of 129,764 (95.4%). About 6,000 disagree, e.g. 1,719 neurons now called cholinergic are inhibitory in the model, and 2,941 now called glutamatergic are excitatory. Most likely Shiu used an earlier neurotransmitter prediction. Shiu's file stays the baseline; the disagreement is worth a sweep in Phase 3.
- Dopamine, serotonin and octopamine neurons are almost all excitatory in Shiu's model (5,897 of 5,905 dopaminergic, for example).

## Notes for Phase 1

- Shiu's model index = position in `Completeness_783.csv` (`model.py` line 343). `run_exp` needs the results folder to exist first.
- Sugar neuron IDs in `example.ipynb` are v630 IDs; some aren't in v783.
- **The annotations retyped the taste neurons in v3.1/v3.2** (following Tastekin et al., Cell 2026). Labellar GRN taste modality is now in `cell_sub_class`: 32 `sugar`, 25 `sugar/low_salt`, 30 `water`, 42 `bitter`, among others. Shiu used 21 sugar neurons. Mapping Shiu's set by cell type alone may not reproduce his set; first try matching his exact v630 IDs that still exist in v783, then decide how to handle the rest and write the choice down.
- MN9 is not labeled `MN9` in `cell_type`. Find it through the paper's IDs (PMC11446845) or `hemibrain_type`/`synonyms` columns before checking feeding output.

## Open questions

- None blocking.

## Waiting on Lucas

- **Make the repo private** (GitHub → RankedLife → Settings → General → Danger Zone → Change visibility). Remind him every session until it's done.
- Optional: rename the repo to `flyconnectome-weights` and update its description (same Settings page).
