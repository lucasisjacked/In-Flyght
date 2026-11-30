#!/usr/bin/env bash
# Phase 7: runs the cross-validation folds and the final fit one after another
# (results/phase7/protocol.md section 6), committing and pushing after each
# step so nothing is lost if the session's machine goes away. Never touches the
# test set (src/fit7.py loads train rows only).
#
#   bash scripts/phase7_run_chain.sh
set -uo pipefail
cd "$(dirname "$0")/.."
BRANCH="$(git rev-parse --abbrev-ref HEAD)"
LOGF="results/phase7/chain.log"
mkdir -p results/phase7
say () { echo "[chain7 $(date -u +%H:%M:%S)] $*" | tee -a "$LOGF"; }

push () {
  for i in 1 2 3 4; do
    git push -q origin "$BRANCH" && return 0
    sleep $((2 ** i))
  done
  say "push failed after 4 tries"
}

commit () {
  git add results/phase7 2>/dev/null
  if ! git diff --cached --quiet; then
    git commit -q -m "$1"
    push
  fi
}

run_fit () {   # name, extra args; resumes from the saved CMA state, commits every ~30 min
  local name="$1"; shift
  [ -s "results/phase7/fit_result_$name.json" ] && [ -s "results/phase7/${name}_heldout.csv$( [ "$name" = v1_final ] && echo '' )" ] && { say "$name already done"; return 0; }
  [ "$name" = v1_final ] && [ -s results/phase7/v1_final_train.csv ] && { say "$name already done"; return 0; }
  python3 src/fit7.py --name "$name" "$@" >> "$LOGF" 2>&1 &
  local pid=$!
  while kill -0 "$pid" 2>/dev/null; do
    for _ in $(seq 90); do kill -0 "$pid" 2>/dev/null || break; sleep 20; done
    commit "Phase 7: $name fit in progress (CMA state and log so far)"
  done
  wait "$pid" || { say "$name failed"; return 1; }
  say "$name done"
  commit "Phase 7: $name finished"
}

for paper in franconville2018 shiu2022 shiu2024; do
  run_fit "v1_fold_$paper" --exclude "$paper" || exit 1
done
python3 src/cv7.py >> "$LOGF" 2>&1 || { say "cv summary failed"; exit 1; }
say "CV: $(python3 -c "import json; d=json.load(open('results/phase7/cv_summary.json')); print('v1', d['v1_cv_balanced_accuracy'], 'shiu', d['shiu_balanced_accuracy'], 'improvement', d['improvement_in_cv'])")"
commit "Phase 7: cross-validation summary (3 leave-one-paper-out folds)"
run_fit v1_final || exit 1
say "chain finished; test set not touched"
