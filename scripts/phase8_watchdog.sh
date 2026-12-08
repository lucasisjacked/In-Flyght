#!/usr/bin/env bash
# Restarts the version 2 chain if it exits before v2_final is done (max 5 restarts).
cd "$(dirname "$0")/.."
n=0
while [ ! -s results/phase7/v2/fit_result_v2_final.json ] && [ "$n" -lt 5 ]; do
  if ! pgrep -f "[p]hase8_run_chain" >/dev/null; then
    n=$((n+1)); echo "[watchdog8 $(date -u +%H:%M:%S)] chain not running, restart $n" >> results/phase7/v2/chain.log
    nohup setsid bash scripts/phase8_run_chain.sh >> /tmp/chain8_stdout.log 2>&1 < /dev/null &
  fi
  sleep 60
done
