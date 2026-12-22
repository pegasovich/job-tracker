"""EuroJobs public REST API scraper for EU/EEA remote QA/SDET roles."""

import json
import logging
import re
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Optional, Set

from jobicy_scraper import clean_html
from linkedin_scraper import LinkedInJobScraper
from scraper_utils import is_safe_http_url

logger = logging.getLogger(__name__)

_REMOTE_SCOPE_ELIGIBLE_RE = re.compile(
    r"\b(?:europe|european\s+union|eu|emea|worldwide|global|ireland|ie)\b",
    re.IGNORECASE,
)


def _format_salary(raw_salary: Any) -> str:
    """Format EuroJobs salary field when present."""
    if not raw_salary:
        return ""
    if isinstance(raw_salary, str):
        return raw_salary.strip()
    if isinstance(raw_salary, dict):
        low = raw_salary.get("min")
        high = raw_salary.get("max")
        currency = str(raw_salary.get("currency") or "").strip().upper()
        period = str(raw_salary.get("period") or "").strip()
        parts = []
        if low is not None and high is not None:
            parts.append(f"{low}-{high}")
        elif low is not None:
            parts.append(f"from {low}")
        elif high is not None:
            parts.append(f"up to {high}")
        if parts:
            text = " ".join(parts + ([currency] if currency else []))
            return f"{text} / {period}" if period else text
    return ""


def _format_employment_type(raw_item: Dict[str, Any]) -> str:
    """Extract a readable employment type label from a EuroJobs record."""
    emp = str(raw_item.get("employment_type") or "").strip()
    if emp:
        return emp.replace("_", " ").title()
    job_types = raw_item.get("job_types")
    if isinstance(job_types, list) and job_types:
        return ", ".join(str(t).strip() for t in job_types if str(t).strip())
    return ""


def is_eurojobs_eligible(item: Dict[str, Any]) -> bool:
    """Return True when a EuroJobs listing is a live, remote, Ireland-eligible QA/SDET role."""
    if not isinstance(item, dict):
        return False
    if item.get("live") is False:
        return False

    work_mode = str(item.get("work_mode") or "").strip().lower()
    if not (item.get("remote") is True or work_mode == "remote"):
        return False

    title = str(item.get("title") or "").strip()
    if not title or not LinkedInJobScraper.is_qa_title(title):
        return False

    url = str(item.get("url") or "").strip()
    if not is_safe_http_url(url):
        return False

    countries = [
        str(code).strip().upper()
        for code in (item.get("countries") or [])
        if str(code).strip()
    ]
    remote_scope = str(item.get("remote_scope") or "").strip()
    if "IE" in countries or _REMOTE_SCOPE_ELIGIBLE_RE.search(remote_scope):
        return True
    return False


