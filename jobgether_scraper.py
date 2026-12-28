"""Public Jobgether job search API integration."""

from datetime import datetime, timedelta, timezone
import json
import logging
import re
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Optional

import config
from jobicy_scraper import clean_html
from linkedin_scraper import LinkedInJobScraper
from scraper_utils import is_safe_http_url

logger = logging.getLogger(__name__)

_NON_ENGLISH_TITLE_RE = re.compile(
    r"(?:\b(?:analista|automatizador|ingenier[oa]|desarrollador|pruebas|calidad|"
    r"desenvolvedor|engenheiro|qualidade|ing[eé]nieur|d[eé]veloppeur|qualit[eé]|"
    r"werkstudent|sachbearbeiter|mitarbeiter|entwicklung|daten)\b"
    r"|[(\[]\s*(?:[mfw]\s*/\s*[mfw]\s*/\s*[dw]|h\s*/\s*f)\s*[)\]])",
    re.IGNORECASE,
)


class JobgetherJobScraper:
    """Read public Jobgether JSON listings and keep fresh Ireland-compatible QA roles."""

    API_URL = "https://jobgether.com/astroapi/ai/jobs.json"
    USER_AGENT = (
        "QA-SDET-Job-Tracker/1.0 "
        "(+https://github.com/pegasovich/job-tracker; personal job search)"
    )
    JOB_REFERENCES = "qa-tester,test-automation-engineer,qa-engineer,qa-automation-engineer"
    LOCATIONS = "ireland"
    MAX_PAGES = 2
    PAGE_LIMIT = 25

    def _fetch_page(self, page: int = 1, limit: int = PAGE_LIMIT) -> Dict[str, Any]:
        params = urllib.parse.urlencode(
            {
                "locations": self.LOCATIONS,
                "jobReferences": self.JOB_REFERENCES,
                "remoteType": "full-remote",
                "sort": "date",
                "page": max(1, page),
                "limit": min(max(1, limit), self.PAGE_LIMIT),
            }
        )
        url = f"{self.API_URL}?{params}"
        request = urllib.request.Request(
            url,
            headers={
                "Accept": "application/json",
                "User-Agent": self.USER_AGENT,
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                payload = json.loads(response.read().decode("utf-8", errors="replace"))
        except (urllib.error.URLError, TimeoutError, OSError, ValueError, TypeError) as exc:
            logger.error("Jobgether API request failed for page %s: %s", page, exc)
            return {}

        return payload if isinstance(payload, dict) else {}

    @staticmethod
    def _parse_posted_at(raw_value: Any) -> Optional[datetime]:
        text = str(raw_value or "").strip()
        if not text:
            return None
        if text.endswith("Z"):
            text = f"{text[:-1]}+00:00"
        try:
            parsed = datetime.fromisoformat(text)
        except ValueError:
            return None
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)

    @staticmethod
    def _is_non_english_title(title: str) -> bool:
        return bool(title and _NON_ENGLISH_TITLE_RE.search(title))

    @classmethod
    def _parse_job(
        cls,
        raw_job: Dict[str, Any],
        *,
        cutoff: Optional[datetime] = None,
    ) -> tuple[Optional[Dict[str, Any]], bool]:
        """Parse one Jobgether API item. Returns (job_or_none, is_stale)."""
        posted_at = cls._parse_posted_at(raw_job.get("postedAt"))
        if cutoff is not None and posted_at is not None and posted_at < cutoff:
            return None, True

        job_id = str(raw_job.get("id") or "").strip()
        title = clean_html(str(raw_job.get("title") or ""))
        url = str(raw_job.get("url") or "").strip()
        if not job_id or not title or not is_safe_http_url(url):
            return None, False

        if cls._is_non_english_title(title):
            return None, False
        if LinkedInJobScraper.is_non_software_healthcare_role(title, ""):
            return None, False
        if LinkedInJobScraper.is_non_software_quality_evaluation_role(title, ""):
            return None, False
        if not LinkedInJobScraper.is_qa_title(title):
            return None, False
        if getattr(config, "EXCLUDE_POLISH_DOMESTIC_ROLES", True) and config.is_polish_domestic_title(title):
            return None, False
        if config.has_non_allowed_language_requirement(title):
            return None, False

        remote_label = clean_html(str(raw_job.get("remote") or ""))
        if not re.search(r"\b(?:full\s*remote|remote[\s-]*first|remote)\b", remote_label, re.IGNORECASE):
            return None, False
        if re.search(r"\b(?:hybrid|on[\s-]*site)\b", remote_label, re.IGNORECASE):
            return None, False

        location = clean_html(str(raw_job.get("location") or ""))
        if not location or LinkedInJobScraper.is_location_blocked(location):
            return None, False
        if not LinkedInJobScraper.has_eligible_remote_scope(location):
            return None, False

        company = clean_html(str(raw_job.get("company") or "")) or "Unknown Company"
        salary = clean_html(str(raw_job.get("salaryRange") or ""))
        employment_type = clean_html(str(raw_job.get("contractType") or "")) or "Not specified"

        return {
            "id": f"jobgether_{job_id}",
            "title": title,
            "company": company,
            "location": location,
            "url": url,
            "posted_date": posted_at.strftime("%Y-%m-%d") if posted_at is not None else "",
            "description": "",
            "salary": salary,
            "employment_type": employment_type,
            "source": "Jobgether",
            "workplace_type": "remote",
        }, False

    @classmethod
    def parse_jobs(
        cls,
        raw_jobs: List[Dict[str, Any]],
        limit: int = 25,
        max_age_days: int = 14,
        *,
        now: Optional[datetime] = None,
    ) -> tuple[List[Dict[str, Any]], bool]:
        if limit <= 0 or not isinstance(raw_jobs, list):
            return [], False

        reference_now = now or datetime.now(timezone.utc)
        cutoff = reference_now - timedelta(days=max_age_days) if max_age_days > 0 else None

        found: Dict[str, Dict[str, Any]] = {}
        saw_stale = False
        for raw_job in raw_jobs:
            if not isinstance(raw_job, dict):
                continue
            job, is_stale = cls._parse_job(raw_job, cutoff=cutoff)
            if is_stale:
                saw_stale = True
                continue
            if job and job["id"] not in found:
                found[job["id"]] = job
                if len(found) >= limit:
                    break
        return list(found.values()), saw_stale

    def search_jobs(
        self,
        limit: int = 25,
        max_age_days: int = 14,
        *,
        now: Optional[datetime] = None,
    ) -> List[Dict[str, Any]]:
        if limit <= 0:
            return []

        found: Dict[str, Dict[str, Any]] = {}
        for page_number in range(1, self.MAX_PAGES + 1):
            payload = self._fetch_page(page=page_number, limit=min(self.PAGE_LIMIT, limit))
            raw_jobs = payload.get("jobs")
            if not isinstance(raw_jobs, list) or not raw_jobs:
                break

            jobs, saw_stale = self.parse_jobs(
                raw_jobs,
                limit=limit - len(found),
                max_age_days=max_age_days,
                now=now,
            )
            for job in jobs:
                found.setdefault(job["id"], job)
                if len(found) >= limit:
                    return list(found.values())

            has_more = bool((payload.get("pagination") or {}).get("hasMore"))
            if saw_stale or not has_more:
                break

        return list(found.values())
