# TalentPulse Technical Documentation

**Project:** TalentPulse — Job Market Intelligence Platform  
**Repository:** https://github.com/davidnho/talentpulse-job-market-intelligence  
**Documentation version:** 1.0  
**Status:** Phase 1 — Repository initialized

## 1. Purpose and scope

TalentPulse is a portfolio-grade data platform that collects public technology job-posting data, prepares it for analysis, and communicates hiring-market insights.

The project is designed to demonstrate a practical combination of:

- Data engineering: ingestion, ETL/ELT, incremental processing, validation, and storage.
- Analytics engineering: SQL transformations, dimensional modeling, dbt, and data tests.
- Data analysis: exploratory analysis, statistics, and Python visualization.
- Business intelligence: interactive Tableau dashboards and written insights.
- DataOps: version control, automated tests, workflow execution, and documentation.

The initial implementation must run locally on Windows 11 with VS Code and Python, without Docker or paid cloud services.

## 2. Scope and delivery principles

### Core deliverables

1. Ingestion from local CSV and JSON files.
2. At least one public job-data API integration, subject to API terms and availability.
3. Bronze, Silver, and Gold data layers.
4. DuckDB analytical database.
5. dbt Core project using the dbt-duckdb adapter.
6. Star-schema analytical marts and a documented SCD Type 2 implementation.
7. Jupyter notebooks for exploration, analysis, and visualizations.
8. Tableau dashboards.
9. Python and dbt data-quality tests.
10. GitHub Actions workflow for automated checks.

### Optional extensions

- Apache Airflow orchestration.
- Scikit-learn clustering or salary modeling.
- BigQuery deployment.
- Additional data providers.

Optional features must not delay a reliable working core pipeline.

## 3. Technology stack

| Area | Technology | Responsibility |
|---|---|---|
| Language | Python 3 | ETL and analysis |
| Extraction | Requests | REST API calls |
| Data manipulation | Pandas, NumPy | Cleaning and transformation |
| Storage | DuckDB | Local analytical database |
| Transformation | SQL, dbt Core, dbt-duckdb | Reusable models and tests |
| Notebooks | JupyterLab / Jupyter Notebook | Exploratory analysis |
| Visualization | Matplotlib, Seaborn, Plotly | Static, statistical, and interactive charts |
| Statistics | SciPy | Statistical methods |
| Machine learning | Scikit-learn (optional) | Exploratory clustering/modeling |
| BI | Tableau Desktop / Tableau Public | Interactive dashboards |
| CI | GitHub Actions | Automated checks |
| Orchestration | Apache Airflow (later phase) | DAG-based scheduling |
| Version control | Git and GitHub | Source control |

### Environment notes

- OS: Windows 11
- IDE: Visual Studio Code
- Python: 3.11+ recommended
- Virtual environment: `.venv`
- Docker: not used in the initial scope
- Airflow: defer until the core pipeline works. Airflow is not natively supported on Windows; if introduced, use WSL2 or a Linux environment rather than forcing a native Windows installation.

## 4. High-level architecture

```mermaid
flowchart TD
    A[CSV / JSON / Public REST APIs] --> B[Python ingestion]
    B --> C[Bronze: source-preserved records]
    C --> D[Silver: cleaned and standardized data]
    D --> E[Gold: analytics-ready datasets]
    E --> F[DuckDB]
    F --> G[dbt models and tests]
    G --> H[Jupyter: EDA and statistical analysis]
    G --> I[Tableau dashboards]
    J[GitHub Actions] --> K[Automated tests and CI]
    L[Airflow - optional later] --> B
    L --> G
```

The logical layers describe data maturity. Their physical implementation may use folders, DuckDB schemas/tables, or a combination. The implementation decision will be recorded when the pipeline is built.

## 5. Data sources and responsible use

Start with a licensed public CSV dataset to establish a reproducible baseline. Add API ingestion after the CSV pipeline is tested.

Potential sources to evaluate:

- Kaggle job-posting datasets: check the individual dataset license and redistribution terms.
- Jobicy API: review current API documentation, usage limits, and attribution requirements.
- Adzuna API: registration and API credentials may be required; review terms and quotas.

For every source, document:
- Provider and source URL.
- Retrieval date and extraction method.
- License / terms and attribution requirements.
- Available fields and known limitations.
- Whether redistribution is permitted.

Do not assume that public access means unrestricted reuse. Do not commit secrets or private data.

### Canonical job fields

The source-specific schemas will be mapped into a canonical structure where available:

