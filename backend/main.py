"""
FastAPI REST backend for MechPath Mechanical Engineering Jobs & Internship Portal.

Provides:
- GET  /api/health
- GET  /api/stats
- GET  /api/jobs (search, 10 filters, sorting, pagination)
- GET  /api/jobs/{job_id}
- GET  /api/companies
- GET  /api/digest
- GET  /api/export.csv
- POST /api/reports        (report incorrect listing)
- POST /api/subscriptions  (email alerts signup)
"""

import csv
import io
import json
import os
from typing import List, Optional
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from scraper.companies import COMPANIES
from scraper.db import (
    compute_stats,
    get_connection,
    init_db,
    row_to_job_dict,
    seed_companies,
    utc_now_iso,
)
from scraper.digest import build_digest

app = FastAPI(
    title="MechPath API",
    description="Automated Mechanical Engineering Jobs & Internship Portal API",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("ALLOWED_ORIGINS", "*").split(","),
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup() -> None:
    init_db()
    seed_companies(COMPANIES)


class ReportPayload(BaseModel):
    job_id: int
    reason: str = Field(min_length=2, max_length=120)
    details: Optional[str] = Field(default=None, max_length=1000)


class SubscriptionPayload(BaseModel):
    email: str = Field(min_length=5, max_length=254)
    frequency: str = Field(default="daily", pattern="^(daily|weekly)$")
    india_only: bool = False
    role_preferences: List[str] = Field(default_factory=list)


@app.get("/api/health")
def health():
    conn = get_connection()
    try:
        stats = compute_stats(conn)
        return {
            "status": "ok",
            "last_run_status": stats["last_run_status"],
            "last_successful_update": stats["last_successful_update"],
            "total_opportunities": stats["total_opportunities"],
        }
    finally:
        conn.close()


@app.get("/api/stats")
def get_stats():
    conn = get_connection()
    try:
        stats = compute_stats(conn)
        runs = conn.execute(
            "SELECT id, started_at, finished_at, status, sources_attempted, sources_succeeded, sources_failed, raw_jobs_fetched, relevant_jobs_found, new_jobs_added, duplicates_skipped, expired_marked, links_verified FROM discovery_runs ORDER BY id DESC LIMIT 10"
        ).fetchall()
        stats["recent_runs"] = [dict(r) for r in runs]
        return stats
    finally:
        conn.close()


@app.get("/api/jobs")
def list_jobs(
    q: Optional[str] = None,
    company: Optional[str] = None,
    industry: Optional[str] = None,
    role: Optional[str] = None,
    job_type: Optional[str] = None,
    location: Optional[str] = None,
    region: Optional[str] = None,  # india | international | all
    grad_year: Optional[int] = None,
    experience: Optional[str] = None,  # entry | 0-2 | senior | unspecified
    deadline: Optional[str] = None,  # closing_soon | has_deadline
    eligibility: Optional[str] = None,
    include_expired: bool = False,
    sort: str = Query(default="latest", pattern="^(latest|verified|closing_soon|company|relevance)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=24, ge=1, le=100),
):
    where = []
    params: list = []

    if not include_expired:
        where.append("status != 'expired'")
    if q:
        like = f"%{q.strip()}%"
        where.append("(title LIKE ? OR company_name LIKE ? OR location LIKE ? OR summary LIKE ?)")
        params.extend([like, like, like, like])
    if company:
        where.append("company_slug = ?")
        params.append(company)
    if industry:
        where.append("industry = ?")
        params.append(industry)
    if role:
        where.append("(normalized_role = ? OR category_tags LIKE ?)")
        params.extend([role, f'%"{role}"%'])
    if job_type:
        if job_type == "Internship":
            where.append("job_type IN ('Internship', 'Co-op')")
        elif job_type == "GET":
            where.append("job_type IN ('Graduate Engineer Trainee', 'Graduate Apprentice')")
        else:
            where.append("job_type = ?")
            params.append(job_type)
    if location:
        where.append("(location LIKE ? OR country LIKE ?)")
        params.extend([f"%{location.strip()}%", f"%{location.strip()}%"])
    if region == "india":
        where.append("is_india = 1")
    elif region == "international":
        where.append("is_india = 0")
    if grad_year:
        where.append("graduation_years LIKE ?")
        params.append(f"%{grad_year}%")
    if experience == "entry":
        where.append("(experience_years_min IS NOT NULL AND experience_years_min <= 1)")
    elif experience == "0-2":
        where.append("(experience_years_min IS NOT NULL AND experience_years_min <= 2)")
    elif experience == "senior":
        where.append("(experience_years_min IS NOT NULL AND experience_years_min >= 3)")
    elif experience == "unspecified":
        where.append("experience_years_min IS NULL")
    if deadline == "has_deadline":
        where.append("application_deadline IS NOT NULL")
    elif deadline == "closing_soon":
        where.append("application_deadline IS NOT NULL AND date(application_deadline) >= date('now') AND date(application_deadline) <= date('now', '+14 day')")
    if eligibility:
        where.append("eligibility_status = ?")
        params.append(eligibility)

    where_sql = ("WHERE " + " AND ".join(where)) if where else ""
    order_map = {
        "latest": "discovered_at DESC, relevance_score DESC",
        "verified": "COALESCE(last_verified_at, '') DESC, is_verified DESC",
        "closing_soon": "CASE WHEN application_deadline IS NULL THEN 1 ELSE 0 END, application_deadline ASC, discovered_at DESC",
        "company": "company_name ASC, title ASC",
        "relevance": "CASE eligibility_status WHEN 'Eligible' THEN 1 WHEN 'Potentially eligible' THEN 2 WHEN 'Eligibility not specified' THEN 3 ELSE 4 END, relevance_score DESC",
    }
    order_sql = order_map[sort]

    conn = get_connection()
    try:
        total = conn.execute(f"SELECT COUNT(*) FROM jobs {where_sql}", params).fetchone()[0]
        offset = (page - 1) * page_size
        rows = conn.execute(
            f"SELECT * FROM jobs {where_sql} ORDER BY {order_sql} LIMIT ? OFFSET ?",
            [*params, page_size, offset],
        ).fetchall()
        return {
            "total": int(total),
            "page": page,
            "page_size": page_size,
            "items": [row_to_job_dict(r) for r in rows],
        }
    finally:
        conn.close()


@app.get("/api/jobs/{job_id}")
def get_job(job_id: int):
    conn = get_connection()
    try:
        row = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Job listing not found")
        return row_to_job_dict(row, include_raw=True)
    finally:
        conn.close()


@app.get("/api/companies")
def list_companies():
    conn = get_connection()
    try:
        counts = {
            r["company_slug"]: int(r["cnt"])
            for r in conn.execute("SELECT company_slug, COUNT(*) AS cnt FROM jobs WHERE status != 'expired' GROUP BY company_slug").fetchall()
        }
        rows = conn.execute("SELECT * FROM companies ORDER BY is_target_list DESC, industry ASC, name ASC").fetchall()
        items = []
        for r in rows:
            d = dict(r)
            d["is_target_list"] = bool(d["is_target_list"])
            d["is_active"] = bool(d["is_active"])
            d["active_job_count"] = counts.get(d["slug"], 0)
            d.pop("source_endpoint", None)
            items.append(d)
        return {"total": len(items), "items": items}
    finally:
        conn.close()


@app.get("/api/digest")
def get_digest():
    return {"daily": build_digest(1), "weekly": build_digest(7)}


@app.get("/api/export.csv")
def export_csv(eligibility: Optional[str] = None, job_type: Optional[str] = None):
    where = ["status != 'expired'"]
    params: list = []
    if eligibility:
        where.append("eligibility_status = ?")
        params.append(eligibility)
    if job_type:
        where.append("job_type = ?")
        params.append(job_type)
    conn = get_connection()
    try:
        rows = conn.execute(
            f"SELECT company_name, industry, title, job_type, location, country, experience_level, graduation_years, eligibility_status, application_deadline, discovered_at, last_verified_at, status, apply_url, source_url FROM jobs WHERE {' AND '.join(where)} ORDER BY discovered_at DESC",
            params,
        ).fetchall()
    finally:
        conn.close()

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([
        "Company", "Industry", "Job Title", "Job Type", "Location", "Country",
        "Experience Requirement", "Graduation Years", "Eligibility Status",
        "Application Deadline", "Date Discovered", "Last Verified", "Status",
        "Official Apply URL", "Source URL",
    ])
    for r in rows:
        writer.writerow(list(r))
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="mechpath-jobs.csv"'},
    )


@app.post("/api/reports")
def submit_report(payload: ReportPayload, request: Request):
    conn = get_connection()
    try:
        exists = conn.execute("SELECT id FROM jobs WHERE id = ?", (payload.job_id,)).fetchone()
        if not exists:
            raise HTTPException(status_code=404, detail="Job not found")
        ip = request.client.host if request.client else "unknown"
        cur = conn.execute(
            "INSERT INTO listing_reports (job_id, reason, details, reporter_ip, created_at) VALUES (?, ?, ?, ?, ?)",
            (payload.job_id, payload.reason, payload.details, ip, utc_now_iso()),
        )
        conn.commit()
        return {"id": cur.lastrowid, "status": "received"}
    finally:
        conn.close()


@app.post("/api/subscriptions")
def subscribe_email(payload: SubscriptionPayload):
    email = payload.email.strip().lower()
    if "@" not in email or "." not in email.split("@")[-1]:
        raise HTTPException(status_code=400, detail="Please enter a valid email address")
    conn = get_connection()
    try:
        conn.execute(
            """
            INSERT INTO email_subscriptions (email, frequency, india_only, role_preferences, is_active, created_at)
            VALUES (?, ?, ?, ?, 1, ?)
            ON CONFLICT(email) DO UPDATE SET
                frequency=excluded.frequency,
                india_only=excluded.india_only,
                role_preferences=excluded.role_preferences,
                is_active=1
            """,
            (email, payload.frequency, 1 if payload.india_only else 0, json.dumps(payload.role_preferences), utc_now_iso()),
        )
        conn.commit()
        return {"status": "subscribed", "email": email, "frequency": payload.frequency}
    finally:
        conn.close()
