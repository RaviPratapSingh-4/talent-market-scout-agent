import os
import time

import httpx
from dotenv import load_dotenv
from langchain_core.tools import tool

from app.models import Posting

load_dotenv()
BASE = "https://api.adzuna.com/v1/api/jobs"
PAGE_SIZE, MAX_PAGES, TIMEOUT, RETRIES = 50, 5, 20.0, 3

class AdzunaError(Exception):
    def __init__(self, kind: str, detail: str = ""):
        super().__init__(f"{kind}: {detail}")
        self.kind = kind

def _get(client: httpx.Client, url: str, params: dict) -> dict:
    last = "unknown"
    for attempt in range(RETRIES):
        try:
            r = client.get(url, params=params, timeout=TIMEOUT)
        except (httpx.TimeoutException, httpx.TransportError) as e:
            last = f"timeout/network ({type(e).__name__})"
        else:
            if r.status_code == 200:
                try:
                    return r.json()
                except ValueError:
                    raise AdzunaError("bad_response", "invalid JSON")
            if r.status_code in (401, 403):
                raise AdzunaError("auth", "check ADZUNA_APP_ID / ADZUNA_APP_KEY")
            if r.status_code == 404 or (400 <= r.status_code < 500 and r.status_code != 429):
                raise AdzunaError("bad_request", f"HTTP {r.status_code} (unsupported country or bad params?)")
            last = f"HTTP {r.status_code}"          # 429 or 5xx: worth retrying
            wait = r.headers.get("Retry-After")
            if wait and wait.isdigit():
                time.sleep(min(int(wait), 10))
                continue
        time.sleep(2 ** attempt)
    raise AdzunaError("unavailable", f"gave up after {RETRIES} attempts ({last})")

def parse_posting(raw: dict, country: str) -> Posting | None:
    if not raw.get("id") or not raw.get("title"):
        return None                                   # unusable: no identity
    return Posting(
        id=str(raw["id"]), title=raw["title"],
        employer=(raw.get("company") or {}).get("display_name"),
        location=(raw.get("location") or {}).get("display_name"),
        url=raw.get("redirect_url"), created=raw.get("created"),
        category=(raw.get("category") or {}).get("label"),
        description=raw.get("description") or "",
        salary_min=raw.get("salary_min"), salary_max=raw.get("salary_max"),
        salary_is_predicted=str(raw.get("salary_is_predicted")) == "1",
        country=country,
    )

def fetch_postings(country: str, what: str, where: str, max_days_old: int = 30,
                   max_pages: int = MAX_PAGES, client: httpx.Client | None = None) -> dict:
    app_id, app_key = os.getenv("ADZUNA_APP_ID"), os.getenv("ADZUNA_APP_KEY")
    if not app_id or not app_key:
        raise AdzunaError("auth", "ADZUNA_APP_ID / ADZUNA_APP_KEY missing in .env")
    country = country.lower().strip()
    own = client is None
    client = client or httpx.Client()
    postings, errors, dropped, api_total, pages = [], [], 0, None, 0
    try:
        for page in range(1, max_pages + 1):
            params = {"app_id": app_id, "app_key": app_key, "what": what, "where": where,
                      "results_per_page": PAGE_SIZE, "max_days_old": max_days_old}
            try:
                data = _get(client, f"{BASE}/{country}/search/{page}", params)
            except AdzunaError as e:
                if e.kind == "auth":
                    raise                               # bad credentials: fail loudly, not as an empty result
                errors.append(f"page {page}: {e}")
                break                                   # keep partial results
            pages += 1
            api_total = data.get("count", api_total)
            results = data.get("results") or []
            for raw in results:
                p = parse_posting(raw, country)
                if p:
                    postings.append(p)
                else:
                    dropped += 1
            if len(results) < PAGE_SIZE or (api_total is not None and pages * PAGE_SIZE >= api_total):
                break
    finally:
        if own:
            client.close()
    return {
        "postings": [p.model_dump() for p in postings],
        "log": {"country": country, "what": what, "where": where, "max_days_old": max_days_old,
                "pages_fetched": pages, "api_total": api_total, "dropped_invalid": dropped,
                "errors": errors, "capped": bool(api_total and api_total > len(postings) + dropped and not errors)},
    }

@tool(response_format="content_and_artifact")
def search_jobs(what: str, where: str, country: str = "in", max_days_old: int = 30) -> tuple[str, dict]:
    """Search job postings on Adzuna.

    what: job title keywords, e.g. 'data analyst'.
    where: city or region, e.g. 'Bangalore' or 'Texas'.
    country: lowercase 2-letter Adzuna country code, e.g. 'in', 'us', 'gb'.
    max_days_old: only postings newer than this many days (default 30).
    Returns a short summary; the full postings are stored by the system.
    """
    result = fetch_postings(country, what, where, max_days_old, max_pages=MAX_PAGES) 
    log = result["log"]
    summary = (f"Fetched {len(result['postings'])} postings in {log['pages_fetched']} page(s); "
               f"Adzuna reports {log['api_total']} total matches. Errors: {log['errors'] or 'none'}.")
    return summary, result