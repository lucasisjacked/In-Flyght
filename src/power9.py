"""Phase 9: how many fresh rows could the pre-registered improvement rule detect?

Uses no benchmark rows and no model output. The rule is the one fixed in Phase 5 / Phase 7:
the 95% bootstrap interval of the balanced-accuracy difference lies above 0 AND the exact two-sided
sign test on rows where exactly one model is right gives p < 0.05.

Simplifications (stated, not hidden): rows are independent (the real test resamples split groups, which
only lowers power); the class mix is the training mix (+1 35%, 0 53%, -1 12%); a fraction q of rows
are 'discordant' (exactly one of the two models is right) and the new model is the right one on a
fraction w of them.

  python3 src/power9.py            # writes results/phase9/power.csv
"""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats

OUT = Path(__file__).resolve().parents[1] / "results" / "phase9" / "power.csv"
MIX = np.array([0.35, 0.53, 0.12])
N_SIM, N_BOOT = 300, 300


def one(n, q, w, rng):
    cls = rng.choice(3, size=n, p=MIX)
    disc = rng.random(n) < q
    win = disc & (rng.random(n) < w)
    lose = disc & ~win
    v = np.zeros(n)                       # +1: new model right, Shiu wrong; -1 the reverse
    v[win], v[lose] = 1.0, -1.0
    nk = np.array([max((cls == k).sum(), 1) for k in range(3)], float)
    wt = 1.0 / nk[cls] / (len(set(cls)) or 1)       # per-row weight so the sum is the balanced-accuracy difference
    diff = float((v * wt).sum())
    nw, nl = int(win.sum()), int(lose.sum())
    p = stats.binomtest(nw, nw + nl, 0.5).pvalue if nw + nl else 1.0
    idx = rng.integers(0, n, size=(N_BOOT, n))
    bs = (v[idx] * wt[idx]).sum(1)
    return diff, p, np.percentile(bs, 2.5) > 0


def main():
    rng = np.random.default_rng(9)
    rows = []
    for n in (50, 100, 200, 400, 800):
        for q in (0.05, 0.10, 0.20):
            for w in (0.6, 0.7, 0.8, 0.9):
                hits = [(p < 0.05) and ci for _, p, ci in (one(n, q, w, rng) for _ in range(N_SIM))]
                rows.append(dict(n_fresh_rows=n, share_calls_changed=q, share_of_changes_correct=w,
                                 power=round(float(np.mean(hits)), 3)))
    d = pd.DataFrame(rows)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    d.to_csv(OUT, index=False)
    print(d.pivot_table(index=["share_calls_changed", "share_of_changes_correct"], columns="n_fresh_rows", values="power").to_string())


if __name__ == "__main__":
    main()
