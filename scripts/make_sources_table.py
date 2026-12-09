"""Builds the benchmark-paper tables in SOURCES.md from the committed benchmark files.

Run from the repo root:  python3 scripts/make_sources_table.py > /tmp/tables.md
Counts are usable rows only (usable = yes), split by the frozen train/test side.
"""
import csv
import sys
from collections import Counter

csv.field_size_limit(sys.maxsize)

PHASE4 = {
    "10.7554/elife.37017": "Franconville, R., Beron, C. & Jayaraman, V. (2018). eLife 7, e37017.",
    "10.7554/elife.79887": "Shiu, P. K., Sterne, G. R., Engert, S., Dickson, B. J. & Scott, K. (2022). eLife 11, e79887.",
    "10.7554/elife.08758": "Hampel, S., Franconville, R., Simpson, J. H. & Seeds, A. M. (2015). eLife 4, e08758.",
    "10.1038/s41586-024-07763-9": "Shiu, P. K. et al. (2024). Nature 634, 210-219.",
}


def usable(path):
    with open(path, newline="") as f:
        return [r for r in csv.DictReader(f) if r["usable"].strip().lower() in ("yes", "true")]


def main():
    side = {}
    for p in ("benchmark/split.csv", "benchmark/split_round2.csv"):
        with open(p, newline="") as f:
            for r in csv.DictReader(f):
                side[r["exp_id"]] = r["side"]

    cites = {}
    with open("benchmark/candidates_round2.tsv", newline="") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            cites[r["doi"].lower()] = r["cite"]

    canon = {}

    def tally(rows):
        c = Counter()
        for r in rows:
            canon.setdefault(r["source_doi"].lower(), r["source_doi"])
            c[(r["source_doi"].lower(), side[r["exp_id"]])] += 1
        dois = sorted({d for d, _ in c})
        return c, dois

    p4 = usable("benchmark/experiments.csv")
    r2 = usable("benchmark/round2/experiments_round2.csv")

    print("### Phase 4 benchmark (%d rows)\n" % len(p4))
    print("| Paper | DOI | Train | Test |")
    print("|---|---|---|---|")
    c, dois = tally(p4)
    for d in dois:
        print("| %s | %s | %d | %d |" % (PHASE4[d], canon[d], c[(d, "train")], c[(d, "test")]))

    print("\n### Round-2 benchmark (%d rows, %d papers)\n" % (len(r2), len({r["source_doi"].lower() for r in r2})))
    print("| Paper | DOI | Train | Test |")
    print("|---|---|---|---|")
    c, dois = tally(r2)
    for d in sorted(dois, key=lambda d: cites.get(d, d).lower()):
        print("| %s | %s | %d | %d |" % (cites.get(d, "?"), canon[d], c[(d, "train")], c[(d, "test")]))


if __name__ == "__main__":
    main()
