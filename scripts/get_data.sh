#!/usr/bin/env bash
# Downloads the connectome and annotations into data/ (git-ignored) and builds
# data/neurons.parquet. Run from the repo root:  bash scripts/get_data.sh
#
# Both upstream repos are pinned to exact commits so every rebuild uses the
# same data. Change the commits here on purpose, never by accident.
set -euo pipefail

SHIU_REPO="https://github.com/philshiu/Drosophila_brain_model.git"
SHIU_COMMIT="91bdd1e7dcf193f3e7ca5a8933497fcef63b7960"      # main as of 2024-09-14

ANNOT_REPO="https://github.com/flyconnectome/flywire_annotations.git"
ANNOT_COMMIT="a83b2776d60d5764cef36b927f5f9679c16c47a2"     # tag v3.2.0, 2026-09-29

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DATA="$ROOT/data"
mkdir -p "$DATA"

fetch_pinned () {
  local url="$1" commit="$2" dest="$3"
  if [ -d "$dest/.git" ] && [ "$(git -C "$dest" rev-parse HEAD)" = "$commit" ]; then
    echo "[get_data] $dest already at $commit"
    return
  fi
  rm -rf "$dest"
  mkdir -p "$dest"
  git -C "$dest" init -q
  git -C "$dest" remote add origin "$url"
  echo "[get_data] fetching $url @ $commit"
  git -C "$dest" fetch -q --depth 1 origin "$commit"
  git -C "$dest" checkout -q FETCH_HEAD
}

fetch_pinned "$SHIU_REPO"  "$SHIU_COMMIT"  "$DATA/Drosophila_brain_model"
fetch_pinned "$ANNOT_REPO" "$ANNOT_COMMIT" "$DATA/flywire_annotations"

echo "[get_data] building neuron table"
python3 "$ROOT/src/build_neuron_table.py"
echo "[get_data] done"
