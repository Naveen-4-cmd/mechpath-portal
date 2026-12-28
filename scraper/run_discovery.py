"""
Main hourly automated job discovery orchestrator for MechPath.

Pipeline:
1. Initialize DB & sync target company definitions
2. Query every configured automated public ATS source (resilient per source)
3. Filter strictly for Mechanical Engineering roles
4. Extract evidence-based eligibility for final-year B.Tech Mechanical students
5. Deduplicate against existing database entries
6. Verify official application URLs concurrently (detect active vs 404/410 expired)
7. Record full run telemetry & error log (never claims updated if run failed)
8. Export atomic static JSON snapshots + digests for ultra-fast free hosting
9. Optionally sync to Supabase PostgreSQL if configured
"""

import argparse
import json
import logging
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple
import requests

from scraper.classifier import (
    classify_role_and_tags,
    compute_dedup_hash,
    detect_job_type,
    detect_work_mode,
    extract_eligibility,
    is_relevant_mechanical_job,
    make_summary,
    normalize_location,
)
from scraper.companies import COMPANIES
from scraper.db import (
    DATA_DIR,
    export_static_json,
    get_connection,
    init_db,
    seed_companies,
    sync_to_supabase,
    upsert_job,
    utc_now_iso,
)
from scraper.digest import export_digests
from scraper.sources import fetch_company_jobs
from scraper.verifier import verify_job_links

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    stream=sys.stdout,
)
logger = logging.getLogger("mechpath.discovery")


def _slugify(text: str) -> str:
    import re
    s = re.sub(r"[^a-z0-9]+", "-", (text or "employer").lower()).strip("-")
    return s or "employer"


