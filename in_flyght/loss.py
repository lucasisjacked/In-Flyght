"""A smooth version of 1 - balanced accuracy, used to fit v1 and v2.

The readout rule has two hard tests (size and p value). Each is replaced by a
logistic gate:

  size gate      a_pos = sigmoid((m - 2) / T_hz),  a_neg = sigmoid((-m - 2) / T_hz)
  evidence gate  s     = sigmoid((|t| - t_crit) / T_t),  t = m / se,
                 t_crit = the two-sided p < 0.01 critical value
  P(+1) = a_pos * s,  P(-1) = a_neg * s,  P(0) = 1 - P(+1) - P(-1)

As T_hz and T_t go to 0 the loss goes to 1 - balanced accuracy. Each row costs
1 - P(its true class). Classes count equally, and one paper may hold at most
`cap` of a class's weight.
"""
from __future__ import annotations

import numpy as np
from scipy import stats
from scipy.special import expit

MIN_DELTA_HZ = 2.0
ALPHA = 0.01
SE_FLOOR_HZ = 1e-3


def class_probs(delta_trials, t_hz: float, t_t: float):
    """(P(+1), P(0), P(-1)) for one row from its per-trial differences."""
    d = np.asarray(delta_trials, dtype=float)
    n = d.size
    m = float(d.mean())
    sd = float(d.std(ddof=1)) if n > 1 else 0.0
    se = max(sd / np.sqrt(n), SE_FLOOR_HZ)
    tcrit = float(stats.t.ppf(1 - ALPHA / 2, max(n - 1, 1)))
    s = float(expit((abs(m) / se - tcrit) / t_t))
    pos = float(expit((m - MIN_DELTA_HZ) / t_hz)) * s
    neg = float(expit((-m - MIN_DELTA_HZ) / t_hz)) * s
    return pos, max(0.0, 1.0 - pos - neg), neg


def row_costs(res, outcomes, t_hz: float, t_t: float) -> np.ndarray:
    """1 - P(true class), in the order of `outcomes` (a Series indexed by exp_id)."""
    by = dict(zip(res.exp_id, res.delta_hz))
    out = []
    for e, y in outcomes.items():
        p_pos, p_zero, p_neg = class_probs(by[e], t_hz, t_t)
        out.append(1.0 - {1: p_pos, 0: p_zero, -1: p_neg}[int(y)])
    return np.asarray(out)


def row_weights(classes, papers, cap: float | None) -> np.ndarray:
    """Weights so each class counts equally and no paper holds more than `cap`
    of any class. Weights sum to 1 within a class."""
    classes, papers = np.asarray(classes), np.asarray(papers)
    w = np.zeros(len(classes))
    for c in np.unique(classes):
        idx = np.flatnonzero(classes == c)
        ww = np.ones(idx.size)
        pp = papers[idx]
        if cap is not None:
            ups = np.unique(pp)
            if cap * ups.size < 1.0 - 1e-12:
                cap_c = 1.0 / ups.size       # no feasible cap below equal shares
            else:
                cap_c = cap
            for _ in range(200):
                ww = ww / ww.sum()
                share = {u: ww[pp == u].sum() for u in ups}
                over = [u for u in ups if share[u] > cap_c + 1e-12]
                if not over:
                    break
                fixed = np.isin(pp, over)
                for u in over:
                    ww[pp == u] *= cap_c / share[u]
                rest = ~fixed
                if rest.any():
                    ww[rest] *= (1.0 - sum(ww[pp == u].sum() for u in over)) / ww[rest].sum()
        w[idx] = ww / ww.sum()
    return w


def smooth_loss(res, outcomes, weights, t_hz: float, t_t: float) -> tuple[float, dict]:
    """Sum over classes of the weighted class cost, divided by the number of classes."""
    cost = row_costs(res, outcomes, t_hz, t_t)
    y = outcomes.to_numpy()
    classes = [c for c in (1, 0, -1) if (y == c).any()]
    per = {c: float((cost[y == c] * weights[y == c]).sum()) for c in classes}
    return float(np.mean(list(per.values()))), {f"cost_{c:+d}": round(v, 4) for c, v in per.items()}
