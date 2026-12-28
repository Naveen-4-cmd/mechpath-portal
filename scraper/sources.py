"""
Official public ATS API adapters for MechPath.

Supported permitted public sources (zero auth, zero CAPTCHA bypass):
1. SmartRecruiters Postings API (Bosch, Continental, Thales)
2. Workday CXS Public Job Board API (Boeing, Rolls-Royce, GE Aerospace,
   GE Vernova, Collins Aerospace, General Motors, ABB, Hitachi, Shell, BP,
   Northrop Grumman)
3. Oracle Cloud HCM Candidate Experience API (Honeywell, Emerson, Ford)
4. Greenhouse Boards API (SpaceX, Rocket Lab, Relativity Space, Anduril,
   Vast, Astranis, Lucid Motors, Waymo, Nuro, Motional, Figure AI,
   Redwood Materials, Oklo)
5. Lever Postings API (Zoox, Sila)
6. Arbeitnow Public Job Board API (broad multi-company discovery feed)
"""

import logging
import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
import requests

logger = logging.getLogger(__name__)

DEFAULT_HEADERS = {
    "User-Agent": "MechPathBot/1.0 (+https://github.com; Student Mechanical Engineering Job Aggregator)",
    "Accept": "application/json",
}

TIMEOUT = 15

# Targeted search terms for paginated APIs (Workday / Oracle / SmartRecruiters)
SEARCH_QUERIES = [
    "mechanical intern",
    "mechanical graduate",
    "mechanical engineer",
    "design engineer",
    "manufacturing engineer",
]


def _iso_or_now(raw: Any) -> Optional[str]:
    if not raw:
        return None
    if isinstance(raw, (int, float)):
        try:
            # Handle milliseconds timestamps (Lever)
            ts = raw / 1000.0 if raw > 1e11 else raw
            return datetime.fromtimestamp(ts, tz=timezone.utc).isoformat()
        except Exception:
            return None
    if isinstance(raw, str):
        s = raw.strip()
        if not s:
            return None
        try:
            # Python 3.12 handles Z offset natively
            return datetime.fromisoformat(s.replace("Z", "+00:00")).isoformat()
        except Exception:
            return s
    return None


def fetch_smartrecruiters(company: Dict[str, Any], session: requests.Session) -> List[Dict[str, Any]]:
    slug = company["source_endpoint"]
    url = f"https://api.smartrecruiters.com/v1/companies/{slug}/postings"
    seen_ids = set()
    results: List[Dict[str, Any]] = []

    queries = ["mechanical", "intern mechanical", "graduate engineer"] if slug in ("BoschGroup", "Continental") else [""]
    for q in queries:
        params: Dict[str, Any] = {"limit": 100, "offset": 0}
        if q:
            params["q"] = q
        resp = session.get(url, params=params, headers=DEFAULT_HEADERS, timeout=TIMEOUT)
        resp.raise_for_status()
        data = resp.json()
        for item in data.get("content", []):
            jid = str(item.get("id", ""))
            if not jid or jid in seen_ids:
                continue
            seen_ids.add(jid)
            loc_obj = item.get("location") or {}
            raw_loc = loc_obj.get("fullLocation") or ", ".join(
                p for p in [loc_obj.get("city"), loc_obj.get("region"), loc_obj.get("country")] if p
            ) or "Not specified"
            loc_str = ", ".join(part.strip() for part in raw_loc.split(",") if part.strip()) or "Not specified"
            raw_mode = "remote" if loc_obj.get("remote") else ("hybrid" if loc_obj.get("hybrid") else "onsite")
            exp_obj = item.get("experienceLevel") or {}
            emp_obj = item.get("typeOfEmployment") or {}
            # SmartRecruiters official public posting page
            apply_url = f"https://jobs.smartrecruiters.com/{slug}/{jid}"
            results.append({
                "external_id": f"sr-{slug}-{jid}",
                "title": item.get("name", ""),
                "location": loc_str,
                "raw_mode": raw_mode,
                "raw_type": emp_obj.get("label", ""),
                "raw_exp_level": exp_obj.get("label", ""),
                "posted_at": _iso_or_now(item.get("releasedDate")),
                "description": "",
                "apply_url": apply_url,
                "source_url": company["careers_url"],
                "source_type": "smartrecruiters",
            })
        time.sleep(0.2)

    # Optionally fetch full description for top candidate mechanical roles (capped for speed & politeness)
    detail_count = 0
    for r in results:
        if detail_count >= 25:
            break
        tl = r["title"].lower()
        if any(k in tl for k in ("mechanical", "intern", "graduate", "trainee", "cad", "design", "thermal", "manufacturing")):
            try:
                jid = r["external_id"].split("-")[-1]
                det = session.get(f"{url}/{jid}", headers=DEFAULT_HEADERS, timeout=10)
                if det.status_code == 200:
                    dj = det.json()
                    sections = ((dj.get("jobAd") or {}).get("sections") or {})
                    parts = [
                        (sections.get(k) or {}).get("text", "")
                        for k in ("jobDescription", "qualifications", "additionalInformation")
                    ]
                    r["description"] = "\n".join(p for p in parts if p)
                    if dj.get("applyUrl"):
                        r["apply_url"] = dj["applyUrl"]
                detail_count += 1
            except Exception:
                pass
    return results


