#!/usr/bin/env bash
# Waits for the two final fits (scripts/final_fits.sh), then runs the one-time final test of every model
# (src/final_test.py, gated by Amendment 2 in results/phase7/protocol_v2.md) and the report.
#   nohup setsid bash scripts/final_test_chain.sh > /tmp/final_test_stdout.log 2>&1 < /dev/null & disown
set -uo pipefail
cd "$(dirname "$0")/.."
BRANCH="$(git rev-parse --abbrev-ref HEAD)"
LOGF="results/phase7/final_test.log"
say () { echo "[final_test_chain $(date -u +%H:%M:%S)] $*" | tee -a "$LOGF"; }
push () { for i in 1 2 3 4; do git push -q origin "$BRANCH" && return 0; sleep $((2 ** i)); done; say "push failed after 4 tries"; }
commit () {
  git add results/phase7 2>/dev/null
  if ! git diff --cached --quiet; then
    git commit -q -m "$1"
    push
  fi
}
until grep -q "all final fits done" results/phase7/final_fits.log 2>/dev/null; do
  pgrep -f "final_fits.sh" > /dev/null || { say "final_fits.sh is not running and the fits are not done; restart it first"; exit 1; }
  sleep 30
done
commit "Final fits finished (weights fixed before the test)"
say "final fits done and committed; starting the one-time test of every model (no scores are printed)"
python3 src/final_test.py --resume --workers 4 >> "$LOGF" 2>&1 &
pid=$!
while kill -0 "$pid" 2>/dev/null; do
  for _ in $(seq 90); do kill -0 "$pid" 2>/dev/null || break; sleep 20; done
  commit "Final test: progress (saved chunks)"
done
wait "$pid" || { say "final_test failed"; exit 1; }
commit "Final test: all five models scored"
python3 src/final_report.py > results/phase7/final_test/report_stdout.txt 2>&1 || { say "final_report failed"; exit 1; }
commit "Final test: report"
say "final test and report done"