class EuroJobsScraper:
    """Fetch remote QA/SDET listings from the public EuroJobs API."""

    API_LIST_URL = "https://eurojobs.ai/api/v1/jobs"
    API_DETAIL_URL = "https://eurojobs.ai/api/v1/jobs/{job_id}"
    USER_AGENT = (
        "QA-SDET-Job-Tracker/1.0 "
        "(+https://github.com/pegasovich/job-tracker; personal job search)"
    )

    def _fetch_json(self, url: str) -> Optional[Dict[str, Any]]:
        request = urllib.request.Request(
            url,
            headers={"Accept": "application/json", "User-Agent": self.USER_AGENT},
        )
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                payload = json.loads(response.read().decode("utf-8", errors="replace"))
            return payload if isinstance(payload, dict) else None
        except (urllib.error.URLError, TimeoutError, ValueError, OSError) as exc:
            logger.error("EuroJobs API request failed (%s): %s", url, exc)
            return None

    def _fetch_list(self, query: str, page: int = 1) -> tuple[List[Dict[str, Any]], Dict[str, Any]]:
        params = urllib.parse.urlencode(
            {
                "q": query,
                "country": "IE",
                "remote": "true",
                "page": page,
            }
        )
        payload = self._fetch_json(f"{self.API_LIST_URL}?{params}")
        if not payload:
            return [], {}
        items = payload.get("data")
        meta = payload.get("meta")
        return (
            items if isinstance(items, list) else [],
            meta if isinstance(meta, dict) else {},
        )

    def _fetch_detail_description(self, raw_id: str) -> str:
        safe_id = urllib.parse.quote(str(raw_id), safe="")
        payload = self._fetch_json(self.API_DETAIL_URL.format(job_id=safe_id))
        if not payload:
            return ""
        data = payload.get("data") if isinstance(payload.get("data"), dict) else payload
        html_desc = str(data.get("description_html") or "").strip()
        if not html_desc:
            return ""
        return clean_html(html_desc)

    @classmethod
    def parse_list_items(
        cls,
        raw_items: List[Dict[str, Any]],
        keyword: str = "",
    ) -> List[Dict[str, Any]]:
        """Normalize eligible EuroJobs list items into standard tracker job dicts."""
        if not isinstance(raw_items, list):
            return []

        results: List[Dict[str, Any]] = []
        for item in raw_items:
            if not is_eurojobs_eligible(item):
                continue

            raw_id = str(item.get("id") or "").strip()
            if not raw_id:
                continue

            snippet = clean_html(str(item.get("description_snippet") or ""))
            location = str(item.get("location") or "").strip()
            if not location:
                remote_scope = str(item.get("remote_scope") or "").strip()
                location = f"Remote ({remote_scope})" if remote_scope else "Remote (Europe)"

            job: Dict[str, Any] = {
                "id": f"eurojobs_{raw_id}",
                "title": str(item.get("title") or "").strip(),
                "company": str(item.get("company_name") or "Unknown Company").strip(),
                "location": location,
                # Always use the public listing URL (not apply_url, which goes through EuroJobs login)
                # to preserve attribution back to eurojobs.ai.
                "url": str(item.get("url") or "").strip(),
                "posted_date": str(item.get("posted_at") or "")[:10],
                "description": snippet,
                "workplace_type": "remote",
                "source": "EuroJobs",
            }
            salary = _format_salary(item.get("salary"))
            if salary:
                job["salary"] = salary
            employment_type = _format_employment_type(item)
            if employment_type:
                job["employment_type"] = employment_type
            if keyword:
                job["keyword"] = keyword
            results.append(job)

        return results

    def search_jobs(
        self,
        queries: Optional[List[str]] = None,
        max_pages: int = 2,
        limit: int = 40,
        max_detail_fetches: int = 20,
        skip_ids: Optional[Set[str]] = None,
    ) -> List[Dict[str, Any]]:
        """Query EuroJobs, deduplicate across queries/pages, and enrich new roles lazily."""
        if limit <= 0 or max_pages <= 0:
            return []

        query_list = queries or ["QA", "SDET", "test automation", "test"]
        seen_ids = set(skip_ids or ())
        found: Dict[str, Dict[str, Any]] = {}
        detail_fetches = 0

        for query in query_list:
            for page in range(1, max_pages + 1):
                raw_items, meta = self._fetch_list(query=query, page=page)
                if not raw_items:
                    break

                for job in self.parse_list_items(raw_items, keyword=query):
                    job_id = job["id"]
                    if job_id in found:
                        continue

                    if job_id not in seen_ids and detail_fetches < max_detail_fetches:
                        raw_id = job_id.removeprefix("eurojobs_")
                        detail_desc = self._fetch_detail_description(raw_id)
                        detail_fetches += 1
                        if detail_desc:
                            job["description"] = detail_desc

                    found[job_id] = job
                    if len(found) >= limit:
                        return list(found.values())

                try:
                    total = int(meta.get("total", 0))
                    per_page = int(meta.get("per_page", len(raw_items) or 50))
                except (TypeError, ValueError):
                    break
                if total and page * per_page >= total:
                    break

        return list(found.values())
