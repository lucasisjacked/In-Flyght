#!/usr/bin/env bash
# Final fits for the one-time test: v1_final (resumes from generation 2), then v2_final. Train rows only.
# The in-sample train scoring is skipped (--no-score for v1; fit8 never scores a final fit): only the fitted weights are needed.
#   nohup setsid bash scripts/final_fits.sh > /tmp/final_fits_stdout.log 2>&1 < /dev/null & disown
set -uo pipefail
cd "$(dirname "$0")/.."
BRANCH="$(git rev-parse --abbrev-ref HEAD)"
LOGF="results/phase7/final_fits.log"
say () { echo "[final_fits $(date -u +%H:%M:%S)] $*" | tee -a "$LOGF"; }
push () { for i in 1 2 3 4; do git push -q origin "$BRANCH" && return 0; sleep $((2 ** i)); done; say "push failed after 4 tries"; }
commit () {
  git add results/phase7 2>/dev/null
  if ! git diff --cached --quiet; then
    git commit -q -m "$1"
    push
  fi
}
run () {   # label, result-file, command...
  local label="$1" done_file="$2"; shift 2
  [ -s "$done_file" ] && { say "$label already done"; return 0; }
  "$@" >> "$LOGF" 2>&1 &
  local pid=$!
  while kill -0 "$pid" 2>/dev/null; do
    for _ in $(seq 90); do kill -0 "$pid" 2>/dev/null || break; sleep 20; done
    commit "Final fits: $label in progress (CMA state and log)"
  done
  wait "$pid" || { say "$label failed"; return 1; }
  say "$label done"
  commit "Final fits: $label finished"
}
run v1_final results/phase7/fit_result_v1_final.json python3 src/fit7.py --name v1_final --no-score || exit 1
run v2_final results/phase7/v2/fit_result_v2_final.json python3 src/fit8.py --name v2_final || exit 1
say "all final fits done"
