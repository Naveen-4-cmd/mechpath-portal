"""Automated unit & integration tests for MechPath pipeline and backend API."""

from pathlib import Path
import tempfile
import pytest

from scraper.classifier import (
    classify_role_and_tags,
    compute_dedup_hash,
    detect_job_type,
    extract_eligibility,
    is_relevant_mechanical_job,
    normalize_location,
)
from scraper.companies import COMPANIES
from scraper.db import init_db, get_connection, seed_companies, upsert_job, export_static_json


def test_relevance_accepts_mechanical_and_rejects_software():
    ok_titles = [
        "Mechanical Engineering Intern - Summer 2027",
        "Graduate Engineer Trainee - Mechanical",
        "Junior CAD Design Engineer (SolidWorks)",
        "Manufacturing Engineer - Assembly Line",
        "Thermal & HVAC Engineer - Fresher",
        "Aerospace Propulsion Engineer I",
        "Quality Engineer - Automotive Powertrain",
        "Graduate Apprentice - Mechanical",
    ]
    for title in ok_titles:
        rel, score = is_relevant_mechanical_job(title, "B.Tech Mechanical Engineering, SolidWorks, CAD")
        assert rel is True and score >= 45, f"Expected relevant: {title} ({score})"

    bad_titles = [
        "Senior Software Engineer - Backend Java",
        "Full Stack Web Developer",
        "Data Scientist - Machine Learning",
        "HR Talent Acquisition Specialist",
        "Digital Marketing Manager",
        "VLSI Design Engineer (ASIC/RTL)",
        "Civil Engineer - Structural Bridges",
        "Corporate Finance Analyst",
    ]
    for title in bad_titles:
        rel, _ = is_relevant_mechanical_job(title, "")
        assert rel is False, f"Expected excluded: {title}"


def test_eligibility_evidence_only_no_hallucination():
    # Case 1: Entry-level 2027 Mechanical Intern with explicit details
    desc1 = (
        "Pursuing B.Tech in Mechanical Engineering, graduating in 2027. "
        "Minimum 7.5 CGPA with no active backlogs. 6 months internship starting May 2027. "
        "Deadline: 2027-02-15."
    )
    e1 = extract_eligibility("Mechanical Engineering Intern 2027", desc1, "Internship", "Internship")
    assert e1["eligibility_status"] == "Eligible"
    assert 2027 in e1["graduation_years"]
    assert e1["degree_requirement"] == "B.Tech / B.E."
    assert e1["min_cgpa_or_pct"] == "7.5 CGPA/GPA"
    assert e1["backlog_restriction"] == "No active backlogs"
    assert e1["internship_duration"] == "6 months"
    assert e1["application_deadline"] == "2027-02-15"

    # Case 2: Senior role -> Not eligible
    e2 = extract_eligibility("Senior Mechanical Design Engineer", "Requires 6+ years of experience in turbine design.", "Mid-Senior", "Full-Time")
    assert e2["eligibility_status"] == "Not eligible"
    assert e2["experience_years_min"] == 6.0

    # Case 3: Missing info -> Never invent CGPA, deadline, backlog, or graduation year
    e3 = extract_eligibility("Mechanical Engineer", "Work on exciting hardware projects.", "", "Full-Time")
    assert e3["min_cgpa_or_pct"] is None
    assert e3["backlog_restriction"] is None
    assert e3["application_deadline"] is None
    assert e3["graduation_years"] == []
    assert e3["eligibility_status"] == "Eligibility not specified"


def test_dedup_hash_catches_duplicates_with_tracking_params():
    h1 = compute_dedup_hash("bosch", "Mechanical Engineering Intern", "Bengaluru, India", "https://jobs.smartrecruiters.com/BoschGroup/123?utm_source=linkedin")
    h2 = compute_dedup_hash("bosch", "Mechanical Engineering Intern!", "Bengaluru, India", "https://jobs.smartrecruiters.com/BoschGroup/123?gh_src=abc")
    h3 = compute_dedup_hash("bosch", "Thermal Design Engineer", "Pune, India", "https://jobs.smartrecruiters.com/BoschGroup/456")
    assert h1 == h2
    assert h1 != h3