- source_name
- source_job_id
- job_title
- company_name
- description
- city
- region
- country
- employment_type
- work_arrangement
- experience_level
- salary_min
- salary_max
- salary_currency
- salary_period
- posted_at
- source_url
- extracted_at

Keep the original source payload in Bronze. Preserve unknown or unavailable values as null rather than inventing data.

## 6. Data processing design

### Bronze

- Preserve original source payloads.
- Add ingestion metadata such as source, extraction timestamp, and batch identifier.
- Avoid destructive cleaning in this layer.

### Silver

- Standardize field names and data types.
- Normalize country, location, employment type, and work arrangement.
- Parse salary minimum/maximum, currency, and salary period separately.
- Handle nulls explicitly.
- Deduplicate using source identity where possible.
- Retain traceability to the original source record.

### Gold

- Publish analytics-ready fact and dimension tables.
- Define consistent business rules for job counts and salary metrics.
- Keep skill extraction traceable and document the extraction approach.
- Avoid comparing salaries across currencies or pay periods without normalization.

## 7. Proposed dimensional model

### Fact: `fact_job_postings`

Candidate grain: one row per distinct source job posting per observed snapshot. Confirm the final grain before implementing historical snapshots.

Potential measures and keys:
- job_posting_key
- company_key
- location_key
- job_title_key
- posted_date_key
- salary_min
- salary_max
- posting_count
- source_key

### Dimensions

- `dim_company`: company attributes.
- `dim_location`: city, region, country.
- `dim_job_title`: standardized title and role category.
- `dim_date`: calendar attributes.
- `dim_skill`: canonical skill name and skill category.
- `bridge_job_skill`: many-to-many relationship between postings and skills.
- `dim_source`: source/provider metadata, if useful.

### Historical tracking

Implement SCD Type 2 only where repeated observations allow actual attribute changes to be detected. Candidate fields include company or job-posting attributes that change over time.

Typical metadata:
- effective_start_at
- effective_end_at
- is_current
- version_number
- record_hash

A source that supplies only a one-time static snapshot cannot, by itself, prove historical changes. The pipeline must not manufacture history.

## 8. Python analysis plan

Create the following notebooks:

1. `01_data_exploration.ipynb`: schema, profiling, missing values, duplicates, distributions.
2. `02_job_market_eda.ipynb`: job volume over time, roles, countries, work arrangements.
3. `03_skills_salary_analysis.ipynb`: skill demand, skill combinations, salary analysis, statistical comparisons.
4. `04_predictive_analysis.ipynb` (optional): clustering or salary modeling only if data volume and quality support it.

Use Pandas and NumPy for analysis; Matplotlib and Seaborn for static/statistical plots; Plotly for interactive charts; SciPy for justified statistical tests. Use Scikit-learn only for the optional extension.

Every notebook should include its objective, data source, assumptions, analysis, charts, and concise findings. Avoid committing large generated notebook outputs or source datasets unless useful and permitted.

## 9. Tableau dashboard plan

### Dashboard 1 — Job Market Overview
- Total distinct postings.
- Hiring companies.
- Posting trend over time.
- Postings by country and role category.
- Remote, hybrid, and onsite distribution.

### Dashboard 2 — Technical Skills Demand
- Most requested skills.
- Demand by skill category (programming, cloud, database, BI, orchestration).
- Skill demand by job title.
- Common skill combinations.

### Dashboard 3 — Salary and Career Insights
- Salary ranges by role and location.
- Salary distribution.
- Salary by experience level, where available.
- Salary by work arrangement, where sample sizes permit.

Dashboard requirements:
- Interactive filters and tooltips.
- Clear metric definitions.
- Visible treatment of missing salary data.
- Currency and pay-period-aware comparisons.
- No misleading salary comparisons across incomparable currencies or periods.

## 10. Orchestration, CI, and quality

### GitHub Actions — core automation

Start with pull-request and push checks:
- Install supported Python dependencies.
- Run Python unit tests.
- Run formatting/lint checks if configured.
- Validate dbt project and run dbt tests against a small reproducible fixture.

Scheduled ingestion should be added only after source terms, API limits, and idempotency are understood.

### Airflow — optional later phase

A future DAG may coordinate:
1. Extract source data.
2. Validate the incoming batch.
3. Load Bronze.
4. Build Silver.
5. Run dbt models and tests.
6. Publish Gold outputs and execution metadata.

Do not use Airflow and GitHub Actions to duplicate the same scheduling responsibility.

### Data quality checks

