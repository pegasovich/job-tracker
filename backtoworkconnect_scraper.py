"""Public Back to Work Connect job-board integration."""

import json
import logging
import re
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from typing import Any, Dict, List, Optional

import config
from jobicy_scraper import clean_html
from linkedin_scraper import LinkedInJobScraper
from scraper_utils import is_safe_http_url

logger = logging.getLogger(__name__)

_IRISH_COUNTIES_RE = re.compile(
    r"\b(?:carlow|cavan|clare|cork|donegal|dublin|galway|kerry|kildare|"
    r"kilkenny|laois|leitrim|limerick|longford|louth|mayo|meath|monaghan|"
    r"offaly|roscommon|sligo|tipperary|waterford|westmeath|wexford|wicklow)\b",
    re.IGNORECASE,
)


class _InertiaPayloadParser(HTMLParser):
    """Capture the public Inertia page payload without parsing unrelated page HTML."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.data_page: Optional[str] = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, Optional[str]]]) -> None:
        if tag.lower() != "div":
            return
        attributes = dict(attrs)
        if attributes.get("id") == "app":
            self.data_page = attributes.get("data-page")


class BackToWorkConnectJobScraper:
    """Read public listings and keep only Ireland-compatible software QA roles."""

    SEARCH_URL = "https://backtoworkconnect.ie/search/job"
    BASE_URL = "https://backtoworkconnect.ie"
    USER_AGENT = (
        "QA-SDET-Job-Tracker/1.0 "
        "(+https://github.com/pegasovich/job-tracker; personal job search)"
    )
    MAX_PAGES = 20

    def _fetch_page(self, page: int = 1) -> Dict[str, Any]:
        url = self.SEARCH_URL
        if page > 1:
            url = f"{url}?{urllib.parse.urlencode({'page': page})}"
        request = urllib.request.Request(
            url,
            headers={
                "Accept": "text/html,application/xhtml+xml",
                "User-Agent": self.USER_AGENT,
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                page_html = response.read().decode("utf-8", errors="replace")
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            logger.error("Back to Work Connect request failed for page %s: %s", page, exc)
            return {}

        parser = _InertiaPayloadParser()
        try:
            parser.feed(page_html)
            parser.close()
            payload = json.loads(parser.data_page or "")
        except (ValueError, TypeError) as exc:
            logger.warning("Could not parse Back to Work Connect page %s: %s", page, exc)
            return {}

        props = payload.get("props") if isinstance(payload, dict) else None
        jobs = props.get("jobs") if isinstance(props, dict) else None
        return jobs if isinstance(jobs, dict) else {}

    @staticmethod
    def _location(raw_job: Dict[str, Any]) -> str:
        values = []
        for field in ("city", "region"):
            value = str(raw_job.get(field) or "").strip()
            if value and value not in values:
                values.append(value)
        location = ", ".join(values)
        if re.search(r"\bnationwide\b", location, re.IGNORECASE):
            return "Ireland"
        if _IRISH_COUNTIES_RE.search(location) and not re.search(
            r"\b(?:northern\s+ireland|united\s+kingdom|uk)\b", location, re.IGNORECASE
        ):
            if not re.search(r"\bireland\b", location, re.IGNORECASE):
                location = f"{location}, Ireland" if location else "Ireland"
        return location

    @classmethod
    def _parse_job(
        cls,
        raw_job: Dict[str, Any],
        classifier: Optional[LinkedInJobScraper] = None,
    ) -> Optional[Dict[str, Any]]:
        title = clean_html(str(raw_job.get("title") or ""))
        job_id = str(raw_job.get("id") or "").strip()
        alias = str(raw_job.get("alias") or "").strip().strip("/")
        if not title or not job_id.isdigit() or not alias:
            return None
        if not LinkedInJobScraper.is_qa_title(title):
            return None

        alias = re.sub(rf"[-_]{re.escape(job_id)}$", "", alias)
        if not alias:
            return None
        url = f"{cls.BASE_URL}/job/{urllib.parse.quote(alias, safe='-_')}_{job_id}"
        if not is_safe_http_url(url):
            return None

        location = cls._location(raw_job)
        if not location or LinkedInJobScraper.is_location_blocked(location):
            return None
        if not LinkedInJobScraper.has_eligible_remote_scope(location):
            return None

        description = clean_html(str(raw_job.get("description") or ""))
        if not description:
            description = clean_html(str(raw_job.get("mobile_description") or ""))
        if config.has_non_allowed_language_requirement(f"{title} {description}"):
            return None

        remote_type = str(raw_job.get("remote_type") or "").strip()
        if re.search(r"\bhybrid\b", remote_type, re.IGNORECASE):
            workplace_hint = "Hybrid role. "
        elif re.search(r"\bremote\b", remote_type, re.IGNORECASE):
            workplace_hint = "Fully remote role. "
        elif re.search(r"\b(?:in[\s-]?person|on[\s-]?site)\b", remote_type, re.IGNORECASE) and config.local_onsite_town(location):
            workplace_hint = "On-site role. "
        else:
            return None

        active_classifier = classifier if classifier is not None else LinkedInJobScraper(location="Ireland")
        workplace_type = active_classifier.detect_workplace_type(
            title,
            location,
            f"{workplace_hint}{description}",
        )
        if workplace_type not in {"remote", "hybrid"} and not (
            workplace_type == "onsite" and config.local_onsite_town(location)
        ):
            return None
        if LinkedInJobScraper.is_description_blocked(description):
            return None

        organization = raw_job.get("organization")
        company = (
            clean_html(str(organization.get("name") or ""))
            if isinstance(organization, dict)
            else ""
        )
        if not company:
            company = "Unknown Company"

        salary_parts = [
            str(raw_job.get("minimum_salary") or "").strip(),
            str(raw_job.get("maximum_salary") or "").strip(),
        ]
        salary_type = str(raw_job.get("salary_type") or "").strip()
        salary = ""
        if any(salary_parts):
            salary_range = "–".join(part for part in salary_parts if part)
            salary = f"{salary_range} {salary_type}".strip()

        raw_posted = (
            raw_job.get("published_at")
            or raw_job.get("posted_at")
            or raw_job.get("created_at")
            or ""
        )
        posted_date = str(raw_posted).strip()[:10] if raw_posted else ""

        return {
            "id": f"backtoworkconnect_{job_id}",
            "title": title,
            "company": company,
            "location": location,
            "url": url,
            "posted_date": posted_date,
            "description": description,
            "salary": salary,
            "employment_type": str(raw_job.get("contract_type") or "Not specified").strip(),
            "source": "Back to Work Connect",
            "workplace_type": workplace_type,
        }

    @classmethod
    def parse_jobs(cls, raw_jobs: List[Dict[str, Any]], limit: int = 30) -> List[Dict[str, Any]]:
        if limit <= 0 or not isinstance(raw_jobs, list):
            return []

        found: Dict[str, Dict[str, Any]] = {}
        classifier = LinkedInJobScraper(location="Ireland")
        for raw_job in raw_jobs:
            if not isinstance(raw_job, dict):
                continue
            job = cls._parse_job(raw_job, classifier=classifier)
            if job and job["id"] not in found:
                found[job["id"]] = job
                if len(found) >= limit:
                    break
        return list(found.values())

    def search_jobs(self, limit: int = 30) -> List[Dict[str, Any]]:
        if limit <= 0:
            return []

        found: Dict[str, Dict[str, Any]] = {}
        page = self._fetch_page(1)
        if not page:
            return []
        last_page = page.get("last_page", 1)
        try:
            last_page = min(max(int(last_page), 1), self.MAX_PAGES)
        except (TypeError, ValueError):
            last_page = 1

        for page_number in range(1, last_page + 1):
            page_data = page if page_number == 1 else self._fetch_page(page_number)
            raw_jobs = page_data.get("data") if isinstance(page_data, dict) else None
            if not isinstance(raw_jobs, list) or not raw_jobs:
                break
            for job in self.parse_jobs(raw_jobs, limit=limit - len(found)):
                found.setdefault(job["id"], job)
                if len(found) >= limit:
                    return list(found.values())
        return list(found.values())