def fetch_workday(company: Dict[str, Any], session: requests.Session) -> List[Dict[str, Any]]:
    cfg = company["source_endpoint"]
    api_url = cfg["url"]
    base_url = cfg["base_url"].rstrip("/")
    seen_paths = set()
    results: List[Dict[str, Any]] = []

    headers = {
        "User-Agent": "Mozilla/5.0 (compatible; MechPathBot/1.0)",
        "Accept": "application/json",
        "Content-Type": "application/json",
    }
    queries = ["mechanical intern", "mechanical engineer"]
    for q in queries:
        payload = {"appliedFacets": {}, "limit": 20, "offset": 0, "searchText": q}
        data = None
        for attempt in range(2):
            resp = requests.post(api_url, json=payload, headers=headers, timeout=TIMEOUT)
            if resp.status_code == 429:
                time.sleep(2.5 * (attempt + 1))
                continue
            resp.raise_for_status()
            data = resp.json()
            break
        if data is None:
            raise requests.HTTPError(f"429 Too Many Requests for url: {api_url}")
        for item in data.get("jobPostings", []):
            ext_path = item.get("externalPath", "")
            if not ext_path or ext_path in seen_paths:
                continue
            seen_paths.add(ext_path)
            title = item.get("title", "")
            loc = item.get("locationsText") or "Not specified"
            bullets = item.get("bulletFields") or []
            ext_id = bullets[0] if bullets else ext_path.split("/")[-1]
            apply_url = f"{base_url}{ext_path}"
            results.append({
                "external_id": f"wd-{company['slug']}-{ext_id}",
                "title": title,
                "location": loc,
                "raw_mode": item.get("remoteType", ""),
                "raw_type": "",
                "raw_exp_level": "",
                "posted_at": None,
                "posted_label": item.get("postedOn", ""),
                "description": "",
                "apply_url": apply_url,
                "source_url": company["careers_url"],
                "source_type": "workday",
            })
        time.sleep(0.8)
    time.sleep(0.6)
    return results


def fetch_oracle_hcm(company: Dict[str, Any], session: requests.Session) -> List[Dict[str, Any]]:
    cfg = company["source_endpoint"]
    host = cfg["host"]
    site = cfg["site"]
    seen_ids = set()
    results: List[Dict[str, Any]] = []

    for q in ("mechanical", "mechanical intern", "graduate engineer", "india mechanical"):
        finder = f"findReqs;siteNumber={site},keyword={q},limit=25,offset=0"
        url = (
            f"https://{host}/hcmRestApi/resources/latest/recruitingCEJobRequisitions"
            f"?onlyData=true&expand=requisitionList.secondaryLocations&finder={finder}"
        )
        resp = session.get(url, headers=DEFAULT_HEADERS, timeout=TIMEOUT)
        resp.raise_for_status()
        data = resp.json()
        items = data.get("items") or []
        if not items:
            continue
        for req_item in items[0].get("requisitionList") or []:
            jid = str(req_item.get("Id", ""))
            if not jid or jid in seen_ids:
                continue
            seen_ids.add(jid)
            loc = req_item.get("PrimaryLocation") or req_item.get("PrimaryLocationCountry") or "Not specified"
            apply_url = f"https://{host}/hcmUI/CandidateExperience/en/sites/{site}/job/{jid}"
            desc_parts = [
                req_item.get("ShortDescriptionStr") or "",
                req_item.get("ExternalQualificationsStr") or "",
                req_item.get("ExternalResponsibilitiesStr") or "",
            ]
            results.append({
                "external_id": f"ora-{company['slug']}-{jid}",
                "title": req_item.get("Title", ""),
                "location": loc,
                "raw_mode": req_item.get("WorkplaceType", ""),
                "raw_type": "",
                "raw_exp_level": "",
                "posted_at": _iso_or_now(req_item.get("PostedDate")),
                "application_deadline": _iso_or_now(req_item.get("PostingEndDate")),
                "description": "\n".join(p for p in desc_parts if p),
                "apply_url": apply_url,
                "source_url": company["careers_url"],
                "source_type": "oracle_hcm",
            })
        time.sleep(0.15)
    return results


