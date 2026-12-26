"""
Lever ATS Scraper for Direct Tech Company Career Portals.
Queries official Lever Job Board APIs (api.lever.co/v0/postings/{company}?mode=json)
for remote QA / SDET openings with zero middleman or scraper bans.
"""

import urllib.error
import urllib.request
import urllib.parse
import json
import re
import html
import random
import datetime
import logging
from typing import List, Dict, Optional, Any

try:
    import config
except ImportError:
    config = None

from scraper_utils import USER_AGENTS, parallel_fetch_all

logger = logging.getLogger(__name__)


class LeverJobScraper:
    BASE_URL = "https://api.lever.co/v0/postings/{company}?mode=json"
    EU_BASE_URL = "https://api.eu.lever.co/v0/postings/{company}?mode=json"

    def __init__(self, companies: Optional[List[str]] = None):
        if companies is not None:
            self.companies = companies
        elif config and hasattr(config, "LEVER_COMPANIES"):
            self.companies = config.LEVER_COMPANIES
        else:
            self.companies = [
                "palantir",
                "spotify",
                "wealthfront",
                "outreach",
                "glide",
            ]

    def _fetch_company_jobs(self, company: str) -> Optional[List[Dict[str, Any]]]:
        headers = {
            "User-Agent": random.choice(USER_AGENTS),
            "Accept": "application/json",
            "Accept-Language": "en-US,en;q=0.9",
        }
        last_error: Optional[Exception] = None
        for template in (self.BASE_URL, self.EU_BASE_URL):
            url = template.format(company=urllib.parse.quote(company.strip(), safe="-"))
            req = urllib.request.Request(url, headers=headers)
            try:
                with urllib.request.urlopen(req, timeout=12) as resp:
                    if resp.status == 200:
                        data = json.loads(resp.read().decode("utf-8", errors="ignore"))
                        if isinstance(data, list):
                            return data
                        logger.warning(f"Unexpected response format for Lever company '{company}': {type(data)}")
                        return None
                    logger.warning(f"Unexpected status {resp.status} for Lever company: {company}")
                    return None
            except urllib.error.HTTPError as e:
                last_error = e
                if e.code == 404 and template == self.BASE_URL:
                    # EU-hosted Lever workspaces return 404 on api.lever.co and serve from api.eu.lever.co.
                    continue
                logger.error(f"Error querying Lever API for '{company}': {e}")
                return None
            except Exception as e:
                logger.error(f"Error querying Lever API for '{company}': {e}")
                return None
        if last_error is not None:
            logger.error(f"Error querying Lever API for '{company}': {last_error}")
        return None

    @staticmethod
    def is_qa_title(title: str) -> bool:
        from linkedin_scraper import LinkedInJobScraper
        return LinkedInJobScraper.is_qa_title(title)

    def search_jobs(
        self,
        companies: Optional[List[str]] = None,
        remote_only: bool = True,
        limit_per_company: int = 30,
        qa_only: bool = True,
    ) -> List[Dict[str, Any]]:
        target_companies = companies or self.companies
        all_jobs = []

        # Fetch all company boards in parallel (I/O-bound fan-out).
        prefetched = parallel_fetch_all(target_companies, self._fetch_company_jobs)

        for company, raw_jobs in prefetched:
            if not raw_jobs:
                continue

            company_jobs_count = 0

            for job in raw_jobs:
                if company_jobs_count >= limit_per_company:
                    break

                title = (job.get("text") or "").strip()
                if qa_only and not self.is_qa_title(title):
                    continue

                parsed = self._parse_single_job(job, company_fallback=company, remote_only=remote_only)
                if parsed:
                    all_jobs.append(parsed)
                    company_jobs_count += 1

        return all_jobs

    def _parse_single_job(
        self, job: Dict[str, Any], company_fallback: str, remote_only: bool = True
    ) -> Optional[Dict[str, Any]]:
        job_id = job.get("id")
        if not job_id:
            return None

        title = (job.get("text") or "").strip()
        company = company_fallback.capitalize()
        categories = job.get("categories") or {}
        loc_name = (categories.get("location") or "").strip()
        all_locations = [
            str(item).strip()
            for item in (categories.get("allLocations") or [])
            if str(item).strip()
        ]
        location_candidates = list(dict.fromkeys(loc for loc in (loc_name, *all_locations) if loc))
        country = (job.get("country") or "").strip().lower()
        workplace_type_raw = (job.get("workplaceType") or "").strip().lower()

        # Geographical location filter (reject US, Latam, APAC, etc. for remote candidate in Ireland)
        from linkedin_scraper import LinkedInJobScraper
        if remote_only:
            has_eligible_scope = any(
                LinkedInJobScraper.has_eligible_remote_scope(loc)
                for loc in location_candidates
            )
            blocked_country_codes = (
                getattr(config, "BLOCKED_DOMESTIC_COUNTRY_CODES", set()) if config else set()
            )
            if not has_eligible_scope and (
                (country and country in blocked_country_codes)
                or any(LinkedInJobScraper.is_location_blocked(loc) for loc in location_candidates)
            ):
                return None

        # Remote / workplace classification
        text_for_remote = f"{title} {loc_name} {workplace_type_raw}".lower()
        is_remote = (
            workplace_type_raw == "remote"
            or "remote" in text_for_remote
            or "home based" in text_for_remote
            or "anywhere" in text_for_remote
            or "wfh" in text_for_remote
            or "distributed" in text_for_remote
        )

        if remote_only and not is_remote:
            return None

        if is_remote:
            workplace_type = "remote"
            location = f"Remote ({loc_name})" if loc_name and "remote" not in loc_name.lower() else (loc_name or "Remote")
        elif workplace_type_raw == "hybrid" or "hybrid" in text_for_remote:
            workplace_type = "hybrid"
            location = loc_name or "Hybrid"
        else:
            workplace_type = "onsite"
            location = loc_name or "On-Site"

        # Content cleaning
        description = job.get("descriptionPlain") or ""
        if not description:
            raw_html = job.get("description") or ""
            clean = html.unescape(re.sub(r"<[^>]+>", " ", raw_html))
            description = re.sub(r"\s+", " ", clean).strip()

        # Reject jobs with domestic US/foreign regional restrictions in description
        if remote_only and LinkedInJobScraper.is_description_blocked(description):
            return None

        # Check for salary mentions in text or description
        salary = ""
        sal_m = re.search(
            r'([$€£]\s*[\d,\.]+\s*(?:k|K)?(?:\s*[-–]\s*[$€£]?\s*[\d,\.]+\s*(?:k|K)?)?(?:/(?:hr|hour|day|year|mo|month|yr))?|\b\d+k\b)',
            title + " " + description[:400],
            re.IGNORECASE,
        )
        if sal_m:
            salary = sal_m.group(1).strip()

        # URL
        url = job.get("hostedUrl") or job.get("applyUrl") or f"https://jobs.lever.co/{company_fallback}/{job_id}"

        # Created date (timestamp in milliseconds)
        created_at_ms = job.get("createdAt")
        posted_date = ""
        if created_at_ms and isinstance(created_at_ms, (int, float)):
            try:
                dt = datetime.datetime.fromtimestamp(created_at_ms / 1000.0, tz=datetime.timezone.utc)
                posted_date = dt.strftime("%Y-%m-%d")
            except Exception:
                posted_date = ""

        return {
            "id": f"lever_{company_fallback}_{job_id}",
            "title": title,
            "company": company,
            "location": location,
            "url": url,
            "posted_date": posted_date,
            "description": description,
            "salary": salary,
            "source": "Lever",
            "workplace_type": workplace_type,
        }
