"""Phase 9: two cheap ideas for beating Shiu's raw weights, checked on TRAIN rows only.

Reads only saved Shiu predictions on the 194 training rows (results/phase5/baseline_train.csv,
results/phase7/v2/baseline_round2_train.csv). Touches no test row and runs no simulation.
Grouped 3-fold cross-validation over split groups, 200 (idea 1) or 60 (idea 2) random fold draws.

Idea 1: keep Shiu's weights, refit the readout cutoff (absolute Hz and fraction of control rate).
Idea 2: second-stage multinomial logistic model on the predicted change (size, relative size,
        baseline rate, number of neurons active), class-balanced, L2.
Both are compared with the default rule (change >= 2 Hz and p < 0.01) on the same rows.

  python3 -I scripts/phase9_train_only_checks.py     # writes results/phase9/train_only_checks.json
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "phase9" / "train_only_checks.json"
CLASSES = np.array([-1, 0, 1])


def ba(y, yh):
    return float(np.mean([np.mean(yh[y == k] == k) for k in (1, 0, -1) if (y == k).any()]))


def load():
    a = pd.read_csv(ROOT / "results/phase5/baseline_train.csv")
    b = pd.read_csv(ROOT / "results/phase7/v2/baseline_round2_train.csv")
    b["ctrl_mean_hz"] = b.ctrl_hz.map(lambda s: np.mean([float(x) for x in str(s).split(";")]))
    cols = ["exp_id", "group", "split_group", "outcome_sign", "pred_sign", "mean_delta_hz", "ctrl_mean_hz", "n_active_max"]
    return pd.concat([a[cols], b[cols]], ignore_index=True)


def folds(groups, rng):
    ug = np.unique(groups)
    perm = rng.permutation(ug)
    m = {g: i % 3 for i, g in enumerate(perm)}
    return np.array([m[g] for g in groups])


def rule(dl, c, ta, tr):
    big = (np.abs(dl) >= ta) & (np.abs(dl) / c >= tr)
    return np.where(big, np.sign(dl), 0).astype(int)


def idea1(d):
    y, dl, c = d.outcome_sign.values, d.mean_delta_hz.values, np.maximum(d.ctrl_mean_hz.values, 1.0)
    ga, gr = [2, 3, 4, 5, 7.5, 10, 15, 20], [0, 0.1, 0.2, 0.3, 0.5, 0.75, 1.0, 1.5]
    base = ba(y, d.pred_sign.values)
    rng = np.random.default_rng(0)
    res = []
    for _ in range(200):
        f = folds(d.split_group.values, rng)
        p = np.zeros(len(y), int)
        for k in range(3):
            tr = f != k
            best = max(((ba(y[tr], rule(dl[tr], c[tr], ta, rt)), -ta, -rt) for ta in ga for rt in gr))
            p[f == k] = rule(dl[f == k], c[f == k], -best[1], -best[2])
        res.append(ba(y, p))
    return dict(default_ba=round(base, 4), cv_ba_mean=round(float(np.mean(res)), 4), cv_ba_sd=round(float(np.std(res)), 4),
                share_of_draws_above_default=float(np.mean(np.array(res) > base)))


def fit(X, y, lam):
    mu, sd = X.mean(0), X.std(0) + 1e-9
    Z = np.c_[np.ones(len(X)), (X - mu) / sd]
    Y = np.stack([(y == k).astype(float) for k in CLASSES], 1)
    cw = np.array([1 / np.mean(y == k) if (y == k).any() else 0 for k in CLASSES]); cw /= cw.mean()
    wr = (Y * cw).sum(1)

    def f(W):
        W = W.reshape(Z.shape[1], 3); L = Z @ W; L -= L.max(1, keepdims=True); P = np.exp(L); P /= P.sum(1, keepdims=True)
        ll = -(wr * np.log((P * Y).sum(1) + 1e-12)).sum() / len(y) + lam * np.sum(W[1:] ** 2)
        G = Z.T @ ((P - Y) * wr[:, None]) / len(y); G[1:] += 2 * lam * W[1:]
        return ll, G.ravel()
    r = minimize(f, np.zeros(Z.shape[1] * 3), jac=True, method="L-BFGS-B")
    return mu, sd, r.x.reshape(Z.shape[1], 3)


def predict(m, X):
    mu, sd, W = m
    return CLASSES[(np.c_[np.ones(len(X)), (X - mu) / sd] @ W).argmax(1)]


def idea2(d):
    y, dl, c, n = d.outcome_sign.values, d.mean_delta_hz.values, d.ctrl_mean_hz.values, d.n_active_max.values
    s, la = np.sign(dl), np.log1p(np.abs(dl))
    lr = np.log1p(np.abs(dl) / np.maximum(c, 1))
    sets = {"size only": np.c_[s * la, la], "plus relative size": np.c_[s * la, la, s * lr, lr],
            "plus baseline rate": np.c_[s * la, la, s * lr, lr, np.log1p(c)],
            "plus neurons active": np.c_[s * la, la, s * lr, lr, np.log1p(c), np.log10(n + 1)]}
    base = ba(y, d.pred_sign.values)
    out = {"default_ba": round(base, 4)}
    for name, X in sets.items():
        for lam in (0.01, 0.1):
            rng = np.random.default_rng(1)
            res = []
            for _ in range(60):
                f = folds(d.split_group.values, rng)
                p = np.zeros(len(y), int)
                for k in range(3):
                    p[f == k] = predict(fit(X[f != k], y[f != k], lam), X[f == k])
                res.append(ba(y, p))
            out[f"{name}, lambda={lam}"] = dict(cv_ba_mean=round(float(np.mean(res)), 4), share_of_draws_above_default=float(np.mean(np.array(res) > base)))
    return out


if __name__ == "__main__":
    d = load()
    res = {"rows": int(len(d)), "idea1_refit_readout_cutoff": idea1(d), "idea2_second_stage_classifier": idea2(d)}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))
