#!/usr/bin/env bash
# Phase 5, amendment 3: after the fit5 chain finishes (fit5 scored on train and
# committed), score shiu and fit5 on the test set, once each, and compare them.
# fit5_low is tested separately after its own fit is committed.
#
#   bash scripts/phase5_run_tests.sh [PID_TO_WAIT_FOR]
set -uo pipefail
cd "$(dirname "$0")/.."
BRANCH="$(git rev-parse --abbrev-ref HEAD)"
LOGF="results/phase5/chain.log"
say () { echo "[tests $(date -u +%H:%M:%S)] $*" | tee -a "$LOGF"; }

commit () {
  while [ -f .git/index.lock ]; do sleep 2; done
  git add results/phase5 figures 2>/dev/null
  if ! git diff --cached --quiet; then
    git commit -q -m "$1"
    for i in 1 2 3 4; do git push -q origin "$BRANCH" && break; sleep $((2 ** i)); done
  fi
}

if [ "${1:-}" != "" ]; then
  say "waiting for process $1 (fit5 chain: fit5 on train)"
  while kill -0 "$1" 2>/dev/null; do sleep 20; done
fi
[ -s results/phase5/fit5_train.csv ] || { say "fit5 has not been scored on train; not testing"; exit 1; }

for m in shiu fit5; do
  if [ ! -s "results/phase5/${m}_test.csv" ]; then
    say "test: $m (one call, ever)"
    python3 src/score.py --model "$m" --test >> "$LOGF" 2>&1 || { say "test call for $m failed"; exit 1; }
    commit "Phase 5: $m scored on the test set (one call)"
  fi
done
python3 src/score.py --compare fit5 shiu >> "$LOGF" 2>&1 || { say "comparison failed"; exit 1; }
python3 src/phase5_figures.py >> "$LOGF" 2>&1
say "fit5 vs shiu on test: $(python3 -c "
import json; d=json.load(open('results/phase5/test_comparison_fit5_vs_shiu.json')); b=d['bootstrap']; s=d['sign_test']
print(f\"BA difference {b['difference']:+.4f} (95% CI {b['ci95_low']:+.4f} to {b['ci95_high']:+.4f}); sign test {s['only_a_right']} vs {s['only_b_right']}, p = {s['p_two_sided']}; improvement: {d['improvement']}\")")"
commit "Phase 5: test comparison fit5 vs shiu (bootstrap over split groups, sign test)"
say "tests finished (shiu, fit5); fit5_low not tested yet"
