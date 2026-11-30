"""Phase 7: weight knobs, tiers 1 and 2 (results/phase7/plan.md, section 2).

Shiu's weight for a connection is sign * synapse count * w_syn. The knobs:

Tier 1 (transmitter level)
  global      all weights x s                                   [0.6, 1.25]   log
  ach         connections from acetylcholine neurons x s        [0.5, 2]      log
  gaba        connections from GABA neurons x s                 [0.25, 4]     log
  glu         connections from glutamate neurons x s            [0.25, 4]     log
  da          connections from dopamine neurons x s (signed)    [-1, 2]       linear
  ser         connections from serotonin neurons x s (signed)   [-1, 2]       linear
  oct         connections from octopamine neurons x s (signed)  [-1, 2]       linear
  count_exp   w = sign * n^a * c, c = sum(n) / sum(n^a)         [0.5, 1.25]   linear
  weak        connections of <= 2 synapses x s                  [0, 2]        linear

Tier 2 (where the wiring data is unsure)
  conf_gamma  connections x conf^g, conf = the presynaptic neuron's top_nt_conf,
              normalized so total |weight| stays the same      [0, 2]        linear
  sign_update connections whose Shiu sign disagrees with the presynaptic neuron's
              current top_nt (acetylcholine -> +, GABA or glutamate -> -) x (1 - 2m):
              m = 0 is Shiu's sign, m = 1 the current annotation's sign   [0, 1]

Transmitter classes are the presynaptic neuron's top_nt in FlyWire annotations
v3.2.0 (data/neurons.parquet). Unlike Phase 5 (which scaled only the
inhibitory weights of GABA and glutamate neurons), a transmitter scale here
applies to every connection of that transmitter class, whatever Shiu's sign:
the sign is set separately by sign_update. Neurons with no top_nt get no
transmitter scale; their missing confidence counts as the median confidence.
The signed modulatory knobs (da, ser, oct) let the data choose the sign:
Shiu's model makes 5,897 of 5,905 dopamine, 2,127 of 2,201 serotonin and 192
of 210 octopamine neurons excitatory.

All factors multiply. At the defaults (SHIU) the weights are bit-for-bit
Shiu's (scripts/phase7_checks.py).
"""
from __future__ import annotations

import math

import numpy as np
import pandas as pd

from sim_fast import PARAMS, ROOT, Network

NAMES = ("global", "ach", "gaba", "glu", "da", "ser", "oct", "count_exp", "weak", "conf_gamma", "sign_update")
# Tier 4 (stimulus strength per stimulation method): factors on the 150 Hz input rate.
# They don't change weights; src/predict7.py applies them. For two-input rows they
# scale the second set only (the sugar rate stays at its calibrated value).
METHOD_NAMES = ("f_opto_imaging", "f_opto_behavior", "f_taste")
ALL_NAMES = NAMES + METHOD_NAMES
TIER = {"global": 1, "ach": 1, "gaba": 1, "glu": 1, "da": 1, "ser": 1, "oct": 1, "count_exp": 1, "weak": 1,
        "conf_gamma": 2, "sign_update": 2, "f_opto_imaging": 4, "f_opto_behavior": 4, "f_taste": 4}
BOUNDS = {"global": (0.6, 1.25), "ach": (0.5, 2.0), "gaba": (0.25, 4.0), "glu": (0.25, 4.0),
          "da": (-1.0, 2.0), "ser": (-1.0, 2.0), "oct": (-1.0, 2.0),
          "count_exp": (0.5, 1.25), "weak": (0.0, 2.0), "conf_gamma": (0.0, 2.0), "sign_update": (0.0, 1.0),
          "f_opto_imaging": (0.25, 2.0), "f_opto_behavior": (0.25, 2.0), "f_taste": (0.25, 2.0)}
SHIU = {"global": 1.0, "ach": 1.0, "gaba": 1.0, "glu": 1.0, "da": 1.0, "ser": 1.0, "oct": 1.0,
        "count_exp": 1.0, "weak": 1.0, "conf_gamma": 0.0, "sign_update": 0.0,
        "f_opto_imaging": 1.0, "f_opto_behavior": 1.0, "f_taste": 1.0}
LOG_SCALED = ("global", "ach", "gaba", "glu") + METHOD_NAMES
NT_KNOB = {"acetylcholine": "ach", "gaba": "gaba", "glutamate": "glu",
           "dopamine": "da", "serotonin": "ser", "octopamine": "oct"}


class WeightModel7:
    def __init__(self, net: Network):
        self.net = net
        signed = np.rint(net.weight / PARAMS["w_syn"]).astype(np.int64)
        self.n = np.abs(signed).astype(np.float64)
        self.s = np.sign(signed).astype(np.float64)
        self.n_sum = float(self.n.sum())
        self.weak = self.n <= 2
        pre = np.repeat(np.arange(net.n), np.diff(net.indptr))
        tab = pd.read_parquet(ROOT / "data" / "neurons.parquet", columns=["model_index", "top_nt", "top_nt_conf"])
        tab = tab.set_index("model_index").reindex(range(net.n))
        nt = tab.top_nt.astype(object).where(tab.top_nt.notna(), "").to_numpy()
        conf = tab.top_nt_conf.astype(float).to_numpy()
        conf = np.where(np.isfinite(conf), conf, float(np.nanmedian(conf)))
        self.pre_nt = nt[pre]
        self.pre_conf = conf[pre]
        self.masks = {k: self.pre_nt == t for t, k in NT_KNOB.items()}
        implied = np.zeros(self.s.size)
        implied[self.masks["ach"]] = 1.0
        implied[self.masks["gaba"] | self.masks["glu"]] = -1.0
        self.disagree = (implied != 0) & (self.s != 0) & (implied != self.s)
        self._log_conf = np.log(self.pre_conf)

    def counts(self, a: float) -> np.ndarray:
        if a == 1.0:
            return self.n
        na = self.n ** a
        return na * (self.n_sum / float(na.sum()))

    def weights(self, theta: dict) -> np.ndarray:
        """Signed weights in mV, one per connection, in the network's CSR order."""
        th = {**SHIU, **theta}
        for k, v in th.items():
            lo, hi = BOUNDS[k]
            if not (lo - 1e-12 <= v <= hi + 1e-12):
                raise ValueError(f"{k} = {v} outside [{lo}, {hi}]")
        n_eff = self.counts(th["count_exp"])
        w = self.s * n_eff
        w = w * PARAMS["w_syn"]
        if th["global"] != 1.0:
            w = w * th["global"]
        if th["sign_update"] != 0.0:
            w[self.disagree] *= (1.0 - 2.0 * th["sign_update"])
        for k in ("ach", "gaba", "glu", "da", "ser", "oct"):
            if th[k] != 1.0:
                w[self.masks[k]] *= th[k]
        if th["conf_gamma"] != 0.0:
            f = np.exp(th["conf_gamma"] * self._log_conf)
            c = float(n_eff.sum()) / float((n_eff * f).sum())     # total |weight| unchanged
            w = w * (f * c)
        if th["weak"] != 1.0:
            w[self.weak] *= th["weak"]
        return w


def prior(theta: dict, lam: float) -> float:
    """lam * sum of squared distances from Shiu: log scale for the four scales,
    linear for the others (signed knobs, count exponent, weak, conf, sign)."""
    th = {**SHIU, **theta}
    p = 0.0
    for k in ALL_NAMES:
        if k in LOG_SCALED:
            p += math.log(th[k]) ** 2
        else:
            p += (th[k] - SHIU[k]) ** 2
    return lam * p
