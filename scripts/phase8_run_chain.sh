#!/usr/bin/env bash
# Phase 7 version 2: group-level folds 1-3 (paper-level fold 1 was run by hand), the cross-validation summary, then the final fit, one after another
# (results/phase7/protocol_v2.md), committing and pushing after each step. Train rows only.
#   nohup setsid bash scripts/phase8_run_chain.sh > /tmp/chain8_stdout.log 2>&1 < /dev/null & disown
set -uo pipefail
cd "$(dirname "$0")/.."
BRANCH="$(git rev-parse --abbrev-ref HEAD)"
LOGF="results/phase7/v2/chain.log"
say () { echo "[chain8 $(date -u +%H:%M:%S)] $*" | tee -a "$LOGF"; }
push () { for i in 1 2 3 4; do git push -q origin "$BRANCH" && return 0; sleep $((2 ** i)); done; say "push failed after 4 tries"; }
commit () {
  git add results/phase7/v2 2>/dev/null
  if ! git diff --cached --quiet; then
    git commit -q -m "$1"
    push
  fi
}
run_fit () {   # name, fold-arg...
  local name="$1"; shift
  if [ "$name" = v2_final ]; then
    [ -s "results/phase7/v2/fit_result_$name.json" ] && { say "$name already done"; return 0; }
  else
    [ -s "results/phase7/v2/${name}_heldout.csv" ] && { say "$name already done"; return 0; }
  fi
  python3 src/fit8.py --name "$name" "$@" >> "$LOGF" 2>&1 &
  local pid=$!
  while kill -0 "$pid" 2>/dev/null; do
    for _ in $(seq 90); do kill -0 "$pid" 2>/dev/null || break; sleep 20; done
    commit "Phase 7 v2: $name in progress (CMA state, log, scored chunks)"
  done
  wait "$pid" || { say "$name failed"; return 1; }
  say "$name done"
  commit "Phase 7 v2: $name finished"
}
for k in 1 2 3; do run_fit "v2g_fold$k" --fold "$k" --scheme group || exit 1; done
python3 src/cv8.py --prefix v2g >> "$LOGF" 2>&1 || { say "cv summary failed"; exit 1; }
say "CV (group-level): $(python3 -c "import json; d=json.load(open('results/phase7/v2/cv_summary_v2g.json')); print('v2', d['v2_cv_balanced_accuracy'], 'shiu', d['shiu_balanced_accuracy'], 'improvement', d['improvement_in_cv'])")"
commit "Phase 7 v2: cross-validation summary"
run_fit v2_final || exit 1
say "chain finished; test set not touched"
