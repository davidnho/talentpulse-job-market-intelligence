"""Download the NextGig public Parquet snapshot into DuckDB Bronze/Silver/Gold layers."""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import duckdb
import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PARQUET = RAW / "nextgig_jobs_2026-06.parquet"
DB = ROOT / "data" / "talentpulse.duckdb"
URL = "https://huggingface.co/datasets/NextGig-Rocks/global-job-postings-multi-ats/resolve/main/nextgig_jobs_2026-06.parquet"
ROLE_PATTERN = "data engineer|analytics engineer|data analyst|business intelligence|bi developer|data scientist|analytics manager|data architect"


def download():
    RAW.mkdir(parents=True, exist_ok=True)
    if not PARQUET.exists():
        response = requests.get(URL, stream=True, timeout=(30, 180))
        response.raise_for_status()
        with PARQUET.open("wb") as target:
            for chunk in response.iter_content(1024 * 1024):
                if chunk:
                    target.write(chunk)
    digest = hashlib.sha256()
    with PARQUET.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    metadata = {
        "dataset": "NextGig-Rocks/global-job-postings-multi-ats",
        "source_url": URL,
        "source_file": PARQUET.name,
        "license": "CC BY 4.0",
        "attribution": "NextGig (https://www.nextgig.rocks)",
        "snapshot": "June 2026",
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "sha256": digest.hexdigest(),
    }
    (RAW / "source_metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return metadata


def build(metadata):
    DB.parent.mkdir(parents=True, exist_ok=True)
    if DB.exists():
        DB.unlink()
    with duckdb.connect(str(DB)) as con:
        for schema in ("bronze", "silver", "gold"):
            con.execute(f"CREATE SCHEMA {schema}")
        con.execute(
            "CREATE TABLE bronze.job_postings_raw AS SELECT * FROM read_parquet(?)",
            [str(PARQUET)],
        )
        columns = {row[0] for row in con.execute(
            "DESCRIBE SELECT * FROM bronze.job_postings_raw"
        ).fetchall()}
        required = {"title", "company_name", "skills_required", "salary_min",
                    "salary_max", "salary_currency", "work_model", "country",
                    "date_posted", "job_description"}
        missing = sorted(required - columns)
        if missing:
            raise ValueError(f"Unexpected source schema; missing columns: {missing}")
        con.execute("""
            CREATE TABLE silver.job_postings AS
            SELECT
                CAST(title AS VARCHAR) AS job_title,
                CAST(normalized_title AS VARCHAR) AS normalized_job_title,
                CAST(company_name AS VARCHAR) AS company_name,
                CAST(ats_name AS VARCHAR) AS source_ats,
                CAST(industry AS VARCHAR) AS industry,
                CAST(function AS VARCHAR) AS job_function,
                CAST(occupational_category AS VARCHAR) AS occupational_category,
                CAST(employment_type AS VARCHAR) AS employment_type,
                CAST(work_model AS VARCHAR) AS work_model,
                CAST(experience_level AS VARCHAR) AS experience_level,
                TRY_CAST(salary_min AS DOUBLE) AS salary_min,
                TRY_CAST(salary_max AS DOUBLE) AS salary_max,
                UPPER(CAST(salary_currency AS VARCHAR)) AS salary_currency,
                CAST(salary_rate_unit AS VARCHAR) AS salary_rate_unit,
                CAST(pay_frequency AS VARCHAR) AS pay_frequency,
                CAST(city AS VARCHAR) AS city,
                CAST(country AS VARCHAR) AS country,
                TRY_CAST(latitude AS DOUBLE) AS latitude,
                TRY_CAST(longitude AS DOUBLE) AS longitude,
                TRY_CAST(date_posted AS DATE) AS date_posted,
                CAST(skills_required AS VARCHAR) AS skills_required,
                CAST(job_description AS VARCHAR) AS job_description,
                'NextGig-Rocks' AS source_name,
                current_timestamp AS ingested_at
            FROM bronze.job_postings_raw
            WHERE title IS NOT NULL AND trim(CAST(title AS VARCHAR)) <> ''
        """)
        con.execute(f"""
            CREATE TABLE gold.target_job_postings AS
            SELECT * FROM silver.job_postings
            WHERE regexp_matches(
                lower(coalesce(normalized_job_title, job_title)),
                '{ROLE_PATTERN}'
            )
        """)
        con.execute("""
            CREATE TABLE gold.job_market_by_country AS
            SELECT country, count(*) AS posting_count
            FROM gold.target_job_postings
            GROUP BY country ORDER BY posting_count DESC
        """)
        con.execute("""
            CREATE TABLE gold.job_market_by_role AS
            SELECT normalized_job_title, count(*) AS posting_count
            FROM gold.target_job_postings
            GROUP BY normalized_job_title ORDER BY posting_count DESC
        """)
        counts = {
            "bronze_rows": con.execute("SELECT count(*) FROM bronze.job_postings_raw").fetchone()[0],
            "silver_rows": con.execute("SELECT count(*) FROM silver.job_postings").fetchone()[0],
            "gold_target_rows": con.execute("SELECT count(*) FROM gold.target_job_postings").fetchone()[0],
        }
        if not counts["bronze_rows"] or not counts["silver_rows"]:
            raise ValueError(f"Pipeline produced no usable rows: {counts}")
    result = {
        **counts,
        "database_path": str(DB.relative_to(ROOT)),
        "database_size_bytes": DB.stat().st_size,
        "source_sha256": metadata["sha256"],
    }
    print(json.dumps(result, indent=2))
    return result


if __name__ == "__main__":
    build(download())
