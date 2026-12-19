# TalentPulse Technical Documentation

**Project:** TalentPulse — Job Market Intelligence Platform  
**Repository:** https://github.com/davidnho/talentpulse-job-market-intelligence  
**Version:** 1.2  
**Status:** Initial public dataset ingestion implemented

## Dataset

Primary source: [NextGig-Rocks Global Job Postings Multi-ATS](https://huggingface.co/datasets/NextGig-Rocks/global-job-postings-multi-ats). The publisher describes a June 2026 snapshot of 112,816 postings, 47 columns, and 23 applicant tracking systems. Parquet format; CC BY 4.0 with attribution to NextGig (https://www.nextgig.rocks).

Known limitations: this is a point-in-time snapshot, not a live feed; date_posted is sparse (publisher reports about 20% populated); city/country are approximate; job_description is an LLM-generated summary; skills and qualification arrays are JSON-encoded strings; salary is incomplete and must retain currency/pay-period context. The dataset has no application URLs or original source identifiers. Do not claim live vacancies or historical source-level changes.

## Execution environment

GitHub Actions Ubuntu runner with Python 3.11 and DuckDB Python package pinned to 1.5.0. This produces storage format version 68, which is compatible with DBeaver installations that support storage versions 64–68. Avoid allowing CI to silently upgrade DuckDB to 2.x unless the DBeaver driver is also upgraded or a compatibility storage version is explicitly selected. Local Python is optional. The runner is ephemeral; the DuckDB database and source metadata are uploaded as a 7-day workflow artifact. No database persistence beyond that artifact is implied.

## Implemented pipeline

Entry point: `ingestion/ingest_nextgig.py`.

1. Download the Parquet source using Requests.
2. Compute SHA-256 and write source attribution/provenance metadata.
3. Create data/talentpulse.duckdb.
4. Load all source columns into bronze.job_postings_raw.
5. Validate expected source columns.
6. Create silver.job_postings with standardized field names/types and blank-title rows excluded.
7. Create gold.target_job_postings filtered to data engineering, analytics engineering, data analysis, BI, data science and related roles.
8. Create gold.job_market_by_country and gold.job_market_by_role.
9. Print row counts and database metadata; upload the database and metadata artifact.

## Layer definitions

- Bronze preserves the complete source schema.
- Silver standardizes selected analytical fields and keeps null salary values null.
- Gold is a transparent title-based subset and two simple aggregate tables. The role filter must be evaluated against sampled titles before treating it as complete.
- The source does not provide a reliable original posting identifier. A natural key and SCD Type 2 history are not yet implemented.

## Workflow

`.github/workflows/ci.yml` runs on push, pull request, or manual dispatch. It installs dependencies, verifies DuckDB/Pandas/NumPy, runs pytest, executes ingestion, and uploads `data/talentpulse.duckdb` plus `data/raw/source_metadata.json` for seven days. The Parquet source and database are excluded from Git.

## Dataset profiling observations (Run #10)

- Bronze: 112,816 rows; Silver: 112,816 rows; initial Gold target subset: 641 rows (0.57% of Silver).
- Salary present in at least one bound for 52,106 rows; both bounds present for 46,885 rows.
- Three rows have both salary bounds populated with minimum greater than maximum; these are retained for now and flagged for later Silver quality handling.
- Posting date populated for 793 rows only. Do not use this source for a complete time-series trend.
- Skills field populated for 80,412 rows across the full dataset.
- 13,412 distinct company names, 540 distinct country values, and 58,171 distinct normalized titles.
- The top target titles include Data Engineer (55), Data Scientist (47), and Data Analyst (35). The current title regex is a narrow first-pass classifier and must be reviewed for coverage.
- Sample skills values are JSON arrays of strings, so the pipeline can parse them using DuckDB JSON functions.

## Skills model update

The pipeline now creates:

- `gold.bridge_job_skill`: one row per target posting and normalized skill association.
- `gold.dim_skill`: one row per normalized skill, with posting count.
- `gold.job_market_by_skill`: skill demand aggregate ordered by posting count.

`job_posting_key` is a generated surrogate within this one-run snapshot. It is not a persistent source ID and must not be used to claim longitudinal identity or implement SCD Type 2.

## Next steps

- Review top skills and target-role coverage from the next successful workflow artifact.
- Improve target-role classification based on sampled normalized titles.
- Add tests for malformed skill JSON, empty skills, bridge uniqueness, and salary bounds.
- Configure dbt models after the raw and standardized structures are reviewed.
- Build Jupyter analysis and Tableau dashboards from Gold outputs.

## Change log

| Version | Change |
|---|---|
| 1.0 | Initial project specification |
| 1.1 | GitHub Actions-first execution approach |
| 1.2 | NextGig Parquet source and DuckDB Bronze/Silver/Gold ingestion |
| 1.3 | Pin DuckDB 1.5.0 to keep generated database files compatible with DBeaver storage versions 64–68 |
