"""Phase 5, step 4: synthetic checks of src/score.py (no simulation).

- readout rule: +2.5 Hz with small p -> +1; +1.1 Hz -> 0; -3 Hz -> -1;
  all-zero -> 0; +2.5 Hz but noisy (large p) -> 0; constant nonzero -> sign
- balanced accuracy against a hand-worked example
- test lock: refused without split.csv, for unnamed models, and on a second
  call for the same model; allowed again after a call that crashed before
  producing a score
- bootstrap and sign test on a small made-up case

Usage: python3 scripts/phase5_score_test.py
"""
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import score  # noqa: E402


def expect_refusal(fn, what):
    try:
        fn()
    except SystemExit as e:
        print(f"  refused as expected ({what}): {e}")
        return
    raise AssertionError(f"not refused: {what}")


def main():
    rng = np.random.default_rng(0)
    noise = rng.normal(0, 0.5, 30)
    noise -= noise.mean()                        # exact means below

    # readout rule
    c, m, p = score.classify(2.5 + noise)
    print(f"+2.5 Hz, sd 0.5: class {c}, mean {m:.2f}, p {p:.1e}"); assert c == 1 and p < 0.01
    c, m, p = score.classify(1.1 + noise)
    print(f"+1.1 Hz, sd 0.5: class {c}, p {p:.1e}"); assert c == 0 and p < 0.01   # significant but under 2 Hz
    c, m, p = score.classify(-3.0 + noise)
    print(f"-3.0 Hz, sd 0.5: class {c}, p {p:.1e}"); assert c == -1
    c, m, p = score.classify(np.zeros(30))
    print(f"all zero: class {c}, p {p}"); assert c == 0 and p == 1.0
    wide = rng.normal(0, 20, 30); wide += 2.5 - wide.mean()
    c, m, p = score.classify(wide)
    print(f"+2.5 Hz, sd 20: class {c}, p {p:.2f}"); assert c == 0 and p >= 0.01
    c, m, p = score.classify(np.full(30, -2.0))
    print(f"constant -2.0 Hz: class {c}, p {p}"); assert c == -1
    c, m, p = score.classify(np.full(30, 1.9))
    print(f"constant +1.9 Hz: class {c}"); assert c == 0

    # balanced accuracy, worked by hand:
    # truth  +1 +1 +1 +1  0  0  0  0  0  0 -1 -1
    # pred   +1 +1  0 -1  0  0  0  0 +1 -1 -1  0
    # recall +1: 2/4 = 0.5; 0: 4/6 = 0.6667; -1: 1/2 = 0.5; mean = 0.5556
    y = [1, 1, 1, 1, 0, 0, 0, 0, 0, 0, -1, -1]
    yh = [1, 1, 0, -1, 0, 0, 0, 0, 1, -1, -1, 0]
    ba = score.balanced_accuracy(y, yh)
    print(f"balanced accuracy (hand: (0.5 + 4/6 + 0.5) / 3 = 0.5556): {ba:.4f}")
    assert abs(ba - (0.5 + 4 / 6 + 0.5) / 3) < 1e-12
    # a class absent from the truth is left out of the mean
    assert abs(score.balanced_accuracy([1, 1, 0], [1, 0, 0]) - (0.5 + 1.0) / 2) < 1e-12
    print(score.confusion(y, yh).to_string())

    # test lock, in a temporary directory
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        log, split = tmp / "score_log.csv", tmp / "split.csv"
        kw = dict(log_path=log, split_path=split, require_committed=False)
        expect_refusal(lambda: score.check_test_allowed("shiu", **kw), "no split.csv")
        split.write_text("exp_id,side\n")
        expect_refusal(lambda: score.check_test_allowed("fit7", **kw), "model not in protocol")
        score.check_test_allowed("shiu", **kw)                      # first call allowed
        pd.DataFrame([{"call_id": "a", "timestamp": "t0", "model": "shiu", "side": "test",
                       "status": "crashed_before_score"}]).to_csv(log, index=False)
        score.check_test_allowed("shiu", **kw)                      # crashed before a score: may retry
        print("  allowed as expected (retry after a crash with no score)")
        pd.DataFrame([{"call_id": "a", "timestamp": "t0", "model": "shiu", "side": "test", "status": "scored"},
                      {"call_id": "b", "timestamp": "t1", "model": "fit5", "side": "train", "status": "scored"}]
                     ).to_csv(log, index=False)
        expect_refusal(lambda: score.check_test_allowed("shiu", **kw), "second test call for shiu")
        score.check_test_allowed("fit5", **kw)                      # a train entry doesn't block test
        print("  allowed as expected (fit5 has only a train entry)")
    expect_refusal(lambda: score.check_test_allowed("fit5", log_path=ROOT / "nonexistent.csv",
                                                    fit_results=[ROOT / "nonexistent_fit_result.json"]),
                   "a fit result missing or not committed")

    # bootstrap and sign test on a made-up case: A right on the 2 -1 rows where B is wrong, B never better
    a = pd.DataFrame({"exp_id": [f"r{i}" for i in range(12)], "split_group": [f"g{i // 2}" for i in range(12)],
                      "outcome_sign": y, "pred_sign": y})
    b = a.assign(pred_sign=[1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0])
    bs, st = score.bootstrap_difference(a, b, n_boot=2000), score.sign_test(a, b)
    print(f"bootstrap: {bs}; sign test: {st}")
    assert bs["difference"] > 0 and st["only_a_right"] == 2 and st["only_b_right"] == 0
    print("all score checks passed")


if __name__ == "__main__":
    main()
