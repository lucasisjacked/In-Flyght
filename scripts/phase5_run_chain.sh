#!/usr/bin/env bash
# Phase 5: runs the remaining train-side steps one after another (protocol
# section 9, steps 1-4), committing and pushing after each so nothing is lost
# if the session's machine goes away. Stops before the test set: the one-shot
# test calls are made by hand after the fit has been looked at.
#
#   bash scripts/phase5_run_chain.sh [PID_TO_WAIT_FOR]
set -uo pipefail
cd "$(dirname "$0")/.."
BRANCH="$(git rev-parse --abbrev-ref HEAD)"
LOGF="results/phase5/chain.log"
mkdir -p results/phase5
say () { echo "[chain $(date -u +%H:%M:%S)] $*" | tee -a "$LOGF"; }

push () {
  for i in 1 2 3 4; do
    git push -q origin "$BRANCH" && return 0
    sleep $((2 ** i))
  done
  say "push failed after 4 tries"
}

commit () {   # commit results/phase5 and figures if anything changed
  git add results/phase5 figures 2>/dev/null
  if ! git diff --cached --quiet; then
    git commit -q -m "$1"
    push
  fi
}

if [ "${1:-}" != "" ]; then
  say "waiting for process $1 (Shiu baseline on train)"
  while kill -0 "$1" 2>/dev/null; do sleep 20; done
fi
[ -s results/phase5/baseline_train.csv ] || { python3 src/score.py --model shiu --side train >> "$LOGF" 2>&1 || { say "baseline failed"; exit 1; }; }
say "baseline done: $(python3 -c "import json; d=json.load(open('results/phase5/train_scores.json'))['shiu']; print('balanced accuracy', d['balanced_accuracy'])")"
commit "Phase 5: Shiu baseline on train (whole brain, 30 trials)"

if [ ! -s results/phase5/fit_circuits.csv ]; then
  python3 src/fit.py --check-circuits >> "$LOGF" 2>&1 || { say "circuit check failed"; exit 1; }
fi
say "circuits: $(cut -d, -f2 results/phase5/fit_circuits.csv | tail -n +2 | sort | uniq -c | tr '\n' ' ')"
commit "Phase 5: per-row fitting circuits checked against the whole brain at Shiu's weights"

if [ ! -s results/phase5/fit_result.json ]; then
  python3 src/fit.py >> "$LOGF" 2>&1 &
  FIT=$!
  while kill -0 "$FIT" 2>/dev/null; do
    for _ in $(seq 90); do kill -0 "$FIT" 2>/dev/null || break; sleep 20; done
    commit "Phase 5: fit in progress (CMA state and log so far)"
  done
  wait "$FIT" || { say "fit failed"; exit 1; }
fi
say "fit done"
commit "Phase 5: fit finished (fit_result.json)"

if [ ! -s results/phase5/fit5_train.csv ]; then
  python3 src/score.py --model fit5 --side train >> "$LOGF" 2>&1 || { say "fit5 train scoring failed"; exit 1; }
fi
python3 src/phase5_figures.py >> "$LOGF" 2>&1
say "fit5 on train: $(python3 -c "import json; d=json.load(open('results/phase5/train_scores.json'))['fit5']; print('balanced accuracy', d['balanced_accuracy'])")"
commit "Phase 5: fitted model on train (whole brain, 30 trials); figures"
say "chain finished; test set not touched"
