"""Synapse-weight models.

Shiu et al. give every connection the weight sign * synapse count * w_syn. Each
model here changes those weights with a few shared parameters ("knobs"). With
every knob at its default the weights are bit-for-bit Shiu's.

FiveKnobWeights (models fit5 and fit5_low)
  global      all weights x s
  gaba        inhibitory weights from GABA neurons x s
  glutamate   inhibitory weights from glutamate neurons x s
  count_exp   w = sign * n^a * c * w_syn, c = sum(n) / sum(n^a), so the total
              absolute weight stays the same
  weak        connections of <= 2 synapses x s

KnobWeights (models v1 and v2)
  global, count_exp, weak   as above
  ach, gaba, glu            all connections from neurons of that transmitter x s
  da, ser, oct              dopamine, serotonin, octopamine x s (may flip sign)
  conf_gamma                connections x conf^g, conf = confidence of the
                            presynaptic transmitter prediction (total unchanged)
  sign_update               where Shiu's sign disagrees with the current
                            transmitter annotation: x (1 - 2m)
  pre_sensory, pre_central, pre_ascdesc, pre_visual   (v2 only) outgoing
                            connections of that class of neuron x s

v1 and v2 also scale the input rate of the stimulated neurons by stimulation
method (the f_* knobs, applied in predict.py).
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from .simulator import PARAMS, Network

ROOT = Path(__file__).resolve().parents[1]


def _neuron_columns(net: Network, columns):
    tab = pd.read_parquet(ROOT / "data" / "neurons.parquet", columns=["model_index", *columns])
    return tab.set_index("model_index").reindex(range(net.n))


@dataclass(frozen=True)
class KnobSpec:
    """The knobs of one model: order, bounds, Shiu's values and which are fitted on a log scale."""
    names: tuple                # knobs that change weights
    method_names: tuple         # knobs that change stimulus rates
    bounds: dict
    default: dict
    log_scaled: tuple

    @property
    def all_names(self):
        return self.names + self.method_names


# --- five knobs -------------------------------------------------------------
FIVE_NAMES = ("global", "gaba", "glutamate", "count_exp", "weak")
_FIVE_BOUNDS = {"global": (0.75, 1.2), "gaba": (0.25, 4.0), "glutamate": (0.25, 4.0),
                "count_exp": (0.5, 1.25), "weak": (0.0, 2.0)}
_FIVE_DEFAULT = {k: 1.0 for k in FIVE_NAMES}
_FIVE_LOG = ("global", "gaba", "glutamate")
FIT5 = KnobSpec(FIVE_NAMES, (), _FIVE_BOUNDS, _FIVE_DEFAULT, _FIVE_LOG)
FIT5_LOW = KnobSpec(FIVE_NAMES, (), {**_FIVE_BOUNDS, "global": (0.6, 1.2)}, _FIVE_DEFAULT, _FIVE_LOG)


class FiveKnobWeights:
    def __init__(self, net: Network):
        signed = np.rint(net.weight / PARAMS["w_syn"]).astype(np.int64)     # signed synapse count
        count = np.abs(signed)
        sign = np.sign(signed)
        pre = np.repeat(np.arange(net.n), np.diff(net.indptr))
        pre_nt = _neuron_columns(net, ["top_nt"]).top_nt.fillna("").to_numpy()[pre]
        self.is_gaba = (sign < 0) & (pre_nt == "gaba")
        self.is_glu = (sign < 0) & (pre_nt == "glutamate")
        self.n = count.astype(np.float64)
        self.s = sign.astype(np.float64)
        self.weak = count <= 2
        self.n_sum = float(self.n.sum())

    def weights(self, theta: dict) -> np.ndarray:
        """Signed weights in mV, one per connection, in the network's CSR order."""
        th = {**_FIVE_DEFAULT, **theta}
        for k, v in th.items():
            lo, hi = FIT5_LOW.bounds[k]
            if not (lo - 1e-12 <= v <= hi + 1e-12):
                raise ValueError(f"{k} = {v} outside [{lo}, {hi}]")
        a = th["count_exp"]
        if a == 1.0:
            w = self.s * self.n
        else:
            na = self.n ** a
            w = self.s * na * (self.n_sum / float(na.sum()))
        w = w * PARAMS["w_syn"]
        if th["global"] != 1.0:
            w = w * th["global"]
        if th["gaba"] != 1.0:
            w[self.is_gaba] *= th["gaba"]
        if th["glutamate"] != 1.0:
            w[self.is_glu] *= th["glutamate"]
        if th["weak"] != 1.0:
            w[self.weak] *= th["weak"]
        return w


def five_knob_prior(theta: dict, lam: float) -> float:
    th = {**_FIVE_DEFAULT, **theta}
    p = sum(math.log(th[k]) ** 2 for k in _FIVE_LOG)
    p += (th["count_exp"] - 1.0) ** 2 + (th["weak"] - 1.0) ** 2
    return lam * p


