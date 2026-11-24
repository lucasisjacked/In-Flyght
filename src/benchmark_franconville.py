"""Phase 4: extract Franconville et al. 2018 (eLife 7:e37017) results into benchmark rows.

Source data: the authors' released summary data (website repo, pinned in
scripts/get_data.sh), which is what the paper's Figure 4 and Figure 4—figure
supplement 1 display. For each of the 70 tested cell-type pairs:

- significant: the site's `signif1` flag, which is what the site uses to draw
  a connection as significant (mainDiagram.js line 309). The paper's
  definition: Mahalanobis distance from the non-overlapping control pairs,
  significant at a 99% bootstrap confidence level (Methods, "Distance from
  control and significance").
- sign: the sign of the normalized response integral (`integNorm`) at the
  20-pulse protocol, which is what the site uses to color a connection
  excitatory or inhibitory (mainDiagram.js lines 124, 319-324).
- outcome_sign: +1 / -1 if significant, else 0.
- outcome_size: `integNorm` at 20 pulses (ΔF/F0·s divided by baseline).

Cell types are mapped to FlyWire v783 through the FlyBase anatomy ontology
(FBbt): Franconville's names are FBbt synonyms (reference FBrf0240166), and
FlyWire neurons carry FBbt IDs. Types FBbt can't place are mapped through a
hemibrain-name synonym of the same FBbt term, or left unmapped.

Writes
  benchmark/sources/franconville2018_pairs.csv      one row per tested pair
  benchmark/mappings/franconville2018_types.csv     type -> FlyWire mapping
"""
import collections
import json
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "benchmark_sources"
SITE = SRC / "franconville_site"
ANNOT = ROOT / "data" / "flywire_annotations" / "supplemental_files" / "Supplemental_file1_neuron_annotations.tsv"
OUT_PAIRS = ROOT / "benchmark" / "sources" / "franconville2018_pairs.csv"
OUT_MAP = ROOT / "benchmark" / "mappings" / "franconville2018_types.csv"
DOI = "10.7554/eLife.37017"


def load_js(name):
    s = (SITE / name).read_text(encoding="utf-8")
    return json.loads(s[s.index("=") + 1:].strip().rstrip(";"))


def load_fbbt():
    terms, cur = {}, None
    for line in open(SRC / "fbbt.obo", encoding="utf-8"):
        line = line.rstrip("\n")
        if line == "[Term]":
            cur = {"syn": [], "is_a": []}
            continue
        if line.startswith("["):
            cur = None
            continue
        if cur is None:
            continue
        if line.startswith("id: "):
            cur["id"] = line[4:]
            terms[cur["id"]] = cur
        elif line.startswith("name: "):
            cur["name"] = line[6:]
        elif line.startswith("synonym: "):
            m = re.match(r'synonym: "(.*)" (\w+)(?: \w+)? \[(.*)\]', line)
            if m:
                cur["syn"].append((m.group(1), m.group(2), m.group(3)))
        elif line.startswith("is_a: "):
            cur["is_a"].append(line[6:].split(" ")[0])
        elif line.startswith("is_obsolete: true"):
            cur["obsolete"] = True
    children = collections.defaultdict(set)
    for t in terms.values():
        for p in t["is_a"]:
            children[p].add(t["id"])
    return terms, children


def descendants(tid, children):
    out, stack = {tid}, [tid]
    while stack:
        for c in children[stack.pop()]:
            if c not in out:
                out.add(c)
                stack.append(c)
    return out


