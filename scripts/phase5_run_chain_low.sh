#!/usr/bin/env bash
# Phase 5, amendment 2: after the fit5 chain (scripts/phase5_run_chain.sh)
# finishes, fit fit5_low (global scale down to 0.6, warm start from fit5) and
# score it on train, committing and pushing as it goes. Stops before the test set.
#
#   bash scripts/phase5_run_chain_low.sh [PID_TO_WAIT_FOR]
set -uo pipefail
cd "$(dirname "$0")/.."
BRANCH="$(git rev-parse --abbrev-ref HEAD)"
LOGF="results/phase5/chain.log"
say () { echo "[chain-low $(date -u +%H:%M:%S)] $*" | tee -a "$LOGF"; }

push () {
  for i in 1 2 3 4; do
    git push -q origin "$BRANCH" && return 0
    sleep $((2 ** i))
  done
  say "push failed after 4 tries"
}

commit () {
  git add results/phase5 figures 2>/dev/null
  if ! git diff --cached --quiet; then
    git commit -q -m "$1"
    push
  fi
}

if [ "${1:-}" != "" ]; then
  say "waiting for process $1 (fit5 chain)"
  while kill -0 "$1" 2>/dev/null; do sleep 20; done
fi
[ -s results/phase5/fit_result.json ] && [ -s results/phase5/fit5_train.csv ] || { say "fit5 chain did not finish; not starting fit5_low"; exit 1; }

if [ ! -s results/phase5/fit_result_low.json ]; then
  python3 src/fit.py --model fit5_low >> "$LOGF" 2>&1 &
  FIT=$!
  while kill -0 "$FIT" 2>/dev/null; do
    for _ in $(seq 90); do kill -0 "$FIT" 2>/dev/null || break; sleep 20; done
    commit "Phase 5: fit5_low fit in progress (CMA state and log so far)"
  done
  wait "$FIT" || { say "fit5_low fit failed"; exit 1; }
fi
say "fit5_low fit done"
commit "Phase 5: fit5_low fit finished (fit_result_low.json)"

if [ ! -s results/phase5/fit5_low_train.csv ]; then
  python3 src/score.py --model fit5_low --side train >> "$LOGF" 2>&1 || { say "fit5_low train scoring failed"; exit 1; }
fi
say "fit5_low on train: $(python3 -c "import json; d=json.load(open('results/phase5/train_scores.json'))['fit5_low']; print('balanced accuracy', d['balanced_accuracy'])")"
commit "Phase 5: fit5_low on train (whole brain, 30 trials)"
say "chain-low finished; test set not touched"
