"""FreeHire public agent API scraper for Ireland-eligible remote QA/SDET roles."""

import json
import logging
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Optional

from jobicy_scraper import clean_html
from linkedin_scraper import LinkedInJobScraper
from scraper_utils import is_safe_http_url

logger = logging.getLogger(__name__)


def _resolve_freehire_url(item: Dict[str, Any]) -> str:
    """Return the direct listing URL when safe, otherwise fall back to apply_url."""
    direct_url = str(item.get("url") or "").strip()
    if is_safe_http_url(direct_url):
        return direct_url
    apply_url = str(item.get("apply_url") or "").strip()
    if is_safe_http_url(apply_url):
        return apply_url
    return ""


def _format_employment_type(item: Dict[str, Any]) -> str:
    """Format FreeHire employment_type label when present."""
    emp = str(item.get("employment_type") or "").strip()
    if not emp and isinstance(item.get("enrichment"), dict):
        emp = str(item["enrichment"].get("employment_type") or "").strip()
    return emp.replace("_", " ").title() if emp else ""


def _format_enrichment_salary(item: Dict[str, Any]) -> str:
    """Format salary from FreeHire enrichment fields, falling back to top-level salary."""
    enrichment = item.get("enrichment")
    if isinstance(enrichment, dict):
        low = enrichment.get("salary_min")
        high = enrichment.get("salary_max")
        currency = str(enrichment.get("salary_currency") or "").strip().upper()
        period = str(enrichment.get("salary_period") or "").strip()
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
    return str(item.get("salary") or "").strip()


def is_freehire_eligible(item: Dict[str, Any]) -> bool:
    """Return True when a FreeHire listing is an open, remote, IE-eligible QA/SDET role."""
    if not isinstance(item, dict):
        return False
    if item.get("closed_at") is not None:
        return False

    source_name = str(item.get("source") or "").strip().lower()
    if source_name == "jobgether":
        return False

    work_mode = str(item.get("work_mode") or "").strip().lower()
    if not (work_mode == "remote" or item.get("remote") is True):
        return False

    raw_countries = item.get("countries")
    if isinstance(raw_countries, list) and len(raw_countries) > 0:
        countries = {str(code).strip().lower() for code in raw_countries if str(code).strip()}
        if countries and "ie" not in countries:
            return False

    title = str(item.get("title") or "").strip()
    if not title or not LinkedInJobScraper.is_qa_title(title):
        return False

    if not _resolve_freehire_url(item):
        return False

    slug = str(item.get("public_slug") or "").strip()
    return bool(slug)


