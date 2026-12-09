# TalentPulse — Job Market Intelligence Platform

An end-to-end data engineering and analytics project for exploring technology hiring trends, in-demand skills, salary ranges, and work arrangements.

## Project goals

- Ingest job-posting data from CSV, JSON, and public REST APIs.
- Build a Bronze / Silver / Gold data pipeline with Python and DuckDB.
- Transform and test analytical models with dbt Core.
- Explore data in Jupyter using Python analysis and visualization libraries.
- Publish interactive business intelligence dashboards in Tableau.
- Automate validation and pipeline execution with GitHub Actions and, later, Apache Airflow.

## Technology stack

| Area | Tools |
|---|---|
| Ingestion and ETL | Python, Requests, Pandas, NumPy |
| Analytical storage | DuckDB |
| Transformation and modeling | SQL, dbt Core, Star Schema, SCD Type 2 |
| Analysis | Jupyter Notebook, Pandas, NumPy, SciPy |
| Visualization | Matplotlib, Seaborn, Plotly |
| Business intelligence | Tableau |
| Orchestration and automation | Apache Airflow, GitHub Actions |
| Version control | Git and GitHub |

Scikit-learn is an optional extension for exploratory clustering or predictive analysis; it is not required for the core project.

## Planned analytical questions

1. Which technical skills appear most frequently in job postings?
2. How does demand differ by job title, country, and work arrangement?
3. Which skills commonly appear together?
4. How do advertised salary ranges vary by role, location, and experience level?
5. How does job-posting activity change over time?

## Repository structure

```text
talentpulse-job-market-intelligence/
├── data/                  # Local data; raw files are not committed by default
├── ingestion/             # CSV, JSON, and API extraction
├── transformation/        # Python transformation utilities
├── dbt/                   # dbt project and analytical models
├── notebooks/             # Exploratory analysis and visualizations
├── airflow/dags/          # Airflow DAGs (later phase)
├── tableau/               # Tableau workbooks and dashboard screenshots
├── sql/                   # Standalone SQL scripts
├── tests/                 # Python tests and data-quality checks
├── docs/                  # Architecture, data dictionary, technical guide
└── .github/workflows/     # CI workflows
```

## Getting started

The project targets Windows 11 and VS Code, without Docker or paid cloud services in the initial implementation.

1. Install Python 3.11 or newer and Git.
2. Clone this repository.
3. Create and activate a virtual environment.
4. Install dependencies from `requirements.txt`.
5. Start with the setup instructions in [Technical Documentation](docs/technical_documentation.md).

## Project status

**Current phase:** Phase 1 — Environment and repository setup.

Implementation status and decisions will be recorded in [the technical documentation](docs/technical_documentation.md).

## Data and licensing

Dataset and API terms must be reviewed before use. Do not commit API keys, credentials, personal data, or large source datasets. Keep local raw data out of Git unless its license and size explicitly permit redistribution.

## License

A license will be selected before public redistribution of project code or data. Dataset licenses remain separate from the repository's code license.