def test_location_normalization_and_india_detection():
    assert normalize_location("Bengaluru, Karnataka, India") == ("India", True)
    assert normalize_location("Pune, Maharashtra") == ("India", True)
    assert normalize_location("Stuttgart, Germany") == ("Germany", False)
    assert normalize_location("Derby, United Kingdom") == ("United Kingdom", False)


def test_target_company_database_completeness():
    names = {c["name"] for c in COMPANIES}
    required = [
        "Tata Motors", "Mahindra", "Maruti Suzuki", "Hyundai", "Toyota",
        "Mercedes-Benz", "BMW", "Volkswagen", "Bosch", "Continental",
        "Valeo", "ZF", "Volvo", "Ford", "General Motors",
        "Airbus", "Boeing", "Rolls-Royce", "Safran", "GE Aerospace",
        "Honeywell", "Collins Aerospace", "Thales", "HAL", "BEL", "ISRO",
        "Reliance Industries", "Shell", "ExxonMobil", "Siemens Energy",
        "ABB", "Schneider Electric", "L&T", "BHEL", "ONGC", "BP", "SLB",
        "Siemens", "Caterpillar", "Cummins", "John Deere", "Emerson",
        "Danfoss", "Johnson Controls", "Eaton", "Hitachi",
        "Mitsubishi Heavy Industries", "GE Vernova",
    ]
    missing = [r for r in required if r not in names]
    assert not missing, f"Missing target companies: {missing}"


def test_db_upsert_and_duplicate_skip():
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test.db"
        out_dir = Path(tmpdir) / "out"
        init_db(db_path)
        seed_companies(COMPANIES, db_path)
        conn = get_connection(db_path)
        job = {
            "external_id": "t-1",
            "dedup_hash": compute_dedup_hash("bosch", "GET Mechanical", "Pune, India", "https://example.com/1"),
            "company_slug": "bosch",
            "company_name": "Bosch",
            "industry": "Automotive",
            "title": "GET Mechanical",
            "normalized_role": "GET",
            "category_tags": ["GET"],
            "location": "Pune, India",
            "country": "India",
            "is_india": True,
            "work_mode": "Onsite",
            "job_type": "Graduate Engineer Trainee",
            "experience_level": "0–1 years",
            "experience_years_min": 0.0,
            "experience_years_max": 1.0,
            "graduation_years": [2027],
            "degree_requirement": "B.Tech / B.E.",
            "branch_requirement": "Mechanical",
            "min_cgpa_or_pct": None,
            "backlog_restriction": None,
            "internship_duration": None,
            "expected_joining_date": None,
            "application_deadline": None,
            "posted_at": None,
            "eligibility_status": "Eligible",
            "eligibility_reasons": ["Entry-level GET"],
            "relevance_score": 90,
            "status": "active",
            "apply_url": "https://example.com/1",
            "source_url": "https://example.com",
            "source_type": "smartrecruiters",
            "summary": "Entry level GET role.",
            "raw_description": "",
        }
        assert upsert_job(conn, job) == "inserted"
        assert upsert_job(conn, job) == "updated"
        conn.commit()
        count = conn.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]
        conn.close()
        assert count == 1
        stats = export_static_json(db_path, out_dir)
        assert stats["total_opportunities"] == 1
        assert (out_dir / "jobs.json").exists()
        assert (out_dir / "companies.json").exists()
        assert (out_dir / "meta.json").exists()


def test_audit_regressions():
    rel_scada, _ = is_relevant_mechanical_job("Design Engineer (SCADA)", "SCADA control systems")
    assert rel_scada is False
    e_sr = extract_eligibility("Senior Engineer I Mechanical", "Mechanical design", "", "Full-Time")
    assert e_sr["eligibility_status"] == "Not eligible"

