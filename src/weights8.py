"""Phase 7 version 2: weight knobs = version 1's knobs (src/weights7.py) with tighter excitation
bounds, a stimulus factor for non-optogenetic stimuli, and four presynaptic class knobs.

New in version 2
  f_other        stimulus-rate factor for round-2 rows that are not optogenetic / P2X2 / TrpA1 stimulation
                 (natural odor or taste, electrical nerve stimulation, current injection) and are not
                 calibration rows. Calibration rows (sugar -> MN9) keep their calibrated rate.
  pre_sensory    all outgoing connections of sensory + sensory_ascending neurons x s       [0.5, 2] log
  pre_central    ... of central neurons                                                      [0.5, 2] log
  pre_ascdesc    ... of ascending + descending neurons                                       [0.5, 2] log
  pre_visual     ... of optic, visual_projection and visual_centrifugal neurons              [0.5, 2] log
  (neurons of other super classes, and with no class, are untouched.)

Tighter bounds (version 1 fits pushed whole-brain excitation into a runaway that its 4-hop fit circuits
could not show, see STATUS.md): global [0.7, 1.15] (was [0.6, 1.25]), ach [0.6, 1.6] (was [0.5, 2]).

With every knob at its default the weights are bit-for-bit Shiu's (WeightModel7 at its defaults,
class factors skipped when equal to 1).
"""
from __future__ import annotations

import math

import numpy as np
import pandas as pd

import weights7 as W7
from sim_fast import ROOT, Network

CLASS_NAMES = ("pre_sensory", "pre_central", "pre_ascdesc", "pre_visual")
NAMES = W7.NAMES + CLASS_NAMES
METHOD_NAMES = W7.METHOD_NAMES + ("f_other",)
ALL_NAMES = NAMES + METHOD_NAMES
BOUNDS = dict(W7.BOUNDS)
BOUNDS.update({"global": (0.7, 1.15), "ach": (0.6, 1.6), "f_other": (0.25, 2.0)})
BOUNDS.update({k: (0.5, 2.0) for k in CLASS_NAMES})
SHIU = dict(W7.SHIU)
SHIU.update({k: 1.0 for k in CLASS_NAMES}); SHIU["f_other"] = 1.0
LOG_SCALED = tuple(W7.LOG_SCALED) + CLASS_NAMES + ("f_other",)
SUPER = {"pre_sensory": ("sensory", "sensory_ascending"), "pre_central": ("central",),
         "pre_ascdesc": ("ascending", "descending"),
         "pre_visual": ("optic", "visual_projection", "visual_centrifugal")}


class WeightModel8(W7.WeightModel7):
    def __init__(self, net: Network):
        super().__init__(net)
        pre = np.repeat(np.arange(net.n), np.diff(net.indptr))
        tab = pd.read_parquet(ROOT / "data" / "neurons.parquet", columns=["model_index", "super_class"])
        sc = tab.set_index("model_index").reindex(range(net.n)).super_class.astype(object).where(lambda s: s.notna(), "").to_numpy()
        self.pre_super = sc[pre]
        self.class_masks = {k: np.isin(self.pre_super, v) for k, v in SUPER.items()}

    def weights(self, theta: dict) -> np.ndarray:
        th = {**SHIU, **theta}
        for k, v in th.items():
            lo, hi = BOUNDS[k]
            if not (lo - 1e-12 <= v <= hi + 1e-12):
                raise ValueError(f"{k} = {v} outside [{lo}, {hi}]")
        base = {k: th[k] for k in W7.NAMES}
        # version 1 pipeline (its own bounds are wider, so the v2 bounds above are the binding ones)
        w = super().weights(base)
        for k in CLASS_NAMES:
            if th[k] != 1.0:
                w[self.class_masks[k]] *= th[k]
        return w


def prior(theta: dict, lam: float) -> float:
    th = {**SHIU, **theta}
    p = 0.0
    for k in ALL_NAMES:
        if k in LOG_SCALED:
            p += math.log(th[k]) ** 2
        else:
            p += (th[k] - SHIU[k]) ** 2
    return lam * p
