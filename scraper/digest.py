"""
Daily & weekly opportunity summary generator and optional free-tier email notifier.

Supports:
- Resend API (free tier: 100 emails/day) when RESEND_API_KEY + ALERT_FROM_EMAIL are set
- Standard SMTP when SMTP_HOST, SMTP_USER, SMTP_PASS are set
Saves summary JSON to frontend/public/data/digest.json so the portal always shows
live daily and weekly summaries even without email credentials.
"""

import json
import logging
import os
import smtplib
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from pathlib import Path
from typing import Any, Dict, List, Optional
import requests

from scraper.db import get_connection, row_to_job_dict, PUBLIC_DATA_DIR

logger = logging.getLogger(__name__)


def build_digest(days: int = 1, db_path: Optional[Path] = None) -> Dict[str, Any]:
    cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            """
            SELECT * FROM jobs
            WHERE status != 'expired' AND discovered_at >= ?
            ORDER BY
                CASE eligibility_status WHEN 'Eligible' THEN 1 WHEN 'Potentially eligible' THEN 2 ELSE 3 END,
                relevance_score DESC
            LIMIT 25
            """,
            (cutoff,),
        ).fetchall()
        jobs = [row_to_job_dict(r) for r in rows]
        total = conn.execute(
            "SELECT COUNT(*) FROM jobs WHERE status != 'expired' AND discovered_at >= ?",
            (cutoff,),
        ).fetchone()[0]
        internships = conn.execute(
            "SELECT COUNT(*) FROM jobs WHERE status != 'expired' AND discovered_at >= ? AND job_type IN ('Internship', 'Co-op')",
            (cutoff,),
        ).fetchone()[0]
        gets = conn.execute(
            "SELECT COUNT(*) FROM jobs WHERE status != 'expired' AND discovered_at >= ? AND job_type IN ('Graduate Engineer Trainee', 'Graduate Apprentice')",
            (cutoff,),
        ).fetchone()[0]
        eligible = conn.execute(
            "SELECT COUNT(*) FROM jobs WHERE status != 'expired' AND discovered_at >= ? AND eligibility_status = 'Eligible'",
            (cutoff,),
        ).fetchone()[0]
        india = conn.execute(
            "SELECT COUNT(*) FROM jobs WHERE status != 'expired' AND discovered_at >= ? AND is_india = 1",
            (cutoff,),
        ).fetchone()[0]
        return {
            "period_days": days,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "total_new": int(total),
            "sample_internships": int(internships),
            "sample_get": int(gets),
            "sample_eligible": int(eligible),
            "sample_india": int(india),
            "highlights": [
                {
                    "id": j["id"],
                    "title": j["title"],
                    "company_name": j["company_name"],
                    "location": j["location"],
                    "job_type": j["job_type"],
                    "eligibility_status": j["eligibility_status"],
                    "apply_url": j["apply_url"],
                }
                for j in jobs[:12]
            ],
        }
    finally:
        conn.close()


def export_digests(db_path: Optional[Path] = None, out_dir: Optional[Path] = None) -> Dict[str, Any]:
    target = out_dir or PUBLIC_DATA_DIR
    target.mkdir(parents=True, exist_ok=True)
    payload = {
        "daily": build_digest(1, db_path),
        "weekly": build_digest(7, db_path),
    }
    tmp = target / ".digest.json.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, target / "digest.json")
    return payload


def send_resend_digest(to_emails: List[str], digest: Dict[str, Any]) -> bool:
    api_key = os.getenv("RESEND_API_KEY")
    sender = os.getenv("ALERT_FROM_EMAIL", "MechPath Alerts <onboarding@resend.dev>")
    if not api_key or not to_emails:
        return False
    lines = [
        f"MechPath Opportunity Digest ({digest['period_days']}-day summary)",
        f"New openings discovered: {digest['total_new']}",
        "",
    ]
    for h in digest["highlights"]:
        lines.append(f"- [{h['eligibility_status']}] {h['company_name']}: {h['title']} ({h['location']}) -> {h['apply_url']}")
    text_body = "\n".join(lines)
    resp = requests.post(
        "https://api.resend.com/emails",
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        json={
            "from": sender,
            "to": to_emails[:50],
            "subject": f"MechPath Digest: {digest['total_new']} New Mechanical Engineering Openings",
            "text": text_body,
        },
        timeout=15,
    )
    if resp.status_code < 300:
        logger.info("Sent digest email to %d subscribers via Resend", len(to_emails))
        return True
    logger.warning("Resend returned %d: %s", resp.status_code, resp.text[:200])
    return False