class FreeHireScraper:
    """Fetch remote QA/SDET listings from the public FreeHire agent search API."""

    API_URL = "https://freehire.me/api/v1/agent/jobs/search"
    MAX_PAGE_LIMIT = 100
    USER_AGENT = (
        "QA-SDET-Job-Tracker/1.0 "
        "(+https://github.com/pegasovich/job-tracker; personal job search)"
    )

    def _build_search_url(
        self,
        query: str = "",
        limit: int = 50,
        offset: int = 0,
        category: str = "qa",
        exclude_sources: Optional[List[str]] = None,
        posted_within_days: Optional[int] = 30,
    ) -> str:
        capped_limit = max(1, min(int(limit), self.MAX_PAGE_LIMIT))
        # FreeHire ignores country=IE&remote=true and exclude_source(s);
        # use countries=ie, work_mode=remote, and source_exclude.
        params: Dict[str, Any] = {
            "countries": "ie",
            "work_mode": "remote",
            "description_format": "text",
            "limit": capped_limit,
            "offset": max(0, int(offset)),
        }
        q_clean = str(query or "").strip()
        if q_clean:
            params["q"] = q_clean
        cat_clean = str(category or "").strip()
        if cat_clean:
            params["category"] = cat_clean
        excluded = [str(s).strip() for s in (exclude_sources or []) if str(s).strip()]
        if excluded:
            params["source_exclude"] = ",".join(excluded)
        if posted_within_days is not None and int(posted_within_days) > 0:
            params["posted_within_days"] = int(posted_within_days)
        return f"{self.API_URL}?{urllib.parse.urlencode(params)}"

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
            logger.error("FreeHire API request failed (%s): %s", url, exc)
            return None

    @classmethod
    def parse_items(
        cls,
        raw_items: List[Dict[str, Any]],
        keyword: str = "",
    ) -> List[Dict[str, Any]]:
        """Normalize eligible FreeHire records into standard tracker job dicts."""
        if not isinstance(raw_items, list):
            return []

        results: List[Dict[str, Any]] = []
        for item in raw_items:
            if not is_freehire_eligible(item):
                continue

            slug = str(item.get("public_slug") or "").strip()
            location = str(item.get("location") or "").strip()
            if not location:
                # The API's country list is a broad guess, so do not present it as a confirmed Ireland scope.
                location = "Remote (страна не указана)"

            job: Dict[str, Any] = {
                "id": f"freehire_{slug}",
                "title": str(item.get("title") or "").strip(),
                "company": str(item.get("company") or "Unknown Company").strip(),
                "location": location,
                "url": _resolve_freehire_url(item),
                "posted_date": str(item.get("posted_at") or "")[:10],
                "description": clean_html(str(item.get("description") or "")),
                "workplace_type": "remote",
                "source": "FreeHire",
            }
            salary = _format_enrichment_salary(item)
            if salary:
                job["salary"] = salary
            employment_type = _format_employment_type(item)
            if employment_type:
                job["employment_type"] = employment_type
            source_origin = str(item.get("source") or "").strip()
            if source_origin:
                job["source_origin"] = source_origin
            reality = item.get("reality")
            if isinstance(reality, dict):
                reality_class = str(reality.get("class") or "").strip()
                if reality_class:
                    job["reality_class"] = reality_class
                if reality.get("repost_count") is not None:
                    try:
                        job["repost_count"] = int(reality["repost_count"])
                    except (TypeError, ValueError):
                        pass
                if isinstance(reality.get("fake_freshness"), bool):
                    job["fake_freshness"] = reality["fake_freshness"]
                if reality.get("age_days") is not None:
                    try:
                        job["posted_age_days"] = int(reality["age_days"])
                    except (TypeError, ValueError):
                        pass
            if keyword:
                job["keyword"] = keyword
            results.append(job)

        return results

    def search_jobs(
        self,
        queries: Optional[List[str]] = None,
        limit: int = 50,
        category: str = "qa",
        exclude_sources: Optional[List[str]] = None,
        posted_within_days: Optional[int] = 30,
    ) -> List[Dict[str, Any]]:
        """Query FreeHire (one page per term) and deduplicate across terms."""
        if limit <= 0:
            return []

        query_list = queries if queries is not None else [""]
        excluded = exclude_sources if exclude_sources is not None else ["jobgether"]
        per_query_limit = min(int(limit), self.MAX_PAGE_LIMIT)
        found: Dict[str, Dict[str, Any]] = {}

        for query in query_list:
            url = self._build_search_url(
                query=query,
                limit=per_query_limit,
                offset=0,
                category=category,
                exclude_sources=excluded,
                posted_within_days=posted_within_days,
            )
            payload = self._fetch_json(url)
            if not payload:
                continue
            meta = payload.get("meta")
            if isinstance(meta, dict):
                ignored_params = meta.get("ignored_params")
                ignored_values = meta.get("ignored_values")
                if ignored_params or ignored_values:
                    logger.warning(
                        "FreeHire ignored query filters: params=%s values=%s",
                        ignored_params,
                        ignored_values,
                    )
            raw_items = payload.get("data")
            if not isinstance(raw_items, list):
                continue

            for job in self.parse_items(raw_items, keyword=str(query or "").strip()):
                job_id = job["id"]
                if job_id not in found:
                    found[job_id] = job
                    if len(found) >= limit:
                        return list(found.values())

        return list(found.values())