def run_discovery(verify_limit: int = 200, skip_verify: bool = False) -> Dict[str, Any]:
    init_db()
    seed_companies(COMPANIES)

    conn = get_connection()
    started_at = utc_now_iso()
    cur = conn.execute(
        "INSERT INTO discovery_runs (started_at, status) VALUES (?, 'running')",
        (started_at,),
    )
    run_id = cur.lastrowid
    conn.commit()

    session = requests.Session()
    automated_companies = [c for c in COMPANIES if c["source_type"] != "official_portal" and c.get("source_endpoint")]

    sources_attempted = 0
    sources_succeeded = 0
    sources_failed = 0
    raw_jobs_fetched = 0
    relevant_jobs_found = 0
    new_jobs_added = 0
    duplicates_skipped = 0
    expired_marked = 0
    links_verified = 0
    errors: List[Dict[str, str]] = []

    for company in automated_companies:
        sources_attempted += 1
        cname = company["name"]
        cslug = company["slug"]
        checked_at = utc_now_iso()
        try:
            logger.info("Fetching %s (%s)...", cname, company["source_type"])
            raw_items = fetch_company_jobs(company, session)
            raw_jobs_fetched += len(raw_items)
            comp_relevant = 0
            comp_new = 0

            for item in raw_items:
                title = (item.get("title") or "").strip()
                desc = item.get("description") or ""
                is_rel, score = is_relevant_mechanical_job(title, desc)
                if not is_rel:
                    continue

                comp_relevant += 1
                relevant_jobs_found += 1

                # Handle multi-employer public feeds (e.g. Arbeitnow)
                display_company = item.get("company_override") or cname
                job_company_slug = _slugify(display_company) if item.get("company_override") else cslug
                logo_url = None if item.get("company_override") else company.get("logo_url")

                location = (item.get("location") or "Not specified").strip()
                country, is_india = normalize_location(location)
                work_mode = detect_work_mode(title, location, item.get("raw_mode", ""))
                job_type = detect_job_type(title, item.get("raw_type", ""), desc)
                norm_role, tags = classify_role_and_tags(title, desc, company["industry"])
                elig = extract_eligibility(
                    title=title,
                    description=desc,
                    raw_exp_level=item.get("raw_exp_level", ""),
                    job_type=job_type,
                )
                # Prefer explicit API deadline if provided
                api_deadline = item.get("application_deadline")
                if api_deadline and isinstance(api_deadline, str):
                    elig["application_deadline"] = api_deadline[:10]

                apply_url = (item.get("apply_url") or company["careers_url"]).strip()
                dedup_hash = compute_dedup_hash(job_company_slug, title, location, apply_url)

                job_record = {
                    "external_id": item.get("external_id"),
                    "dedup_hash": dedup_hash,
                    "company_slug": job_company_slug,
                    "company_name": display_company,
                    "company_logo_url": logo_url,
                    "industry": company["industry"],
                    "title": title,
                    "normalized_role": norm_role,
                    "category_tags": tags,
                    "location": location,
                    "country": country,
                    "is_india": is_india,
                    "work_mode": work_mode,
                    "job_type": job_type,
                    "experience_level": elig["experience_level"],
                    "experience_years_min": elig["experience_years_min"],
                    "experience_years_max": elig["experience_years_max"],
                    "graduation_years": elig["graduation_years"],
                    "degree_requirement": elig["degree_requirement"],
                    "branch_requirement": elig["branch_requirement"],
                    "min_cgpa_or_pct": elig["min_cgpa_or_pct"],
                    "backlog_restriction": elig["backlog_restriction"],
                    "internship_duration": elig["internship_duration"],
                    "expected_joining_date": elig["expected_joining_date"],
                    "application_deadline": elig["application_deadline"],
                    "posted_at": item.get("posted_at"),
                    "eligibility_status": elig["eligibility_status"],
                    "eligibility_reasons": elig["eligibility_reasons"],
                    "relevance_score": score,
                    "status": "unverified",
                    "apply_url": apply_url,
                    "source_url": item.get("source_url") or company["careers_url"],
                    "source_type": item.get("source_type") or company["source_type"],
                    "summary": make_summary(desc) if desc else f"{display_company} official posting in {location}. Open the application link to view full eligibility criteria.",
                    "raw_description": desc[:15000] if desc else "",
                }

                outcome = upsert_job(conn, job_record)
                if outcome == "inserted":
                    new_jobs_added += 1
                    comp_new += 1
                else:
                    duplicates_skipped += 1

            conn.execute(
                "UPDATE companies SET last_checked_at = ?, last_status = 'ok', last_job_count = ? WHERE slug = ?",
                (checked_at, comp_relevant, cslug),
            )
            conn.commit()
            sources_succeeded += 1
            logger.info("  -> %s: fetched=%d, mechanical=%d, new=%d", cname, len(raw_items), comp_relevant, comp_new)
        except Exception as exc:
            sources_failed += 1
            err_msg = f"{type(exc).__name__}: {str(exc)[:180]}"
            logger.warning("  !! %s failed: %s", cname, err_msg)
            errors.append({"company": cname, "source_type": company["source_type"], "error": err_msg})
            conn.execute(
                "UPDATE companies SET last_checked_at = ?, last_status = ? WHERE slug = ?",
                (checked_at, f"error: {type(exc).__name__}", cslug),
            )
            conn.commit()

    # Concurrent link verification (prioritize unverified + oldest-checked eligible jobs)
    if not skip_verify and verify_limit > 0:
        to_verify_rows = conn.execute(
            """
            SELECT id, apply_url FROM jobs
            WHERE status != 'expired'
            ORDER BY
                CASE WHEN is_verified = 0 THEN 0 ELSE 1 END,
                COALESCE(last_verified_at, '') ASC,
                CASE eligibility_status WHEN 'Eligible' THEN 1 WHEN 'Potentially eligible' THEN 2 ELSE 3 END
            LIMIT ?
            """,
            (verify_limit,),
        ).fetchall()
        pairs: List[Tuple[int, str]] = [(int(r["id"]), r["apply_url"]) for r in to_verify_rows]
        logger.info("Verifying %d official application links concurrently...", len(pairs))
        ver_map = verify_job_links(pairs, max_workers=16)
        vnow = utc_now_iso()
        for jid, info in ver_map.items():
            links_verified += 1
            if info["status"] == "expired":
                expired_marked += 1
            conn.execute(
                "UPDATE jobs SET status = ?, is_verified = ?, http_status = ?, last_verified_at = ? WHERE id = ?",
                (info["status"], 1 if info["is_verified"] else 0, info["http_status"], vnow, jid),
            )
        conn.commit()

    if sources_succeeded == 0:
        run_status = "failed"
    elif sources_failed > 0:
        run_status = "partial_success"
    else:
        run_status = "success"

    finished_at = utc_now_iso()
    conn.execute(
        """
        UPDATE discovery_runs SET
            finished_at = ?, status = ?, sources_attempted = ?, sources_succeeded = ?,
            sources_failed = ?, raw_jobs_fetched = ?, relevant_jobs_found = ?,
            new_jobs_added = ?, duplicates_skipped = ?, expired_marked = ?,
            links_verified = ?, errors_json = ?
        WHERE id = ?
        """,
        (
            finished_at,
            run_status,
            sources_attempted,
            sources_succeeded,
            sources_failed,
            raw_jobs_fetched,
            relevant_jobs_found,
            new_jobs_added,
            duplicates_skipped,
            expired_marked,
            links_verified,
            json.dumps(errors),
            run_id,
        ),
    )
    conn.commit()
    conn.close()

    # Export static JSON & digests even on partial_success so UI reflects real telemetry
    stats = export_static_json()
    export_digests()

    # Optional cloud Supabase sync
    synced = sync_to_supabase()

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    log_payload = {
        "run_id": run_id,
        "started_at": started_at,
        "finished_at": finished_at,
        "status": run_status,
        "sources_attempted": sources_attempted,
        "sources_succeeded": sources_succeeded,
        "sources_failed": sources_failed,
        "raw_jobs_fetched": raw_jobs_fetched,
        "relevant_jobs_found": relevant_jobs_found,
        "new_jobs_added": new_jobs_added,
        "duplicates_skipped": duplicates_skipped,
        "expired_marked": expired_marked,
        "links_verified": links_verified,
        "supabase_synced": synced,
        "total_active_in_db": stats["total_opportunities"],
        "errors": errors,
    }
    with open(DATA_DIR / "discovery_log.json", "w", encoding="utf-8") as f:
        json.dump(log_payload, f, indent=2)

    logger.info("Discovery complete: status=%s active=%d new=%d dup=%d verified=%d expired=%d",
                run_status, stats["total_opportunities"], new_jobs_added, duplicates_skipped, links_verified, expired_marked)
    return log_payload


def main() -> None:
    parser = argparse.ArgumentParser(description="Run MechPath automated job discovery")
    parser.add_argument("--verify-limit", type=int, default=200, help="Max links to HTTP-verify per run")
    parser.add_argument("--skip-verify", action="store_true", help="Skip HTTP link verification")
    args = parser.parse_args()
    result = run_discovery(verify_limit=args.verify_limit, skip_verify=args.skip_verify)
    if result["status"] == "failed":
        sys.exit(1)


if __name__ == "__main__":
    main()
