# TalentPulse — Job Market Intelligence Platform

An end-to-end data engineering and analytics project for exploring technology hiring trends, skills, salary ranges, and work arrangements.

## Current pipeline

GitHub Actions downloads the public NextGig Multi-ATS Job Postings Snapshot (June 2026), validates its schema, and builds DuckDB Bronze, Silver, and Gold tables.

- Dataset: https://huggingface.co/datasets/NextGig-Rocks/global-job-postings-multi-ats
- Publisher-reported size: 112,816 postings, 47 columns, 23 applicant tracking systems.
- Format: Parquet; license: CC BY 4.0. Attribute NextGig: https://www.nextgig.rocks.
- Limitations: dated snapshot, not a live feed; posting dates are sparse, locations approximate, and job descriptions are generated summaries.

## Workflow

Runs on pushes, pull requests, or manual dispatch from Actions. It installs Python dependencies, runs pytest, downloads the Parquet source, loads Bronze, standardizes Silver, creates Gold target-role and aggregate tables, then uploads the DuckDB database and source metadata as a 7-day artifact. Download the artifact from the successful workflow run. GitHub-hosted runners are temporary.

## Layers

- Bronze: complete source table, source fields preserved.
- Silver: standardized fields and types, with blank-title rows excluded.
- Gold: target job families (data engineering, analytics engineering, data analysis, BI, data science and related roles), plus country and role aggregates.

## Stack

Python, Requests, Pandas, NumPy, DuckDB, dbt Core, Jupyter, Matplotlib, Seaborn, Plotly, SciPy, Tableau, GitHub Actions.

## Data attribution and limitations

Dataset distributed under CC BY 4.0; attribution to NextGig is required. It has no original source identifiers or application URLs and should not be treated as a live vacancy feed. Salary comparisons must respect currency and pay frequency. Do not commit downloaded data, databases, API keys, or credentials.