def fetch_greenhouse(company: Dict[str, Any], session: requests.Session) -> List[Dict[str, Any]]:
    slug = company["source_endpoint"]
    url = f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs?content=true"
    resp = session.get(url, headers=DEFAULT_HEADERS, timeout=25)
    resp.raise_for_status()
    data = resp.json()
    results: List[Dict[str, Any]] = []
    for item in data.get("jobs", []):
        jid = str(item.get("id", ""))
        loc = (item.get("location") or {}).get("name") or "Not specified"
        abs_url = item.get("absolute_url") or company["careers_url"]
        results.append({
            "external_id": f"gh-{slug}-{jid}",
            "title": item.get("title", ""),
            "location": loc,
            "raw_mode": "",
            "raw_type": "",
            "raw_exp_level": "",
            "posted_at": _iso_or_now(item.get("updated_at") or item.get("first_published")),
            "description": item.get("content") or "",
            "apply_url": abs_url,
            "source_url": f"https://boards.greenhouse.io/{slug}",
            "source_type": "greenhouse",
        })
    return results


def fetch_lever(company: Dict[str, Any], session: requests.Session) -> List[Dict[str, Any]]:
    slug = company["source_endpoint"]
    url = f"https://api.lever.co/v0/postings/{slug}?mode=json"
    resp = session.get(url, headers=DEFAULT_HEADERS, timeout=20)
    resp.raise_for_status()
    data = resp.json()
    results: List[Dict[str, Any]] = []
    for item in data if isinstance(data, list) else []:
        jid = str(item.get("id", ""))
        cats = item.get("categories") or {}
        loc = cats.get("location") or ", ".join(cats.get("allLocations") or []) or "Not specified"
        raw_type = cats.get("commitment") or ""
        desc = "\n".join(
            p for p in [
                item.get("descriptionPlain") or item.get("description") or "",
                item.get("additionalPlain") or "",
            ]
            if p
        )
        results.append({
            "external_id": f"lv-{slug}-{jid}",
            "title": item.get("text", ""),
            "location": loc,
            "raw_mode": item.get("workplaceType") or "",
            "raw_type": raw_type,
            "raw_exp_level": "",
            "posted_at": _iso_or_now(item.get("createdAt")),
            "description": desc,
            "apply_url": item.get("hostedUrl") or item.get("applyUrl") or company["careers_url"],
            "source_url": f"https://jobs.lever.co/{slug}",
            "source_type": "lever",
        })
    return results


def fetch_arbeitnow(company: Dict[str, Any], session: requests.Session) -> List[Dict[str, Any]]:
    url = company["source_endpoint"]
    results: List[Dict[str, Any]] = []
    for page in (1, 2):
        resp = session.get(url, params={"page": page}, headers=DEFAULT_HEADERS, timeout=TIMEOUT)
        resp.raise_for_status()
        data = resp.json()
        for item in data.get("data", []):
            slug = item.get("slug", "")
            comp_name = item.get("company_name") or "Arbeitnow Employer"
            results.append({
                "external_id": f"an-{slug}",
                "company_override": comp_name,
                "title": item.get("title", ""),
                "location": item.get("location") or "Europe / Remote",
                "raw_mode": "remote" if item.get("remote") else "",
                "raw_type": ", ".join(item.get("job_types") or []),
                "raw_exp_level": "",
                "posted_at": _iso_or_now(item.get("created_at")),
                "description": item.get("description") or "",
                "apply_url": item.get("url") or company["careers_url"],
                "source_url": item.get("url") or company["careers_url"],
                "source_type": "arbeitnow",
            })
    return results


ADAPTERS = {
    "smartrecruiters": fetch_smartrecruiters,
    "workday": fetch_workday,
    "oracle_hcm": fetch_oracle_hcm,
    "greenhouse": fetch_greenhouse,
    "lever": fetch_lever,
    "arbeitnow": fetch_arbeitnow,
}


def fetch_company_jobs(company: Dict[str, Any], session: requests.Session) -> List[Dict[str, Any]]:
    stype = company.get("source_type", "official_portal")
    adapter = ADAPTERS.get(stype)
    if not adapter:
        return []
    return adapter(company, session)
