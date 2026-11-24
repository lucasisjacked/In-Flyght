#!/usr/bin/env bash
# Runs every Phase 1 experiment that still has missing trials (30 per experiment),
# in chunks of 10 trials. Safe to rerun: finished chunks are skipped.
# Run from the repo root:  bash scripts/run_phase1.sh
set -uo pipefail
cd "$(dirname "$0")/.."

EXPS=(
  sugarR_v783 waterR_v783 waterR_v630
  sugarR_bitter_v783 sugarR_bitter_v630
  JON_all_v783 JON_all_v630
  sugarR_ir94e_v783 sugarR_ir94e_v630
  JON_CE_v783 JON_CE_v630 JON_F_v783 JON_F_v630
)
for e in "${EXPS[@]}"; do
  python3 src/sim_brian.py "$e" --chunk 10 2>&1 | grep -v -i "warn" || echo "[run_phase1] $e failed"
done
echo "[run_phase1] all done"
