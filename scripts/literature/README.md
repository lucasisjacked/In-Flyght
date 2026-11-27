# Literature search for benchmark round 2 (session 3, 2026-11-26)

These scripts were run from a scratch folder (`/home/user/lit`, with `data/` next to `scripts/`); paths inside them assume that layout. They are kept as a record of how `benchmark/candidates_round2.tsv` was built.

1. `pubmed_search.py`, `epmc_search.py`: PubMed (E-utilities) and Europe PMC full-text searches; query lists in `queries/`.
2. `verify.py`: looks up specific candidate papers in PubMed by author and title words, to confirm DOI, year and PMCID (`queries/verify*.txt`).
3. `openalex.py`: open-access status and free copies for every DOI (OpenAlex API).
4. `classify.py` and `pmc_s3.py`: access tier per paper. `pmc_s3.py` checks NIH's PMC Article Datasets on AWS (`pmc-oa-opendata`) for a main-article PDF (`PMCxxxx.N.pdf`; supplement-only PDFs don't count).

Access tiers in `candidates_round2.tsv`:
- `SELF`: PDF with figures reachable from here (eLife CDN, PLOS, Frontiers, EMBO, open-access nature.com).
- `SELF_PMC_PDF`: main-article PDF in the PMC AWS open-data bucket (column `pmc_pdf` has the key).
- `TEXT_ONLY`: PMC text and legends readable (E-utilities), figures not; Lucas downloads the PDF from PMC.
- `NEED_FREE`, `NEED_PREPRINT`: not reachable from here (Cell Press, bioRxiv block it), free for Lucas.
- `NEED_PAYWALL`: no free copy found.

Checks done: every DOI's first author and year matched OpenAlex (348 of 348; 4 flags were only accent or hyphen characters). Four random PMC AWS PDFs were opened and their first pages matched the article titles.