def map_types(types, terms, children, ann):
    """types: {short_name: long_name}. Returns one mapping row per type."""
    rows = []
    for short, long in types.items():
        keys = {short, long, f"{short} neuron", f"{long} neuron"}
        hits = []
        for t in terms.values():
            if t.get("obsolete"):
                continue
            for s in t["syn"]:
                if s[0] in keys:
                    hits.append((t["id"], s))
        ids = sorted({h[0] for h in hits})
        scope = {h[1][1] for h in hits}  # EXACT / NARROW / ...
        fw, route = ann.iloc[0:0], ""
        if ids:
            fw = ann[ann.fbbt.isin(set().union(*[descendants(i, children) for i in ids]))]
            route = "FBbt ID of FlyWire neurons"
            if fw.empty:
                # fall back to a hemibrain/FlyWire type name listed as an FBbt synonym
                for tid in ids:
                    for s in terms[tid]["syn"]:
                        cand = s[0].removesuffix(" neuron").strip()
                        m = ann[(ann.cell_type == cand) | (ann.hemibrain_type == cand)]
                        if len(m):
                            fw, route = m, f'FBbt synonym "{cand}" = FlyWire cell_type'
                            break
                    if not fw.empty:
                        break
        types_found = fw.cell_type.value_counts()
        if fw.empty:
            conf, route = "unmapped", ""
        elif "EXACT" in scope and len(types_found) == 1:
            conf = "high"
        else:
            conf = "medium"
        rows.append({
            "franconville_type": short, "wolff_name": long,
            "fbbt_ids": ";".join(ids),
            "fbbt_names": ";".join(sorted({terms[i].get("name", "") for i in ids})),
            "synonym_scope": ";".join(sorted(scope)),
            "mapping_route": route,
            "flywire_cell_types": ";".join(f"{k}:{v}" for k, v in types_found.items()),
            "n_flywire_neurons": len(fw),
            "flywire_root_ids": ";".join(str(x) for x in sorted(fw.root_id)),
            "mapping_confidence": conf,
        })
    return pd.DataFrame(rows)


def main():
    S = load_js("superSummary.js")
    D = load_js("summaryData.js")
    NT = load_js("neurontypes.js")
    short = {long: v["short_name"] for long, v in NT.items()}

    terms, children = load_fbbt()
    ann = pd.read_csv(ANNOT, sep="\t", usecols=["root_id", "cell_type", "hemibrain_type", "fbbt_id"],
                      low_memory=False)
    ann["fbbt"] = ann.fbbt_id.str.replace("_", ":", n=1)

    longs = sorted({p for pair in S for p in pair.split("-to-")})
    missing = [l for l in longs if l not in short]
    if missing:
        raise KeyError(f"no short name for {missing}")
    mapping = map_types({short[l]: l for l in longs}, terms, children, ann)
    OUT_MAP.parent.mkdir(parents=True, exist_ok=True)
    mapping.to_csv(OUT_MAP, index=False)

    rows = []
    for pair, summ in S.items():
        pre, post = pair.split("-to-")
        d20 = D[pair]["20"]
        sig = bool(summ["signif1"])
        sign = 1 if d20["integNorm"] > 0 else -1
        rows.append({
            "pair": f"{short[pre]} -> {short[post]}",
            "stim_type": short[pre], "readout_type": short[post],
            "stim_wolff_name": pre, "readout_wolff_name": post,
            "exp_type": summ["expType"],
            "significant_p01": sig,
            "sign_at_20_pulses": sign,
            "outcome_sign": sign if sig else 0,
            "integ_norm_20_pulses": round(d20["integNorm"], 4),
            "peak_dff_20_pulses": round(d20["peakFluo"], 4),
            "distance_norm": round(summ["distanceNorm"], 4),
            "n_flies": summ["n"],
            "source_doi": DOI,
            "figure": "Fig. 4 and Fig. 4—figure supplement 1 (values from the authors' released data)",
        })
    pairs = pd.DataFrame(rows).sort_values(["exp_type", "pair"])
    OUT_PAIRS.parent.mkdir(parents=True, exist_ok=True)
    pairs.to_csv(OUT_PAIRS, index=False)

    print(f"wrote {OUT_PAIRS.relative_to(ROOT)}: {len(pairs)} pairs")
    print(pairs.groupby(["exp_type", "outcome_sign"]).size().to_string())
    print(f"wrote {OUT_MAP.relative_to(ROOT)}")
    print(mapping[["franconville_type", "flywire_cell_types", "mapping_confidence", "mapping_route"]].to_string())
    conf = dict(zip(mapping.franconville_type, mapping.mapping_confidence))
    both = pairs[pairs.stim_type.map(conf).ne("unmapped") & pairs.readout_type.map(conf).ne("unmapped")]
    print(f"pairs with both types mapped: {len(both)} "
          f"({both.exp_type.value_counts().to_dict()})")


if __name__ == "__main__":
    main()
