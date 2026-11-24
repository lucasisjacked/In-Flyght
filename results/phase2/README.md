# Phase 2: fast simulator and subcircuits

Date: 2026-11-24. Code: `src/sim_fast.py`, `src/circuits.py`. Checks: `src/phase2_check.py`, `src/phase2_subcircuits.py`, `scripts/phase2_two_neuron_test.py`. Figures: `figures/phase2_fast_vs_brian.png`, `figures/phase2_subcircuits.png`.

## Result

The fast simulator reproduces Brian2 on every Phase 1 experiment, and subcircuits of 3–4 synaptic hops reproduce the whole-brain readout. Whole-brain runs are roughly 5–25 times faster than Brian2 (0.3–2.6 s vs 6–13 s per trial for Brian2 when nothing else was running); subcircuit runs are another 4–40 times faster.

### Fast simulator vs Brian2 (v783, 30 trials each, different random seeds)

| Experiment | Active neurons | Pearson r | Top 20 (unstimulated) | Within 2 SE | Readout, Brian2 vs fast (Hz) | Spikes/trial, Brian2 vs fast | Fast s/trial |
|---|---|---|---|---|---|---|---|
| sugarR | 449 | 0.9998 | 20/20 | 98% | MN9 83.3 vs 83.1 | 13,514 vs 13,510 | 0.81 |
| waterR | 271 | 0.9997 | 20/20 | 94% | MN9 6.4 vs 5.5 | 5,276 vs 5,217 | 0.38 |
| sugarR_bitter | 445 | 0.9997 | 20/20 | 95% | MN9 8.0 vs 7.4 | 13,410 vs 13,506 | 0.5 |
| sugarR_ir94e | 769 | 0.9997 | 20/20 | 97% | MN9 46.2 vs 45.7 | 14,113 vs 14,071 | 0.87 |
| JON_all | 677 | 0.9997 | 19/20 | 95% | aBN1 49.1 vs 49.4 | 28,545 vs 28,515 | 2.55 |
| JON_CE | 439 | 0.9997 | 20/20 | 97% | aBN1 51.2 vs 50.9 | 14,887 vs 14,843 | 1.36 |
| JON_F | 111 | 0.9995 | 20/20 | 95% | aBN1 1.1 vs 1.3 | 9,730 vs 9,750 | 0.3 |

Plan targets: r ≥ 0.95 across neurons active in either run (met everywhere: r ≥ 0.9995) and the same top 20 neurons (met 20/20 in six experiments; JON_all is 19/20 because Brian2's 20th and 21st neurons, at 63.9 and 62.6 Hz, swap places: a tie within trial noise). "Within 2 SE" near 95% is what pure trial noise gives. The top-20 comparison excludes the stimulated neurons, which all fire near the input rate in a near-tie.

### Subcircuits vs whole brain (fast simulator, 30 trials)

| Experiment | Hops (L) | Neurons | Connections | Readout, whole vs subcircuit (Hz) | Error | Runs/min, whole brain → subcircuit |
|---|---|---|---|---|---|---|
| sugarR | 3 | 446 | 24,347 | MN9 82.9 vs 86.03 | 3.8% | 70 → 2,823 |
| waterR | 4 | 3,258 | 315,568 | MN9 5.77 vs 6.3 | 9.2% | 171 → 852 |
| sugarR_bitter | 4 | 4,501 | 465,072 | MN9 9.07 vs 8.7 | 4.0% | 121 → 472 |
| sugarR_ir94e | 4 | 4,250 | 425,259 | MN9 46.13 vs 46.6 | 1.0% | 70 → 462 |
| JON_all | 3 | 1,386 | 77,887 | aBN1 49.83 vs 49.47 | 0.7% | 24 → 871 |
| JON_CE | 3 | 1,078 | 57,524 | aBN1 51.13 vs 51.33 | 0.4% | 43 → 1,341 |
| JON_F | 3 | 650 | 25,371 | aBN1 1.2 vs 0.87 | 27.8% (within 2 SE) | 199 → 2,418 |

A subcircuit keeps the stimulated neurons, the readout neuron, and every neuron on a path between them of at most L synapses (`src/circuits.py`). L was grown from 3 until the readout was within 10% of the whole-brain rate.

**Changed target, with reason:** for JO-F the readout (aBN1) fires at about 1 Hz, where 10% (0.1 Hz) is far below trial noise (SE about 0.2 Hz over 30 trials). There the criterion used is "within 2 standard errors", which L = 3 meets. The plan says the 10% target is a starting point and changes should be written down.

## How the fast simulator works, and the one thing that mattered

It follows Brian2's per-step schedule exactly (dt = 0.1 ms; state update → threshold → synapses → reset), with the exact solution of Shiu's linear equations, a 22-step refractory period (none for stimulated neurons), and an 18-step delay buffer. Only neurons that have received input are updated; a neuron at rest with no input stays exactly at rest, so this changes nothing.

**Finding:** in Shiu's model as Brian2 runs it, synaptic input to a neuron is discarded while that neuron is refractory and in the step it spikes. The cause is the `(unless refractory)` flag on g in Shiu's equations: removing the flag lets the input through (tested). A first version of the fast simulator without this rule fired 18–35% too fast in neurons directly downstream of the stimulated ones. With it, a deterministic two-neuron test gives spike times identical to Brian2 at every weight tested (`scripts/phase2_two_neuron_test.py`).

This is a property of Shiu's published model, so the fast simulator copies it. It's also a modeling choice that Phase 3 could test: real synapses don't stop delivering current while the target is refractory.

## Timing (2 CPU cores, one used)

- Brian2, whole brain: 6–13 s per trial when running alone (sugar 6.1, water 6.3, Ir94e 7.1, JO-F 8.5, JO-CE 9.0, all JO 12.4), plus ~2 s to build. Chunks that ran while other jobs shared the machine took up to 52 s per trial (`/tmp` queue log, not kept).
- Fast simulator, whole brain: 0.3–2.6 s per trial; network loads from cache in 0.1 s.
- Fast simulator, subcircuits: 460–2,400 runs per minute.
