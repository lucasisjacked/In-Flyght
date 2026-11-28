"""Phase 7: a smooth loss that equals 1 - balanced accuracy in the limit
(results/phase7/plan.md, section 3).

Scoring rule (src/score.py classify): per row, deltas d_t over trials;
+1 if mean >= 2 Hz and p < 0.01, -1 if mean <= -2 Hz and p < 0.01, else 0.
The smooth version replaces the two hard tests with logistic gates:

  size gate     a_pos = sigmoid((m - 2) / T_hz),  a_neg = sigmoid((-m - 2) / T_hz)
  evidence gate s     = sigmoid((|t| - t_crit) / T_t),  t = m / se, se = sd / sqrt(n),
                t_crit = the two-sided p < 0.01 critical value for n - 1 degrees of freedom
  P(+1) = a_pos * s,  P(-1) = a_neg * s,  P(0) = 1 - P(+1) - P(-1)

As T_hz and T_t go to 0 these become the 0/1 indicators of the scoring rule, so
the loss goes to 1 - balanced accuracy of the fit trials. Each row's cost is
1 - P(its outcome class): a row can't cost more than 1, however far off.

Class balance, like the score: mean over rows within each class, then mean over
the classes present. Paper balance: a paper's rows in one class may carry at
most `cap` of that class's total weight (rows of a paper that is over the cap
are scaled down together, the rest scaled up, repeated until stable). The
weights depend only on the rows, not on the model.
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
    """1 - P(true class), in the order of `outcomes` (a Series indexed by exp_id);
    res is a predict DataFrame with exp_id and delta_hz (per-trial arrays)."""
    by = dict(zip(res.exp_id, res.delta_hz))
    out = []
    for e, y in outcomes.items():
        p_pos, p_zero, p_neg = class_probs(by[e], t_hz, t_t)
        out.append(1.0 - {1: p_pos, 0: p_zero, -1: p_neg}[int(y)])
    return np.asarray(out)


def row_weights(classes, papers, cap: float | None) -> np.ndarray:
    """Weights so each class counts equally and no paper holds more than `cap`
    of any class (cap=None: plain class balance). Weights sum to 1 within a class."""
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
    """Class-balanced smooth loss: sum over classes of the class mean cost, divided
    by the number of classes. weights from row_weights (sum 1 within each class)."""
    cost = row_costs(res, outcomes, t_hz, t_t)
    y = outcomes.to_numpy()
    classes = [c for c in (1, 0, -1) if (y == c).any()]
    per = {c: float((cost[y == c] * weights[y == c]).sum()) for c in classes}
    return float(np.mean(list(per.values()))), {f"cost_{c:+d}": round(v, 4) for c, v in per.items()}
