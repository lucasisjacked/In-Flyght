#!/usr/bin/env bash
# Phase 7: restarts scripts/phase7_run_chain.sh if it exits before the final fit is
# scored (a crashed fit, an out-of-memory kill). The chain resumes from
# results/phase7/fit_state/, so a restart loses at most one generation. Gives up
# after 5 restarts so a bug that fails every time cannot loop forever. Never
# touches the test set.
#
#   nohup setsid bash scripts/phase7_watchdog.sh > /dev/null 2>&1 < /dev/null & disown
set -uo pipefail
cd "$(dirname "$0")/.."
LOGF=results/phase7/chain.log
restarts=0
while [ ! -s results/phase7/v1_final_train.csv ]; do
  if ! pgrep -f "bash scripts/phase7_run_chain.sh" > /dev/null; then
    if [ "$restarts" -ge 5 ]; then
      echo "[watchdog $(date -u +%H:%M:%S)] chain stopped 5 times; giving up" >> "$LOGF"; exit 1
    fi
    restarts=$((restarts + 1))
    echo "[watchdog $(date -u +%H:%M:%S)] chain not running; restart $restarts" >> "$LOGF"
    nohup setsid bash scripts/phase7_run_chain.sh >> "$LOGF" 2>&1 < /dev/null &
  fi
  sleep 60
done
echo "[watchdog $(date -u +%H:%M:%S)] final fit scored; watchdog done" >> "$LOGF"