# --- v1 and v2 knobs ----------------------------------------------------------
_V1_NAMES = ("global", "ach", "gaba", "glu", "da", "ser", "oct", "count_exp", "weak", "conf_gamma", "sign_update")
_V1_METHODS = ("f_opto_imaging", "f_opto_behavior", "f_taste")
_CLASS_NAMES = ("pre_sensory", "pre_central", "pre_ascdesc", "pre_visual")
_V1_BOUNDS = {"global": (0.6, 1.25), "ach": (0.5, 2.0), "gaba": (0.25, 4.0), "glu": (0.25, 4.0),
              "da": (-1.0, 2.0), "ser": (-1.0, 2.0), "oct": (-1.0, 2.0),
              "count_exp": (0.5, 1.25), "weak": (0.0, 2.0), "conf_gamma": (0.0, 2.0), "sign_update": (0.0, 1.0),
              "f_opto_imaging": (0.25, 2.0), "f_opto_behavior": (0.25, 2.0), "f_taste": (0.25, 2.0)}
_V1_DEFAULT = {"global": 1.0, "ach": 1.0, "gaba": 1.0, "glu": 1.0, "da": 1.0, "ser": 1.0, "oct": 1.0,
               "count_exp": 1.0, "weak": 1.0, "conf_gamma": 0.0, "sign_update": 0.0,
               "f_opto_imaging": 1.0, "f_opto_behavior": 1.0, "f_taste": 1.0}
_V1_LOG = ("global", "ach", "gaba", "glu") + _V1_METHODS
V1 = KnobSpec(_V1_NAMES, _V1_METHODS, _V1_BOUNDS, _V1_DEFAULT, _V1_LOG)

# v2: tighter excitation bounds (v1's let whole-brain activity run away), four
# presynaptic class knobs, and f_other for stimuli that are not optogenetic
V2 = KnobSpec(
    names=_V1_NAMES + _CLASS_NAMES,
    method_names=_V1_METHODS + ("f_other",),
    bounds={**_V1_BOUNDS, "global": (0.7, 1.15), "ach": (0.6, 1.6), "f_other": (0.25, 2.0),
            **{k: (0.5, 2.0) for k in _CLASS_NAMES}},
    default={**_V1_DEFAULT, **{k: 1.0 for k in _CLASS_NAMES}, "f_other": 1.0},
    log_scaled=_V1_LOG + _CLASS_NAMES + ("f_other",),
)
_LIMITS = {**V2.bounds, **V1.bounds}     # widest bounds of either model

_NT_KNOB = {"acetylcholine": "ach", "gaba": "gaba", "glutamate": "glu",
            "dopamine": "da", "serotonin": "ser", "octopamine": "oct"}
_SUPER_CLASSES = {"pre_sensory": ("sensory", "sensory_ascending"), "pre_central": ("central",),
                  "pre_ascdesc": ("ascending", "descending"),
                  "pre_visual": ("optic", "visual_projection", "visual_centrifugal")}


class KnobWeights:
    def __init__(self, net: Network):
        signed = np.rint(net.weight / PARAMS["w_syn"]).astype(np.int64)
        self.n = np.abs(signed).astype(np.float64)
        self.s = np.sign(signed).astype(np.float64)
        self.n_sum = float(self.n.sum())
        self.weak = self.n <= 2
        pre = np.repeat(np.arange(net.n), np.diff(net.indptr))
        tab = _neuron_columns(net, ["top_nt", "top_nt_conf", "super_class"])
        nt = tab.top_nt.astype(object).where(tab.top_nt.notna(), "").to_numpy()
        conf = tab.top_nt_conf.astype(float).to_numpy()
        conf = np.where(np.isfinite(conf), conf, float(np.nanmedian(conf)))
        pre_nt = nt[pre]
        self.masks = {k: pre_nt == t for t, k in _NT_KNOB.items()}
        implied = np.zeros(self.s.size)
        implied[self.masks["ach"]] = 1.0
        implied[self.masks["gaba"] | self.masks["glu"]] = -1.0
        self.disagree = (implied != 0) & (self.s != 0) & (implied != self.s)
        self._log_conf = np.log(conf[pre])
        sc = tab.super_class.astype(object).where(lambda s: s.notna(), "").to_numpy()
        self.class_masks = {k: np.isin(sc[pre], v) for k, v in _SUPER_CLASSES.items()}

    def weights(self, theta: dict) -> np.ndarray:
        """Signed weights in mV, one per connection, in the network's CSR order."""
        th = {**V2.default, **theta}
        for k, v in th.items():
            lo, hi = _LIMITS[k]
            if not (lo - 1e-12 <= v <= hi + 1e-12):
                raise ValueError(f"{k} = {v} outside [{lo}, {hi}]")
        a = th["count_exp"]
        if a == 1.0:
            n_eff = self.n
        else:
            na = self.n ** a
            n_eff = na * (self.n_sum / float(na.sum()))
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
        for k in _CLASS_NAMES:
            if th[k] != 1.0:
                w[self.class_masks[k]] *= th[k]
        return w


def knob_prior(spec: KnobSpec, theta: dict, lam: float) -> float:
    """lam * sum of squared distances from Shiu (log distance for log-scaled knobs)."""
    th = {**spec.default, **theta}
    p = 0.0
    for k in spec.all_names:
        if k in spec.log_scaled:
            p += math.log(th[k]) ** 2
        else:
            p += (th[k] - spec.default[k]) ** 2
    return lam * p
