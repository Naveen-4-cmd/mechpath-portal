"""
Database layer for MechPath:
- Local/CI SQLite database (data/mechjobs.db)
- Optional Supabase PostgreSQL sync via REST API when SUPABASE_URL and
  SUPABASE_SERVICE_ROLE_KEY environment variables are configured
- Atomic static JSON export for zero-cost ultra-fast frontend hosting
  (frontend/public/data/{jobs,companies,meta}.json)
"""

import json
import logging
import os
import sqlite3
from datetime import datetime, timedelta, timezone, date
from pathlib import Path
from typing import Any, Dict, List, Optional
import requests

logger = logging.getLogger(__name__)

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
DB_PATH = DATA_DIR / "mechjobs.db"
PUBLIC_DATA_DIR = ROOT_DIR / "frontend" / "public" / "data"


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def next_hour_utc_iso() -> str:
    now = datetime.now(timezone.utc)
    nxt = (now.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1))
    return nxt.isoformat()


def get_connection(db_path: Optional[Path] = None) -> sqlite3.Connection:
    path = db_path or DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    return conn


def init_db(db_path: Optional[Path] = None) -> None:
    conn = get_connection(db_path)
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS companies (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                slug            TEXT UNIQUE NOT NULL,
                name            TEXT NOT NULL,
                industry        TEXT NOT NULL,
                country_hq      TEXT,
                website_url     TEXT,
                careers_url     TEXT NOT NULL,
                logo_url        TEXT,
                source_type     TEXT NOT NULL,
                source_endpoint TEXT,
                is_target_list  INTEGER DEFAULT 1,
                is_active       INTEGER DEFAULT 1,
                last_checked_at TEXT,
                last_status     TEXT,
                last_job_count  INTEGER DEFAULT 0,
                created_at      TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS jobs (
                id                    INTEGER PRIMARY KEY AUTOINCREMENT,
                external_id           TEXT,
                dedup_hash            TEXT UNIQUE NOT NULL,
                company_slug          TEXT NOT NULL,
                company_name          TEXT NOT NULL,
                company_logo_url      TEXT,
                industry              TEXT NOT NULL,
                title                 TEXT NOT NULL,
                normalized_role       TEXT NOT NULL,
                category_tags         TEXT DEFAULT '[]',
                location              TEXT NOT NULL,
                country               TEXT,
                is_india              INTEGER DEFAULT 0,
                work_mode             TEXT,
                job_type              TEXT NOT NULL,
                experience_level      TEXT,
                experience_years_min  REAL,
                experience_years_max  REAL,
                graduation_years      TEXT DEFAULT '[]',
                degree_requirement    TEXT,
                branch_requirement    TEXT,
                min_cgpa_or_pct       TEXT,
                backlog_restriction   TEXT,
                internship_duration   TEXT,
                expected_joining_date TEXT,
                application_deadline  TEXT,
                posted_at             TEXT,
                discovered_at         TEXT NOT NULL,
                last_verified_at      TEXT,
                eligibility_status    TEXT NOT NULL,
                eligibility_reasons   TEXT DEFAULT '[]',
                relevance_score       INTEGER DEFAULT 0,
                status                TEXT NOT NULL DEFAULT 'active',
                is_verified           INTEGER DEFAULT 0,
                http_status           INTEGER,
                apply_url             TEXT NOT NULL,
                source_url            TEXT NOT NULL,
                source_type           TEXT NOT NULL,
                summary               TEXT,
                raw_description       TEXT,
                is_new                INTEGER DEFAULT 1,
                created_at            TEXT NOT NULL,
                updated_at            TEXT NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_jobs_status ON jobs(status);
            CREATE INDEX IF NOT EXISTS idx_jobs_company ON jobs(company_slug);
            CREATE INDEX IF NOT EXISTS idx_jobs_elig ON jobs(eligibility_status);
            CREATE INDEX IF NOT EXISTS idx_jobs_type ON jobs(job_type);
            CREATE INDEX IF NOT EXISTS idx_jobs_india ON jobs(is_india);
            CREATE INDEX IF NOT EXISTS idx_jobs_discovered ON jobs(discovered_at DESC);

            CREATE TABLE IF NOT EXISTS discovery_runs (
                id                  INTEGER PRIMARY KEY AUTOINCREMENT,
                started_at          TEXT NOT NULL,
                finished_at         TEXT,
                status              TEXT NOT NULL,
                sources_attempted   INTEGER DEFAULT 0,
                sources_succeeded   INTEGER DEFAULT 0,
                sources_failed      INTEGER DEFAULT 0,
                raw_jobs_fetched    INTEGER DEFAULT 0,
                relevant_jobs_found INTEGER DEFAULT 0,
                new_jobs_added      INTEGER DEFAULT 0,
                duplicates_skipped  INTEGER DEFAULT 0,
                expired_marked      INTEGER DEFAULT 0,
                links_verified      INTEGER DEFAULT 0,
                errors_json         TEXT DEFAULT '[]'
            );

            CREATE TABLE IF NOT EXISTS listing_reports (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                job_id      INTEGER NOT NULL,
                reason      TEXT NOT NULL,
                details     TEXT,
                reporter_ip TEXT,
                status      TEXT DEFAULT 'open',
                created_at  TEXT NOT NULL,
                FOREIGN KEY (job_id) REFERENCES jobs(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS email_subscriptions (
                id               INTEGER PRIMARY KEY AUTOINCREMENT,
                email            TEXT UNIQUE NOT NULL,
                frequency        TEXT NOT NULL DEFAULT 'daily',
                india_only       INTEGER DEFAULT 0,
                role_preferences TEXT DEFAULT '[]',
                is_active        INTEGER DEFAULT 1,
                created_at       TEXT NOT NULL
            );
            """
        )
        conn.commit()
    finally:
        conn.close()


def seed_companies(companies: List[Dict[str, Any]], db_path: Optional[Path] = None) -> None:
    conn = get_connection(db_path)
    now = utc_now_iso()
    try:
        for c in companies:
            ep = json.dumps(c["source_endpoint"]) if isinstance(c.get("source_endpoint"), dict) else c.get("source_endpoint")
            conn.execute(
                """
                INSERT INTO companies (
                    slug, name, industry, country_hq, website_url, careers_url,
                    logo_url, source_type, source_endpoint, is_target_list, is_active, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?)
                ON CONFLICT(slug) DO UPDATE SET
                    name=excluded.name,
                    industry=excluded.industry,
                    country_hq=excluded.country_hq,
                    website_url=excluded.website_url,
                    careers_url=excluded.careers_url,
                    logo_url=excluded.logo_url,
                    source_type=excluded.source_type,
                    source_endpoint=excluded.source_endpoint,
                    is_target_list=excluded.is_target_list
                """,
                (
                    c["slug"],
                    c["name"],
                    c["industry"],
                    c.get("country_hq"),
                    c.get("website_url"),
                    c["careers_url"],
                    c.get("logo_url"),
                    c["source_type"],
                    ep,
                    1 if c.get("is_target_list", True) else 0,
                    now,
                ),
            )
        conn.commit()
    finally:
        conn.close()


def row_to_job_dict(row: sqlite3.Row, include_raw: bool = False) -> Dict[str, Any]:
    d = dict(row)
    for json_col in ("category_tags", "graduation_years", "eligibility_reasons"):
        try:
            d[json_col] = json.loads(d.get(json_col) or "[]")
        except Exception:
            d[json_col] = []
    d["is_india"] = bool(d.get("is_india"))
    d["is_verified"] = bool(d.get("is_verified"))
    d["is_new"] = bool(d.get("is_new"))
    if not include_raw:
        d.pop("raw_description", None)
    return d


def upsert_job(conn: sqlite3.Connection, job: Dict[str, Any]) -> str:
    """Returns 'inserted' or 'updated' (duplicate skipped/refreshed)."""
    now = utc_now_iso()
    existing = conn.execute(
        "SELECT id, discovered_at FROM jobs WHERE dedup_hash = ?",
        (job["dedup_hash"],),
    ).fetchone()
    if existing:
        # Refresh last_verified_at if verified, keep original discovered_at
        is_recent = False
        try:
            disc = datetime.fromisoformat(existing["discovered_at"].replace("Z", "+00:00"))
            is_recent = (datetime.now(timezone.utc) - disc) < timedelta(hours=48)
        except Exception:
            pass
        conn.execute(
            """
            UPDATE jobs SET
                title = ?,
                normalized_role = ?,
                category_tags = ?,
                location = ?,
                country = ?,
                is_india = ?,
                work_mode = ?,
                job_type = ?,
                experience_level = ?,
                experience_years_min = ?,
                experience_years_max = ?,
                graduation_years = ?,
                degree_requirement = COALESCE(?, degree_requirement),
                branch_requirement = COALESCE(?, branch_requirement),
                min_cgpa_or_pct = COALESCE(?, min_cgpa_or_pct),
                backlog_restriction = COALESCE(?, backlog_restriction),
                internship_duration = COALESCE(?, internship_duration),
                expected_joining_date = COALESCE(?, expected_joining_date),
                application_deadline = COALESCE(?, application_deadline),
                eligibility_status = ?,
                eligibility_reasons = ?,
                relevance_score = ?,
                apply_url = ?,
                summary = CASE WHEN length(COALESCE(?, '')) > length(COALESCE(summary, '')) THEN ? ELSE summary END,
                raw_description = CASE WHEN length(COALESCE(?, '')) > length(COALESCE(raw_description, '')) THEN ? ELSE raw_description END,
                is_new = ?,
                updated_at = ?
            WHERE id = ?
            """,
            (
                job["title"],
                job["normalized_role"],
                json.dumps(job["category_tags"]),
                job["location"],
                job["country"],
                1 if job["is_india"] else 0,
                job["work_mode"],
                job["job_type"],
                job["experience_level"],
                job["experience_years_min"],
                job["experience_years_max"],
                json.dumps(job["graduation_years"]),
                job["degree_requirement"],
                job["branch_requirement"],
                job["min_cgpa_or_pct"],
                job["backlog_restriction"],
                job["internship_duration"],
                job["expected_joining_date"],
                job["application_deadline"],
                job["eligibility_status"],
                json.dumps(job["eligibility_reasons"]),
                job["relevance_score"],
                job["apply_url"],
                job.get("summary"),
                job.get("summary"),
                job.get("raw_description"),
                job.get("raw_description"),
                1 if is_recent else 0,
                now,
                existing["id"],
            ),
        )
        return "updated"

    conn.execute(
        """
        INSERT INTO jobs (
            external_id, dedup_hash, company_slug, company_name, company_logo_url,
            industry, title, normalized_role, category_tags, location, country,
            is_india, work_mode, job_type, experience_level, experience_years_min,
            experience_years_max, graduation_years, degree_requirement, branch_requirement,
            min_cgpa_or_pct, backlog_restriction, internship_duration, expected_joining_date,
            application_deadline, posted_at, discovered_at, last_verified_at,
            eligibility_status, eligibility_reasons, relevance_score, status,
            is_verified, http_status, apply_url, source_url, source_type,
            summary, raw_description, is_new, created_at, updated_at
        ) VALUES (
            ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
            ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?
        )
        """,
        (
            job.get("external_id"),
            job["dedup_hash"],
            job["company_slug"],
            job["company_name"],
            job.get("company_logo_url"),
            job["industry"],
            job["title"],
            job["normalized_role"],
            json.dumps(job["category_tags"]),
            job["location"],
            job["country"],
            1 if job["is_india"] else 0,
            job["work_mode"],
            job["job_type"],
            job["experience_level"],
            job["experience_years_min"],
            job["experience_years_max"],
            json.dumps(job["graduation_years"]),
            job["degree_requirement"],
            job["branch_requirement"],
            job["min_cgpa_or_pct"],
            job["backlog_restriction"],
            job["internship_duration"],
            job["expected_joining_date"],
            job["application_deadline"],
            job.get("posted_at"),
            now,
            None,
            job["eligibility_status"],
            json.dumps(job["eligibility_reasons"]),
            job["relevance_score"],
            job.get("status", "unverified"),
            0,
            None,
            job["apply_url"],
            job["source_url"],
            job["source_type"],
            job.get("summary"),
            job.get("raw_description"),
            now,
            now,
        ),
    )
    return "inserted"


def compute_stats(conn: sqlite3.Connection) -> Dict[str, Any]:
    now = datetime.now(timezone.utc)
    cutoff_new = (now - timedelta(hours=48)).isoformat()
    today_iso = date.today().isoformat()
    closing_limit = (date.today() + timedelta(days=14)).isoformat()

    def q(sql: str, params: tuple = ()) -> int:
        row = conn.execute(sql, params).fetchone()
        return int(row[0]) if row and row[0] is not None else 0

    total = q("SELECT COUNT(*) FROM jobs WHERE status != 'expired'")
    total_all = q("SELECT COUNT(*) FROM jobs")
    newly_added = q("SELECT COUNT(*) FROM jobs WHERE status != 'expired' AND discovered_at >= ?", (cutoff_new,))
    internships = q("SELECT COUNT(*) FROM jobs WHERE status != 'expired' AND job_type IN ('Internship', 'Co-op')")
    full_time = q("SELECT COUNT(*) FROM jobs WHERE status != 'expired' AND job_type = 'Full-Time'")
    get_openings = q("SELECT COUNT(*) FROM jobs WHERE status != 'expired' AND job_type IN ('Graduate Engineer Trainee', 'Graduate Apprentice')")
    closing_soon = q(
        "SELECT COUNT(*) FROM jobs WHERE status != 'expired' AND application_deadline IS NOT NULL AND application_deadline >= ? AND application_deadline <= ?",
        (today_iso, closing_limit),
    )
    eligible_count = q("SELECT COUNT(*) FROM jobs WHERE status != 'expired' AND eligibility_status = 'Eligible'")
    potentially_eligible = q("SELECT COUNT(*) FROM jobs WHERE status != 'expired' AND eligibility_status = 'Potentially eligible'")
    india_count = q("SELECT COUNT(*) FROM jobs WHERE status != 'expired' AND is_india = 1")
    verified_count = q("SELECT COUNT(*) FROM jobs WHERE status = 'active' AND is_verified = 1")
    expired_count = q("SELECT COUNT(*) FROM jobs WHERE status = 'expired'")
    companies_monitored = q("SELECT COUNT(*) FROM companies")
    companies_automated = q("SELECT COUNT(*) FROM companies WHERE source_type != 'official_portal'")

    last_ok_row = conn.execute(
        "SELECT finished_at, status, sources_attempted, sources_succeeded, sources_failed, new_jobs_added, duplicates_skipped, links_verified, expired_marked FROM discovery_runs WHERE status IN ('success', 'partial_success') ORDER BY id DESC LIMIT 1"
    ).fetchone()
    last_any_row = conn.execute(
        "SELECT started_at, finished_at, status, errors_json FROM discovery_runs ORDER BY id DESC LIMIT 1"
    ).fetchone()

    last_errors = []
    if last_any_row and last_any_row["errors_json"]:
        try:
            last_errors = json.loads(last_any_row["errors_json"])
        except Exception:
            last_errors = []

    return {
        "total_opportunities": total,
        "total_including_expired": total_all,
        "newly_added": newly_added,
        "internships": internships,
        "full_time": full_time,
        "get_openings": get_openings,
        "closing_soon": closing_soon,
        "eligible_count": eligible_count,
        "potentially_eligible": potentially_eligible,
        "india_count": india_count,
        "verified_count": verified_count,
        "expired_count": expired_count,
        "companies_monitored": companies_monitored,
        "companies_automated": companies_automated,
        "last_successful_update": last_ok_row["finished_at"] if last_ok_row else None,
        "last_attempt_at": last_any_row["finished_at"] if last_any_row else None,
        "last_run_status": last_any_row["status"] if last_any_row else "never_run",
        "last_run_details": dict(last_ok_row) if last_ok_row else None,
        "last_run_errors": last_errors[:25],
        "next_scheduled_search": next_hour_utc_iso(),
    }


def export_static_json(db_path: Optional[Path] = None, out_dir: Optional[Path] = None) -> Dict[str, Any]:
    """Atomically write jobs.json, companies.json, and meta.json for static hosting."""
    target = out_dir or PUBLIC_DATA_DIR
    target.mkdir(parents=True, exist_ok=True)
    conn = get_connection(db_path)
    try:
        # Refresh expired flag based on application deadline passing
        today_iso = date.today().isoformat()
        conn.execute(
            "UPDATE jobs SET status = 'expired' WHERE application_deadline IS NOT NULL AND application_deadline < ? AND status != 'expired'",
            (today_iso,),
        )
        # Refresh is_new strictly by 48-hour window
        cutoff_new = (datetime.now(timezone.utc) - timedelta(hours=48)).isoformat()
        conn.execute("UPDATE jobs SET is_new = CASE WHEN discovered_at >= ? THEN 1 ELSE 0 END", (cutoff_new,))
        conn.commit()

        stats = compute_stats(conn)

        job_rows = conn.execute(
            """
            SELECT * FROM jobs
            ORDER BY
                CASE eligibility_status
                    WHEN 'Eligible' THEN 1
                    WHEN 'Potentially eligible' THEN 2
                    WHEN 'Eligibility not specified' THEN 3
                    ELSE 4
                END,
                CASE WHEN status = 'active' THEN 0 WHEN status = 'unverified' THEN 1 ELSE 2 END,
                relevance_score DESC,
                discovered_at DESC
            """
        ).fetchall()
        jobs = [row_to_job_dict(r, include_raw=False) for r in job_rows]

        # Company counts
        counts_map: Dict[str, int] = {}
        active_counts = conn.execute(
            "SELECT company_slug, COUNT(*) AS cnt FROM jobs WHERE status != 'expired' GROUP BY company_slug"
        ).fetchall()
        for r in active_counts:
            counts_map[r["company_slug"]] = int(r["cnt"])

        comp_rows = conn.execute("SELECT * FROM companies ORDER BY is_target_list DESC, industry ASC, name ASC").fetchall()
        companies = []
        for r in comp_rows:
            cd = dict(r)
            cd["is_target_list"] = bool(cd.get("is_target_list"))
            cd["is_active"] = bool(cd.get("is_active"))
            cd["active_job_count"] = counts_map.get(cd["slug"], 0)
            cd.pop("source_endpoint", None)  # keep public JSON clean
            companies.append(cd)

        runs_rows = conn.execute(
            "SELECT id, started_at, finished_at, status, sources_attempted, sources_succeeded, sources_failed, raw_jobs_fetched, relevant_jobs_found, new_jobs_added, duplicates_skipped, expired_marked, links_verified FROM discovery_runs ORDER BY id DESC LIMIT 12"
        ).fetchall()
        recent_runs = [dict(r) for r in runs_rows]

        def write_atomic(filename: str, payload: Any) -> None:
            tmp = target / f".{filename}.tmp"
            final = target / filename
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))
            os.replace(tmp, final)

        write_atomic("jobs.json", jobs)
        write_atomic("companies.json", companies)
        write_atomic("meta.json", {**stats, "recent_runs": recent_runs})
        logger.info("Exported %d jobs and %d companies to %s", len(jobs), len(companies), target)
        return stats
    finally:
        conn.close()


def sync_to_supabase(db_path: Optional[Path] = None) -> bool:
    """Optional cloud DB sync when SUPABASE_URL + SUPABASE_SERVICE_ROLE_KEY are provided."""
    sb_url = (os.getenv("SUPABASE_URL") or "").rstrip("/")
    sb_key = os.getenv("SUPABASE_SERVICE_ROLE_KEY") or ""
    if not sb_url or not sb_key:
        return False

    headers = {
        "apikey": sb_key,
        "Authorization": f"Bearer {sb_key}",
        "Content-Type": "application/json",
        "Prefer": "resolution=merge-duplicates",
    }
    conn = get_connection(db_path)
    try:
        comp_rows = conn.execute("SELECT slug, name, industry, country_hq, website_url, careers_url, logo_url, source_type, is_target_list, is_active, last_checked_at, last_status, last_job_count FROM companies").fetchall()
        comp_payload = [{**dict(r), "is_target_list": bool(r["is_target_list"]), "is_active": bool(r["is_active"])} for r in comp_rows]
        r1 = requests.post(f"{sb_url}/rest/v1/companies?on_conflict=slug", json=comp_payload, headers=headers, timeout=20)
        r1.raise_for_status()

        job_rows = conn.execute("SELECT * FROM jobs").fetchall()
        chunk_size = 100
        for i in range(0, len(job_rows), chunk_size):
            batch = []
            for r in job_rows[i : i + chunk_size]:
                j = row_to_job_dict(r, include_raw=False)
                j.pop("id", None)
                batch.append(j)
            r2 = requests.post(f"{sb_url}/rest/v1/jobs?on_conflict=dedup_hash", json=batch, headers=headers, timeout=30)
            r2.raise_for_status()
        logger.info("Synced %d companies and %d jobs to Supabase", len(comp_payload), len(job_rows))
        return True
    except Exception as exc:
        logger.error("Supabase sync failed: %s", exc)
        return False
    finally:
        conn.close()
