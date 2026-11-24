# Phase 3: how much do the predictions depend on the weight assumptions?

Date: 2026-11-24. Fast simulator (`src/sim_fast.py`), whole v783 brain, 10 trials per point, same random seeds at every point. Code: `src/sensitivity.py`, `src/phase3_robustness.py`, `src/pair_influence.py`. Numbers: `sweep_summary.csv`, `robustness.csv`, `pair_influence.csv`, `top_influential_pairs.csv`. Figures: `figures/phase3_<sweep>.png`, one per sweep.

## Headline

Shiu's model works in a narrow band of weights. At half of Shiu's weight per synapse every feeding readout goes silent; at 1.25–1.5× the brain tips into runaway activity (from 105–827 active neurons to 11,000–31,000). Inside that band, three predictions are robust and three are fragile, and the fragile ones depend on inhibition and on weak connections.

## Which predictions hold (fixed tests, see `src/phase3_robustness.py`)

| Prediction (Shiu et al. 2024) | Verdict | Fails when |
|---|---|---|
| Sugar GRNs drive MN9 (≥ 10 Hz) | **Robust** | inhibition ≥ 2× (GABA or all), global weight 0.5×, synapse count made sublinear (n^a, a ≤ 0.75) or saturating |
| Ir94e lowers sugar-driven MN9 | **Robust** | only where sugar alone is already silenced |
| JO-CE drives aBN1 (≥ 10 Hz) | **Robust** | all inhibition 4×, n^0.5, strongly saturating counts (K = 2), input rate 50 Hz |
| Water GRNs drive MN9 (≥ 1 Hz) | **Fragile** | global weight 0.75×, input ≤ 100 Hz, GABA or all inhibition 2×, glutamate 4×, any sublinear or saturating count rule |
| Bitter halves sugar-driven MN9 | **Fragile** | glutamate ≤ 0.5×, GABA ≤ 0.5×, or all inhibition ≤ 0.5×; also sublinear counts |
| JO-F does not drive aBN1 (< 10% of JO-CE) | **Fragile** | connections with fewer than 3 synapses removed (aBN1 0.9 → 7–16 Hz), GABA or all inhibition ≤ 0.5×, sublinear or saturating counts, global weight 0.5×, input 50 Hz |

Points where more than 5,000 neurons are active (runaway) are not meaningful tests; they occur at global weight ≥ 1.25× (1–6 experiments), n^a with a ≥ 1.25 (all 6), and inhibition ≤ 0.5× (1–6). The summary above ignores them.

## What each sweep showed

- **Global weight (w_syn).** Feeding needs at least about 0.75×; water needs 1×. Runaway starts at 1.25× (sugar + Ir94e) and covers every experiment by 2×.
- **Inhibition.** The feeding readouts swing strongly: halving all inhibition roughly doubles sugar → MN9 and raises water → MN9 from 6 to 94 Hz; doubling it silences MN9. Grooming (JO-CE → aBN1) changes far less: 32–65 Hz between 0.5× and 2× inhibition (10–79 Hz over the full 0.25–4× range).
- **GABA vs glutamate.** Both matter for feeding, GABA more: GABA 2× silences sugar → MN9 (5 Hz), glutamate 2× only lowers it (72 Hz). Bitter suppression depends on both, so treating glutamate as inhibitory matters. JO-F → aBN1 is untouched by glutamate scaling (0.9 Hz throughout) but rises to 19–36 Hz when GABA is weakened.
- **How strength grows with synapse count.** Any rule that grows slower than linearly, normalized so a 1-synapse connection keeps Shiu's weight, silences all four feeding readouts. Feeding depends on a few connections with many synapses. Caveat: these rules also lower the total weight, so part of the effect is a global scale change; Phase 5 should fit the count rule and the global scale together.
- **Removing weak connections.** Removing 1- and 2-synapse connections barely changes the sugar, sugar + bitter and sugar + Ir94e readouts (water drops from 5.7 to 2–3 Hz) but turns JO-F → aBN1 on (7–16 Hz once connections under 3–5 synapses are gone). The model's correct JO-F prediction relies on many weak connections; which of them carry it (likely inhibitory ones, given the GABA result) is not yet tested.
- **Input rate.** Sugar → MN9 holds from 50 Hz up; water needs about 150 Hz.

## Most influential connections (ranked list)

Removing one cell-type → cell-type connection group at a time from each experiment's subcircuit (80 largest groups per experiment), ranked by the change in the readout. 23 of 480 removals change the readout by more than the noise floor (2 SE of a 10-vs-10 trial difference). Top of the list:

| Connection (FlyWire types) | Sign | Experiment | Readout change when removed |
|---|---|---|---|
| CB0465 → CB0701 (MN9) | inhibitory | sugar | MN9 85.8 → 114.1 Hz |
| DNge062 → CB0701 (MN9) | excitatory | sugar | 85.8 → 60.4 Hz |
| CB0553 → CB0701 (MN9) | excitatory | sugar + Ir94e | 48.5 → 24.1 Hz |
| LB1e (Ir94e GRNs) → CB0016 | excitatory | sugar + Ir94e | 48.5 → 72.3 Hz |
| LB3c (sugar GRNs) → CB0192 | excitatory | sugar + Ir94e | 48.5 → 33.9 Hz |
| DNge080 → DNge059 | excitatory | sugar | 85.8 → 74.5 Hz |
| CB0553 → CB0493 | excitatory | sugar | 85.8 → 74.5 Hz |
| LB3c → CB0616 | excitatory | sugar | 85.8 → 75.6 Hz |
| CB0553 → CB0701 (MN9) | excitatory | sugar + bitter | 9.4 → 2.7 Hz |
| JO-EV1 → AMMC028 | excitatory | JO-CE | aBN1 50.3 → 54.8 Hz |

These are the connections whose real strength would most change the model's feeding predictions, so they are the first candidates to measure. The grooming circuit is the opposite case: no single group moves aBN1 by more than about 9%, so its prediction is spread over many connections.

## What this means for Phase 5

- Corrections must stay inside the stable band. A free global scale above about 1.2× produces runaway activity, so the fit needs bounds and a pull toward Shiu's values (as the plan says).
- The fragile predictions are where corrections could help or hurt most: the inhibitory scales (GABA, glutamate separately) and the treatment of weak connections.
- A count rule (n^a or saturating) should be fitted together with the global scale, not on its own.
- Brian2's rule that input to a refractory neuron is discarded (Phase 2) is part of the model being corrected; it is kept as is.
