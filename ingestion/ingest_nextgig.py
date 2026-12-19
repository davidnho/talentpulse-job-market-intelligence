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
            SELECT
                row_number() OVER () AS job_posting_key,
                *
            FROM silver.job_postings
            WHERE regexp_matches(
                lower(coalesce(normalized_job_title, job_title)),
                '{ROLE_PATTERN}'
            )
        """)

        # Skills are stored in the source as JSON arrays. Keep one row per
        # distinct normalized skill and one row per posting-skill association.
        con.execute("""
            CREATE TABLE gold.bridge_job_skill AS
            SELECT DISTINCT
                p.job_posting_key,
                lower(trim(json_extract_string(skill.value, '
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

        # Profile coverage and data quality before designing downstream models.
        profile = {
            "salary_non_null_rows": con.execute(
                "SELECT count(*) FROM silver.job_postings WHERE salary_min IS NOT NULL OR salary_max IS NOT NULL"
            ).fetchone()[0],
            "salary_complete_pairs": con.execute(
                "SELECT count(*) FROM silver.job_postings WHERE salary_min IS NOT NULL AND salary_max IS NOT NULL"
            ).fetchone()[0],
            "invalid_salary_ranges": con.execute(
                "SELECT count(*) FROM silver.job_postings WHERE salary_min IS NOT NULL AND salary_max IS NOT NULL AND salary_min > salary_max"
            ).fetchone()[0],
            "date_posted_non_null_rows": con.execute(
                "SELECT count(*) FROM silver.job_postings WHERE date_posted IS NOT NULL"
            ).fetchone()[0],
            "skills_non_null_rows": con.execute(
                "SELECT count(*) FROM silver.job_postings WHERE skills_required IS NOT NULL AND trim(skills_required) <> ''"
            ).fetchone()[0],
            "distinct_companies": con.execute(
                "SELECT count(DISTINCT company_name) FROM silver.job_postings WHERE company_name IS NOT NULL"
            ).fetchone()[0],
            "distinct_countries": con.execute(
                "SELECT count(DISTINCT country) FROM silver.job_postings WHERE country IS NOT NULL"
            ).fetchone()[0],
            "distinct_normalized_titles": con.execute(
                "SELECT count(DISTINCT normalized_job_title) FROM silver.job_postings WHERE normalized_job_title IS NOT NULL"
            ).fetchone()[0],
        }
        profile["target_role_share_pct"] = round(
            counts["gold_target_rows"] / counts["silver_rows"] * 100, 2
        )
        profile["skill_rows_in_target_roles"] = con.execute(
            "SELECT count(*) FROM gold.bridge_job_skill"
        ).fetchone()[0]
        profile["distinct_target_skills"] = con.execute(
            "SELECT count(*) FROM gold.dim_skill"
        ).fetchone()[0]
        profile["top_skills"] = [
            {"skill": row[0], "postings": row[1]}
            for row in con.execute(
                "SELECT skill_name, posting_count FROM gold.job_market_by_skill LIMIT 25"
            ).fetchall()
        ]
        profile["top_target_titles"] = [
            {"title": row[0], "postings": row[1]}
            for row in con.execute(
                "SELECT coalesce(normalized_job_title, job_title), count(*) AS n "
                "FROM gold.target_job_postings GROUP BY 1 ORDER BY n DESC LIMIT 15"
            ).fetchall()
        ]
        profile["sample_skills_values"] = [
            row[0] for row in con.execute(
                "SELECT skills_required FROM silver.job_postings "
                "WHERE skills_required IS NOT NULL AND trim(skills_required) <> '' LIMIT 5"
            ).fetchall()
        ]
        profile["sample_non_target_titles"] = [
            row[0] for row in con.execute(
                "SELECT coalesce(normalized_job_title, job_title) "
                "FROM silver.job_postings WHERE NOT regexp_matches("
                "lower(coalesce(normalized_job_title, job_title)), "
                f"'{ROLE_PATTERN}') LIMIT 10"
            ).fetchall()
        ]
    result = {
        **counts,
        "profile": profile,
        "database_path": str(DB.relative_to(ROOT)),
        "database_size_bytes": DB.stat().st_size,
        "source_sha256": metadata["sha256"],
    }
    report_path = ROOT / "data" / "profile_report.json"
    report_path.write_text(json.dumps(result, indent=2, default=str), encoding="utf-8")
    print(json.dumps(result, indent=2, default=str))
    return result


if __name__ == "__main__":
    build(download())
))) AS skill_name
            FROM gold.target_job_postings AS p,
                 json_each(TRY_CAST(p.skills_required AS JSON)) AS skill
            WHERE skill.value IS NOT NULL
              AND trim(json_extract_string(skill.value, '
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

        # Profile coverage and data quality before designing downstream models.
        profile = {
            "salary_non_null_rows": con.execute(
                "SELECT count(*) FROM silver.job_postings WHERE salary_min IS NOT NULL OR salary_max IS NOT NULL"
            ).fetchone()[0],
            "salary_complete_pairs": con.execute(
                "SELECT count(*) FROM silver.job_postings WHERE salary_min IS NOT NULL AND salary_max IS NOT NULL"
            ).fetchone()[0],
            "invalid_salary_ranges": con.execute(
                "SELECT count(*) FROM silver.job_postings WHERE salary_min IS NOT NULL AND salary_max IS NOT NULL AND salary_min > salary_max"
            ).fetchone()[0],
            "date_posted_non_null_rows": con.execute(
                "SELECT count(*) FROM silver.job_postings WHERE date_posted IS NOT NULL"
            ).fetchone()[0],
            "skills_non_null_rows": con.execute(
                "SELECT count(*) FROM silver.job_postings WHERE skills_required IS NOT NULL AND trim(skills_required) <> ''"
            ).fetchone()[0],
            "distinct_companies": con.execute(
                "SELECT count(DISTINCT company_name) FROM silver.job_postings WHERE company_name IS NOT NULL"
            ).fetchone()[0],
            "distinct_countries": con.execute(
                "SELECT count(DISTINCT country) FROM silver.job_postings WHERE country IS NOT NULL"
            ).fetchone()[0],
            "distinct_normalized_titles": con.execute(
                "SELECT count(DISTINCT normalized_job_title) FROM silver.job_postings WHERE normalized_job_title IS NOT NULL"
            ).fetchone()[0],
        }
        profile["top_target_titles"] = [
            {"title": row[0], "postings": row[1]}
            for row in con.execute(
                "SELECT coalesce(normalized_job_title, job_title), count(*) AS n "
                "FROM gold.target_job_postings GROUP BY 1 ORDER BY n DESC LIMIT 15"
            ).fetchall()
        ]
        profile["sample_skills_values"] = [
            row[0] for row in con.execute(
                "SELECT skills_required FROM silver.job_postings "
                "WHERE skills_required IS NOT NULL AND trim(skills_required) <> '' LIMIT 5"
            ).fetchall()
        ]
        profile["sample_non_target_titles"] = [
            row[0] for row in con.execute(
                "SELECT coalesce(normalized_job_title, job_title) "
                "FROM silver.job_postings WHERE NOT regexp_matches("
                "lower(coalesce(normalized_job_title, job_title)), "
                f"'{ROLE_PATTERN}') LIMIT 10"
            ).fetchall()
        ]
    result = {
        **counts,
        "profile": profile,
        "database_path": str(DB.relative_to(ROOT)),
        "database_size_bytes": DB.stat().st_size,
        "source_sha256": metadata["sha256"],
    }
    report_path = ROOT / "data" / "profile_report.json"
    report_path.write_text(json.dumps(result, indent=2, default=str), encoding="utf-8")
    print(json.dumps(result, indent=2, default=str))
    return result


if __name__ == "__main__":
    build(download())
)) <> ''
        """)
        con.execute("""
            CREATE TABLE gold.dim_skill AS
            SELECT
                row_number() OVER (ORDER BY skill_name) AS skill_key,
                skill_name,
                count(*) AS posting_count
            FROM gold.bridge_job_skill
            GROUP BY skill_name
        """)
        con.execute("""
            CREATE TABLE gold.job_market_by_skill AS
            SELECT skill_name, posting_count
            FROM gold.dim_skill
            ORDER BY posting_count DESC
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

        # Profile coverage and data quality before designing downstream models.
        profile = {
            "salary_non_null_rows": con.execute(
                "SELECT count(*) FROM silver.job_postings WHERE salary_min IS NOT NULL OR salary_max IS NOT NULL"
            ).fetchone()[0],
            "salary_complete_pairs": con.execute(
                "SELECT count(*) FROM silver.job_postings WHERE salary_min IS NOT NULL AND salary_max IS NOT NULL"
            ).fetchone()[0],
            "invalid_salary_ranges": con.execute(
                "SELECT count(*) FROM silver.job_postings WHERE salary_min IS NOT NULL AND salary_max IS NOT NULL AND salary_min > salary_max"
            ).fetchone()[0],
            "date_posted_non_null_rows": con.execute(
                "SELECT count(*) FROM silver.job_postings WHERE date_posted IS NOT NULL"
            ).fetchone()[0],
            "skills_non_null_rows": con.execute(
                "SELECT count(*) FROM silver.job_postings WHERE skills_required IS NOT NULL AND trim(skills_required) <> ''"
            ).fetchone()[0],
            "distinct_companies": con.execute(
                "SELECT count(DISTINCT company_name) FROM silver.job_postings WHERE company_name IS NOT NULL"
            ).fetchone()[0],
            "distinct_countries": con.execute(
                "SELECT count(DISTINCT country) FROM silver.job_postings WHERE country IS NOT NULL"
            ).fetchone()[0],
            "distinct_normalized_titles": con.execute(
                "SELECT count(DISTINCT normalized_job_title) FROM silver.job_postings WHERE normalized_job_title IS NOT NULL"
            ).fetchone()[0],
        }
        profile["top_target_titles"] = [
            {"title": row[0], "postings": row[1]}
            for row in con.execute(
                "SELECT coalesce(normalized_job_title, job_title), count(*) AS n "
                "FROM gold.target_job_postings GROUP BY 1 ORDER BY n DESC LIMIT 15"
            ).fetchall()
        ]
        profile["sample_skills_values"] = [
            row[0] for row in con.execute(
                "SELECT skills_required FROM silver.job_postings "
                "WHERE skills_required IS NOT NULL AND trim(skills_required) <> '' LIMIT 5"
            ).fetchall()
        ]
        profile["sample_non_target_titles"] = [
            row[0] for row in con.execute(
                "SELECT coalesce(normalized_job_title, job_title) "
                "FROM silver.job_postings WHERE NOT regexp_matches("
                "lower(coalesce(normalized_job_title, job_title)), "
                f"'{ROLE_PATTERN}') LIMIT 10"
            ).fetchall()
        ]
    result = {
        **counts,
        "profile": profile,
        "database_path": str(DB.relative_to(ROOT)),
        "database_size_bytes": DB.stat().st_size,
        "source_sha256": metadata["sha256"],
    }
    report_path = ROOT / "data" / "profile_report.json"
    report_path.write_text(json.dumps(result, indent=2, default=str), encoding="utf-8")
    print(json.dumps(result, indent=2, default=str))
    return result


if __name__ == "__main__":
    build(download())
