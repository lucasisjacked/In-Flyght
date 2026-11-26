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

# --- Benchmark sources (Phase 4) ---
# Franconville et al. 2018 (eLife 7:e37017) released data, from the website repo
# that accompanies the paper (Janelia Research Campus Software License 1.2; we
# read numbers from it, we don't copy it into this repo).
FRANC_REPO="https://github.com/romainfr/CX-Functional-Website.git"
FRANC_COMMIT="8dc9aaa63974db85a740b8bd2b4a50f89a29ab18"
fetch_pinned "$FRANC_REPO" "$FRANC_COMMIT" "$DATA/benchmark_sources/franconville_site"

# Article XML from eLife's public repository, for figure legends and tables.
ELIFE_XML_COMMIT="d5aa5c0beb8996922ac29ceda5c760b433f8e1b5"
fetch_file () {
  local url="$1" dest="$2"
  if [ -s "$dest" ]; then echo "[get_data] $dest exists"; return; fi
  mkdir -p "$(dirname "$dest")"
  echo "[get_data] downloading $url"
  curl -sSfL --retry 3 -o "$dest" "$url"
}
fetch_file "https://raw.githubusercontent.com/elifesciences/elife-article-xml/$ELIFE_XML_COMMIT/articles/elife-37017-v2.xml" \
           "$DATA/benchmark_sources/elife-37017-v2.xml"   # Franconville et al. 2018
fetch_file "https://raw.githubusercontent.com/elifesciences/elife-article-xml/$ELIFE_XML_COMMIT/articles/elife-66039-v4.xml" \
           "$DATA/benchmark_sources/elife-66039-v4.xml"   # Hulse et al. 2021

# FlyBase anatomy ontology (FBbt) release 2026-11-02, used to map old cell-type
# names to FlyWire types through its synonyms.
FBBT_COMMIT="17195f7fa2c884af9e9d19fdc7f6bea125c0fdab"
fetch_file "https://raw.githubusercontent.com/FlyBase/drosophila-anatomy-developmental-ontology/$FBBT_COMMIT/fbbt.obo" \
           "$DATA/benchmark_sources/fbbt.obo"

# Shiu et al. 2024 (Nature 634:210) Supplementary Tables 1-12, from Springer's file
# server (PMC serves the same file behind a captcha). Table 3 = the Fig. 2 screen
# of 106 SEZ cell types; Table 9A = PER counts behind Fig. 3d,e.
fetch_file "https://static-content.springer.com/esm/art%3A10.1038%2Fs41586-024-07763-9/MediaObjects/41586_2024_7763_MOESM2_ESM.xlsx" \
           "$DATA/benchmark_sources/shiu2024_supplementary_tables.xlsx"

echo "[get_data] building neuron table"
python3 "$ROOT/src/build_neuron_table.py"
echo "[get_data] done"
