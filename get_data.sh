#!/usr/bin/env bash
# Downloads Shiu et al.'s model files and the FlyWire annotations into data/ and
# builds data/neurons.parquet. Run from the repo root:  bash get_data.sh
# Both repositories are pinned to exact commits.
set -euo pipefail

SHIU_REPO="https://github.com/philshiu/Drosophila_brain_model.git"
SHIU_COMMIT="91bdd1e7dcf193f3e7ca5a8933497fcef63b7960"
ANNOT_REPO="https://github.com/flyconnectome/flywire_annotations.git"
ANNOT_COMMIT="a83b2776d60d5764cef36b927f5f9679c16c47a2"     # release v3.2.0

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DATA="$ROOT/data"
mkdir -p "$DATA"

fetch_pinned () {
  local url="$1" commit="$2" dest="$3"
  if [ -d "$dest/.git" ] && [ "$(git -C "$dest" rev-parse HEAD)" = "$commit" ]; then
    echo "$dest already at $commit"
    return
  fi
  rm -rf "$dest"
  mkdir -p "$dest"
  git -C "$dest" init -q
  git -C "$dest" remote add origin "$url"
  echo "fetching $url @ $commit"
  git -C "$dest" fetch -q --depth 1 origin "$commit"
  git -C "$dest" checkout -q FETCH_HEAD
}

fetch_pinned "$SHIU_REPO"  "$SHIU_COMMIT"  "$DATA/Drosophila_brain_model"
fetch_pinned "$ANNOT_REPO" "$ANNOT_COMMIT" "$DATA/flywire_annotations"

echo "building neuron table"
(cd "$ROOT" && python3 -m in_flyght.neurons)
