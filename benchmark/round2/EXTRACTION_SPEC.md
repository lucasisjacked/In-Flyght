# Round 2 extraction spec

Goal: turn published adult-*Drosophila* experiments into rows for a benchmark that tests a whole-brain connectome model (Shiu et al. 2024, FlyWire). One row = one experiment where someone **activated a named group of neurons** and **recorded a different named neuron type**, with a clear sign.

**The main rule:** every value comes from the paper's own text, a table or a figure legend. Nothing is guessed or inferred from the title or from general knowledge of the field. If there are no words to point to, the row is left out. A short correct table is better than a long one with errors, and every row gets checked against the paper text.

## What counts as one benchmark row

- The stimulus: a specific, named group of neurons in the adult brain activated by optogenetics (CsChrimson, ReaChR, Chrimson88, ChR2), thermogenetics (TrpA1), P2X2 with ATP, or a natural stimulus that hits a known sensory neuron class (a taste or odor that activates a known receptor neuron class).
- The readout: a *different*, specific, named neuron type recorded in the brain by calcium imaging (GCaMP) or electrophysiology.
- The sign, stated in the text or legend (not read off a graph): **+1** excited, **−1** inhibited / suppressed / decreased, **0** the paper explicitly says no change / no response / did not respond. Do not use 0 for "not mentioned".
- Both neuron types must be identifiable: a cell-type name, driver line, or FlyWire/hemibrain ID given in the paper.

Leave out: larvae; other species (mosquito, mouse...); neurons only in the ventral nerve cord; models or simulations; pharmacology-only experiments; the same cell type stimulated and recorded (self-stimulation); results where the direction is unclear; behavior-only results unless the readout is a single identified brain neuron; anatomy-only results (labeling, tracing, trans-Tango); papers that are commentaries, previews or corrections (they have no data: reject them).

If a result is shown only in a graph and the text and legend don't state the direction, leave it out. Say so in the rejected file.

## How to read a paper

Work from the saved plain text of the paper, `data/round2_text/<drive_file_id>.txt`, exactly as it was extracted from the PDF. A checker later confirms that every quote given in a row appears in that file.

Read the paper properly: abstract, Results, figure legends, STAR Methods or Experimental Procedures, and any tables. Don't rely on the abstract alone. The figure images aren't in the text, only the legends.

## Output files

Each batch X produces three files in `benchmark/round2/`:

1. `rows_X.csv`: benchmark rows, header exactly:
   `paper,drive_file_id,source_doi,figure_panel,stim_cell_type,stim_driver_or_ids,readout_cell_type,readout_driver_or_ids,stim_method,stim_details,readout_method,outcome_sign,effect_size,effect_units,evidence,evidence_section,n_animals,stats_reported,flywire_names_given,notes`
   - `paper`: first author, year (e.g. `Sayin 2019`).
   - `figure_panel`: the figure and panel the legend or text names (e.g. `Fig. 3B`).
   - `stim_details`: reagent, light wavelength and intensity, pulse protocol, temperature, or stimulus concentration, as stated.
   - `outcome_sign`: `1`, `0` or `-1`.
   - `effect_size` and `effect_units`: only a number the text, legend or a table gives (peak ΔF/F, Hz, % change, etc.). Leave blank if none. Never estimate from a plot.
   - `evidence`: a **verbatim quote from the paper text** (one or two sentences, at most 300 characters, copied character for character from the saved text file) that shows the result. No paraphrasing in this field.
   - `evidence_section`: where the quote is (e.g. `Results, paragraph 4` or `Fig. 3 legend`).
   - `n_animals`: as stated, else blank. `stats_reported`: `yes: <test>` or `no`. `flywire_names_given`: `yes` or `no`.
   - `notes`: anything the benchmark user needs (e.g. driver line is broad, readout neurons are heterogeneous, sign is for a subset).
2. `params_X.csv`: model-parameter measurements the paper states directly (these are not benchmark rows), header exactly:
   `paper,drive_file_id,source_doi,figure_or_table,cell_types,quantity,value,units,method,n,evidence,notes`
   Include only numbers or clear statements the text, a table or a legend gives: measured synaptic strength between identified cell types, membrane properties by cell type (input resistance, time constant, threshold, resting potential, firing rate, adaptation), transmitter/receptor identity beyond excitatory/inhibitory, gap junctions between identified cell types, how strongly optogenetic or thermogenetic activation drives neurons (firing rate vs intensity), large activity datasets. Same verbatim-quote rule for `evidence`.
3. `rejected_X.csv`: header `paper,drive_file_id,file_title,reason`. One line per paper in the batch that gave **no** benchmark rows (say why: preview, anatomy only, self-stimulation only, larval, graph-only...), and extra lines for individual results you looked at but left out when that matters. If a file in the batch is not a research article on adult Drosophila neurons at all, say so here.

Files are written with Python's `csv` module (fields with commas or quotes are quoted). Each file is written even if it only has the header.
