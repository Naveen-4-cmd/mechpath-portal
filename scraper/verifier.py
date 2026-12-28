"""
Concurrent HTTP verification for official application links.

Marks links explicitly:
- 200..399 -> verified active (is_verified=True, status='active')
- 404 / 410 -> expired (status='expired')
- 403 / 429 / 5xx / timeout -> unverified (never falsely marks active or deleted!)
"""

import concurrent.futures
from typing import Dict, List, Tuple
import requests

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; MechPathVerifier/1.0; +StudentJobPortal)",
    "Accept": "text/html,application/xhtml+xml,application/json;q=0.9,*/*;q=0.8",
}


def _check_one(job_id: int, url: str) -> Tuple[int, str, bool, int]:
    if not url or not url.startswith(("http://", "https://")):
        return job_id, "unverified", False, 0
    try:
        resp = requests.head(url, headers=HEADERS, allow_redirects=True, timeout=8)
        code = resp.status_code
        # Many ATS endpoints return 405 Method Not Allowed for HEAD
        if code in (405, 400):
            resp = requests.get(url, headers=HEADERS, allow_redirects=True, timeout=8, stream=True)
            code = resp.status_code
            resp.close()
        if 200 <= code < 400:
            return job_id, "active", True, code
        if code in (404, 410):
            return job_id, "expired", True, code
        return job_id, "unverified", False, code
    except requests.RequestException:
        return job_id, "unverified", False, 0


def verify_job_links(jobs: List[Tuple[int, str]], max_workers: int = 16) -> Dict[int, Dict]:
    results: Dict[int, Dict] = {}
    if not jobs:
        return results
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = [executor.submit(_check_one, jid, url) for jid, url in jobs]
        for f in concurrent.futures.as_completed(futures):
            jid, status, verified, code = f.result()
            results[jid] = {
                "status": status,
                "is_verified": verified,
                "http_status": code,
            }
    return results