- Required identifiers are present.
- Duplicate source records are detected.
- Salary minimum does not exceed salary maximum.
- Dates parse correctly.
- Controlled values are standardized.
- Foreign keys resolve.
- Row counts and freshness are monitored.
- Skill relationships are valid.
- dbt source, uniqueness, not-null, and relationship tests are added where appropriate.

## 11. Repository layout

```text
talentpulse-job-market-intelligence/
├── data/                  # Local data; ignored by Git by default
│   ├── raw/
│   ├── bronze/
│   ├── silver/
│   └── gold/
├── ingestion/
├── transformation/
├── dbt/
│   └── models/
│       ├── staging/
│       ├── intermediate/
│       └── marts/
├── notebooks/
├── airflow/
│   └── dags/
├── tableau/
│   ├── workbooks/
│   └── screenshots/
├── sql/
├── tests/
├── docs/
├── .github/
│   └── workflows/
├── requirements.txt
├── .gitignore
└── README.md
```

## 12. Development phases

### Phase 1 — Repository and environment
- [x] Create GitHub repository.
- [x] Initialize README.
- [x] Add technical documentation.
- [ ] Clone repository on Windows.
- [ ] Create and activate Python virtual environment.
- [ ] Install dependencies.
- [ ] Verify Jupyter and DuckDB locally.

### Phase 2 — Data acquisition
- [ ] Select and document a licensed baseline dataset.
- [ ] Inspect source schema and data quality.
- [ ] Implement CSV extraction.
- [ ] Implement JSON ingestion.
- [ ] Add one API connector after verifying terms and credentials handling.

### Phase 3 — Python ETL and Medallion layers
- [ ] Implement ingestion metadata and batch IDs.
- [ ] Build Bronze loading.
- [ ] Clean and standardize Silver data.
- [ ] Add idempotent loading and deduplication.
- [ ] Add unit tests and validation.

### Phase 4 — DuckDB and dbt
- [ ] Configure dbt Core with dbt-duckdb.
- [ ] Create staging and intermediate models.
- [ ] Build dimensions, fact, and bridge tables.
- [ ] Implement justified SCD Type 2 logic.
- [ ] Add dbt tests and documentation.

### Phase 5 — Jupyter analysis
- [ ] Complete data exploration notebook.
- [ ] Complete job-market EDA notebook.
- [ ] Complete skills and salary analysis notebook.
- [ ] Add optional predictive analysis only if justified.

### Phase 6 — Tableau
- [ ] Connect Tableau to Gold outputs.
- [ ] Build overview dashboard.
- [ ] Build skills-demand dashboard.
- [ ] Build salary and career insights dashboard.
- [ ] Publish or capture portfolio-ready screenshots.

### Phase 7 — Automation
- [ ] Add GitHub Actions CI.
- [ ] Automate tests and dbt validation.
- [ ] Add Airflow only after the local pipeline is stable.
- [ ] Document operational behavior and failure handling.

### Phase 8 — Portfolio release
- [ ] Finalize architecture diagram.
- [ ] Complete data dictionary and metric definitions.
- [ ] Document reproducible setup and execution.
- [ ] Add screenshots and example insights.
- [ ] Update README with results and limitations.

## 13. Definition of done

TalentPulse is portfolio-ready when a reviewer can:
- Understand the business problem and architecture.
- Reproduce the core pipeline from documented instructions.
- Trace source data through Bronze, Silver, and Gold.
- Inspect tested dbt models and dimensional design.
- Review meaningful Jupyter analysis.
- Interact with or inspect Tableau dashboards.
- See automated checks and clear project limitations.
- Understand data provenance, licensing, and salary-comparison caveats.

## 14. Change log

| Version | Date | Changes |
|---|---|---|
| 1.0 | 2026-12-09 | Initial project specification and delivery roadmap. |
| 1.0.1 | 2026-12-09 | Repository initialized; README and documentation committed. |

## 15. Documentation maintenance

This file is the source of truth for the project's technical plan. Update it whenever architecture, dependencies, data sources, model grain, pipeline behavior, or deliverables change. Mark checklist items complete only after implementation has been verified in the repository.


## 16. GitHub Actions-first execution update

As of 2026-12-15, GitHub Actions is the primary environment for installing project dependencies and running automated checks. Local Python execution is optional. The initial workflow is `.github/workflows/ci.yml`; it installs `requirements.txt`, verifies DuckDB/Pandas/NumPy imports, and runs pytest on pushes, pull requests, and manual dispatches. The hosted runner is temporary, so generated databases and data files do not persist unless explicitly uploaded as workflow artifacts or stored externally.
