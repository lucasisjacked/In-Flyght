# Literature search for benchmark round 2 (2026-11-26)

These scripts were run from a scratch folder (`/home/user/lit`, with `data/` next to `scripts/`); paths inside them assume that layout. They are kept as a record of how `benchmark/candidates_round2.tsv` was built.

1. `pubmed_search.py`, `epmc_search.py`: PubMed (E-utilities) and Europe PMC full-text searches; query lists in `queries/`.
2. `verify.py`: looks up specific candidate papers in PubMed by author and title words, to confirm DOI, year and PMCID (`queries/verify*.txt`).
3. `openalex.py`: open-access status and free copies for every DOI (OpenAlex API).
4. `classify.py` and `pmc_s3.py`: access tier per paper. `pmc_s3.py` checks NIH's PMC Article Datasets on AWS (`pmc-oa-opendata`) for a main-article PDF (`PMCxxxx.N.pdf`; supplement-only PDFs don't count).

Access tiers in `candidates_round2.tsv`:
- `SELF`: PDF with figures reachable from the cloud machine (eLife CDN, PLOS, Frontiers, EMBO, open-access nature.com).
- `SELF_PMC_PDF`: main-article PDF in the PMC AWS open-data bucket (column `pmc_pdf` has the key).
- `TEXT_ONLY`: PMC text and legends readable (E-utilities), figures not; the PDF has to be downloaded from PMC by hand.
- `NEED_FREE`, `NEED_PREPRINT`: not reachable from the cloud machine (Cell Press, bioRxiv block it), but free to download by hand.
- `NEED_PAYWALL`: no free copy found.

Checks done: every DOI's first author and year matched OpenAlex (348 of 348; 4 flags were only accent or hyphen characters). Four random PMC AWS PDFs were opened and their first pages matched the article titles.

## Text extraction and screen for row extraction (2026-11-30)

`extract_text.py` is copied into the local `FlightCheck_papers` folder and run there (`python3 extract_text.py`; needs only `pdftotext`). For every PDF in `pdfs/` and every PMC `article.html` in `pmc/` it writes `text/<stem>.txt` (full text), `snippets/<stem>.md` (figure legends that mention activation or recording, plus Results sentences that mention both an activation method and a response, with page numbers) and `screen.csv` (keyword counts and an A/B/C category). It uses no model: the categories only set a reading order, and rows are written from the paper's own words, with quotes checked against `text/`. Paper text stays on the local machine; `benchmark/round2_screen.csv` is the committed copy of `screen.csv`.
