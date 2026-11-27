"""Phase 5: the weight-correction model.

Five parameters change Shiu's weights (w = sign * synapse count * w_syn):

  global      all weights x s                              s in [0.75, 1.2]
  gaba        inhibitory weights from GABA neurons x s      s in [0.25, 4]
  glutamate   inhibitory weights from glutamate neurons x s s in [0.25, 4]
  count_exp   w = sign * n^a * c * w_syn, with c = sum(n) / sum(n^a) over all
              connections, so total |weight| equals Shiu's   a in [0.5, 1.25]
  weak        connections of <= 2 synapses x s              s in [0, 2]

Bounds come from Phase 3 (results/phase3/README.md): runaway activity at
1.25-1.5x global weight, MN9 silent at 0.5x. Transmitter classes come from
the current FlyWire annotations' top_nt, as in Phase 3 (src/sensitivity.py,
EdgeTable); inhibitory neurons with any other top_nt are not scaled by gaba or
glutamate. The factors multiply: count rule first, then global, then the
transmitter and weak-connection scales.

Prior penalty (plan): lam * sum over the scales of (log s)^2 + lam * (a - 1)^2.
The weak-connection scale may be 0, where log is undefined, so its term is
lam * (s - 1)^2 instead (written into results/phase5/protocol.md).

At Shiu's parameters (all 1) the weights are bit-for-bit Shiu's.
"""
from __future__ import annotations

import math

import numpy as np

from sim_fast import PARAMS, Network
from sensitivity import EdgeTable

NAMES = ("global", "gaba", "glutamate", "count_exp", "weak")
BOUNDS = {"global": (0.75, 1.2), "gaba": (0.25, 4.0), "glutamate": (0.25, 4.0),
          "count_exp": (0.5, 1.25), "weak": (0.0, 2.0)}
SHIU = {k: 1.0 for k in NAMES}
LOG_SCALED = ("global", "gaba", "glutamate")     # optimized and penalized in log space
# Amendment 2 (results/phase5/protocol.md): model fit5_low, global scale down to 0.6.
BOUNDS_LOW = {**BOUNDS, "global": (0.6, 1.2)}
VALID = BOUNDS_LOW            # widest bounds of any named model; weights() checks against these


class WeightModel:
    def __init__(self, net: Network):
        self.et = EdgeTable(net)
        self.net = net
        self.n = self.et.count.astype(np.float64)
        self.s = self.et.sign.astype(np.float64)
        self.weak = self.et.count <= 2
        self.n_sum = float(self.n.sum())

    def weights(self, theta: dict) -> np.ndarray:
        """Signed weights in mV, one per connection, in the network's CSR order."""
        th = {**SHIU, **theta}
        for k, v in th.items():
            lo, hi = VALID[k]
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
            w[self.et.is_gaba] *= th["gaba"]
        if th["glutamate"] != 1.0:
            w[self.et.is_glu] *= th["glutamate"]
        if th["weak"] != 1.0:
            w[self.weak] *= th["weak"]
        return w


def prior(theta: dict, lam: float) -> float:
    th = {**SHIU, **theta}
    p = sum(math.log(th[k]) ** 2 for k in LOG_SCALED)
    p += (th["count_exp"] - 1.0) ** 2 + (th["weak"] - 1.0) ** 2
    return lam * p


# --- coordinates for the optimizer: each parameter mapped to [0, 1] ----------
def _lin(k, bounds=BOUNDS):
    lo, hi = bounds[k]
    return (math.log(lo), math.log(hi)) if k in LOG_SCALED else (lo, hi)


def to_unit(theta: dict, bounds=BOUNDS) -> np.ndarray:
    th = {**SHIU, **theta}
    out = []
    for k in NAMES:
        lo, hi = _lin(k, bounds)
        x = math.log(th[k]) if k in LOG_SCALED else th[k]
        out.append((x - lo) / (hi - lo))
    return np.array(out)


def from_unit(x, bounds=BOUNDS) -> dict:
    th = {}
    for k, xi in zip(NAMES, np.clip(np.asarray(x, dtype=float), 0.0, 1.0)):
        lo, hi = _lin(k, bounds)
        y = lo + xi * (hi - lo)
        th[k] = float(math.exp(y)) if k in LOG_SCALED else float(y)
    for k in NAMES:   # keep exact bounds after exp/log round trips
        lo, hi = bounds[k]
        th[k] = min(max(th[k], lo), hi)
    return th
