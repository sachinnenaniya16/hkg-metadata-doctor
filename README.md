# hkg-metadata-doctor

A small Python tool that harvests dataset metadata from the Helmholtz Knowledge Graph
(public SPARQL endpoint), checks its quality, and compares what two sources say about
the same dataset.

Slice: Jülich DATA datasets, described in two named graphs (DataCite, JuelichData).
Data queried from the public Virtuoso endpoint on 6 Dec 2026.

These are observations about public data on one day, not accusations. Causes marked
"hypothesis" are guesses I have not verified at the source.

## What it does

1. harvest.py: lists dataset IRIs, then fetches all schema.org triples in batches
   (SPARQL VALUES, retries with backoff). Deep OFFSET paging returned HTTP 500, so
   batching by dataset IRI replaced it.
2. records.py: builds {dataset: {graph: {property: [values]}}}.
3. checks.py: single-record checks (identifier, dates, ORCID checksum, licence,
   empty values, HTML entities).
4. compare.py: cross-source differences for datasets present in both graphs.
5. run.py: writes data/processed/issues.csv and prints a summary.

Usage:

    PYTHONPATH=src python -m hkgdoctor.harvest
    PYTHONPATH=src python -m hkgdoctor.run
    pytest

## Findings (1,405 datasets, 5,586 issues flagged)

| Finding | Count |
|---|---|
| Datasets in the DataCite graph | 1,405 |
| ...also in the JuelichData graph | 633 |
| ...DataCite only | 772 |
| No licence in either graph | 772 |
| Invalid dates | 32 |
| ORCID iD failing the ISO 7064 checksum | 1 |
| Empty keywords value | 1,405 (all) |
| HTML entity (&gt;) in description | 7 |
| Name/description differs between sources | 21 of 633 |
| Year-only date in DataCite, full date in JuelichData | 602 of 633 |
| ORCIDs only in DataCite | 50 datasets (0 conflicts between sources) |

Notes:
- The 32 invalid dates look like the year read as a Unix timestamp (for example 2026
  seconds = 00:33:46Z). Where I checked, the other graph holds the correct date.
  Cause unknown.
- "Licence missing" means missing in the graph. The original record may have one; I
  have not checked the DataCite API.
- HTML entities: hypothesis is escaping or tag stripping during harvest or conversion.
- The one flagged ORCID iD fails the checksum and does not resolve at orcid.org (page not found, checked 6 Dec 2026). Likely a typo in the source metadata; I did not trace where it entered.
- person_without_orcid is informational, not an error.

## Limits

- QLever (UI) and Virtuoso gave different counts (1,428 vs 1,405 datasets). I used
  Virtuoso and did not resolve the difference.
- Single snapshot, one provider, no duplicate detection or entity resolution.
- The checks are rules I wrote; they are not the HKG's own validation.

## Not built

SHACL/DCAT export, Docker, CI, API.

## Layout

    queries/          SPARQL files
    src/hkgdoctor/    harvest, records, checks, compare, run
    tests/            25 pytest tests
    data/processed/   issues.csv (raw data is gitignored)
