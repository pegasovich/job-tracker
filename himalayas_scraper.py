"""
Himalayas API Scraper for Global and European Remote QA / SDET Positions.
Directly queries official Himalayas Jobs API (https://himalayas.app/jobs/api)
with structured location and timezone restriction validation.
"""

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

logger = logging.getLogger(__name__)

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:133.0) Gecko/20100101 Firefox/133.0",
]

IRELAND_ELIGIBLE_LOCATION_SCOPES = {
    "ireland", "republic of ireland",
    "europe", "pan-european", "european union", "eu", "emea",
    "worldwide", "anywhere", "global",
}

HIMALAYAS_LOCATION_FIELD_NAMES = (
    "locationRestrictions",
    "location_restrictions",
    "candidateLocationRequirements",
    "candidate_location_requirements",
    "applicantLocationRequirements",
    "applicant_location_requirements",
    "countryRestrictions",
    "country_restrictions",
    "countries",
    "locations",
    "locationRequirement",
    "location_requirement",
    "locationRequirements",
    "location_requirements",
    "location",
)

HIMALAYAS_LOCATION_ALIASES = {
    "ie": "ireland",
    "irl": "ireland",
    "gb": "united kingdom",
    "uk": "united kingdom",
    "gbr": "united kingdom",
    "us": "united states",
    "usa": "united states",
    "br": "brazil",
    "bra": "brazil",
    "ca": "canada",
    "can": "canada",
}


def _normalise_himalayas_location_values(value: Any) -> List[str]:
    """Flatten Himalayas location values from strings, ISO codes, or objects."""
    if value is None:
        return []

    if isinstance(value, dict):
        preferred_keys = (
            "name", "label", "displayName", "display_name", "country",
            "countryName", "country_name", "countryCode", "country_code",
            "code", "slug", "value", "location",
        )
        nested_values = [value[key] for key in preferred_keys if key in value]
        if not nested_values:
            nested_values = [nested for nested in value.values() if isinstance(nested, (str, list, tuple, set, dict))]
        values: List[str] = []
        for nested in nested_values:
            values.extend(_normalise_himalayas_location_values(nested))
        return values

    if isinstance(value, (list, tuple, set)):
        values: List[str] = []
        for item in value:
            values.extend(_normalise_himalayas_location_values(item))
        return values

    text = str(value).strip().lower()
    if not text:
        return []

    parts = re.split(r"\s*[,;/|]\s*|\s+or\s+", text)
    normalised: List[str] = []
    for part in parts:
        token = re.sub(r"\s+", " ", part).strip(" [](){}")
        token = re.sub(r"^(?:remote|home[ -]+based)\s*[-:]?\s*", "", token)
        token = token.strip(" [](){}")
        token = re.sub(r"\s+only$", "", token).strip()
        if token and token not in {"remote", "work from home", "home based", "home-based"}:
            normalised.append(HIMALAYAS_LOCATION_ALIASES.get(token, token))
    return normalised


def _job_location_restrictions(job: Dict[str, Any]) -> Any:
    """Return the first populated location restriction field exposed by Himalayas."""
    for field_name in HIMALAYAS_LOCATION_FIELD_NAMES:
        value = job.get(field_name)
        if value not in (None, "", [], {}, ()):
            return value
    return []


def is_himalayas_location_eligible(
    loc_restrictions: Any,
    tz_restrictions: Optional[List[float]] = None,
    allowed_timezones: Optional[List[float]] = None,
) -> bool:
    """
    Check whether Himalayas explicitly allows a candidate in Ireland or a broad
    region that includes Ireland.
    - Empty loc_restrictions indicates open worldwide.
    - A country-specific restriction must name Ireland; another country such as
      the UK or Netherlands does not make the role Ireland-eligible.
    - Broad scopes such as Europe, EMEA, or Worldwide are accepted.
    - If tz_restrictions is specified, it must overlap with Irish / EMEA timezones (-2 to +4).
    """
    # 1. Location restrictions check
    if loc_restrictions:
        locs_lower = set(_normalise_himalayas_location_values(loc_restrictions))
        has_allowed = bool(locs_lower.intersection(IRELAND_ELIGIBLE_LOCATION_SCOPES))
        if not has_allowed:
            return False

    # 2. Timezone restrictions check (Ireland is UTC 0 in winter, UTC +1 in summer)
    if tz_restrictions:
        target_tz_range = allowed_timezones if allowed_timezones is not None else [-2, -1, 0, 1, 2, 3, 4]
        has_tz_overlap = any(tz in target_tz_range for tz in tz_restrictions)
        if not has_tz_overlap:
            return False

    return True


class HimalayasJobScraper:
    BASE_URL = "https://himalayas.app/jobs/api"

    def __init__(self, max_pages: int = 5, limit_per_page: int = 20):
        self.max_pages = max_pages
        self.limit_per_page = limit_per_page

    def _fetch_page(self, offset: int = 0) -> Optional[Dict[str, Any]]:
        url = f"{self.BASE_URL}?offset={offset}&limit={self.limit_per_page}"
        headers = {
            "User-Agent": random.choice(USER_AGENTS),
            "Accept": "application/json",
            "Accept-Language": "en-US,en;q=0.9",
        }
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=12) as resp:
                if resp.status == 200:
                    return json.loads(resp.read().decode("utf-8", errors="ignore"))
                logger.warning(f"Unexpected status {resp.status} for Himalayas API")
        except Exception as e:
            logger.error(f"Error querying Himalayas API at offset {offset}: {e}")
        return None

    def _fetch_job_detail(self, url: str) -> Optional[str]:
        """Fetch a Himalayas detail page used to verify ambiguous API geography."""
        parsed_url = urllib.parse.urlparse(url or "")
        if parsed_url.scheme != "https" or parsed_url.netloc.lower() not in {"himalayas.app", "www.himalayas.app"}:
            return None

        headers = {
            "User-Agent": random.choice(USER_AGENTS),
            "Accept": "text/html,application/xhtml+xml",
            "Accept-Language": "en-US,en;q=0.9",
        }
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=12) as resp:
                if resp.status == 200:
                    return resp.read().decode("utf-8", errors="ignore")
                logger.warning("Unexpected status %s for Himalayas detail page", resp.status)
        except Exception as exc:
            logger.warning("Error querying Himalayas detail page: %s", exc)
        return None

    @staticmethod
    def _detail_location_is_eligible(raw_html: str) -> bool:
        """Read the authoritative location-requirements block from a detail page."""
        if not raw_html:
            return False

        without_code = re.sub(r"(?is)<(script|style|noscript).*?</\1>", " ", raw_html)
        visible_text = html.unescape(re.sub(r"<[^>]+>", " ", without_code))
        visible_text = re.sub(r"\s+", " ", visible_text).strip()

        # The country badge is rendered near the top of the page, before the
        # full metadata block.  Keep this bounded so similar-job cards later
        # on the page cannot contaminate the current job's decision.
        header_text = visible_text[:3500]
        if re.search(r"\b(?:brazil|brasil)\s+only\b", header_text, re.IGNORECASE):
            return False

        location_match = re.search(
            r"\blocation\s+requirements\b(.*?)(?:\bhiring\s+timezones?\b|\bjob\s+categories\b|\bskills\b|\babout\s+the\s+job\b|$)",
            visible_text,
            re.IGNORECASE,
        )
        if not location_match:
            # A page without a location section is treated as open by the
            # source, but any explicit domestic badge above still wins.
            return True

        location_section = location_match.group(1)
        if re.search(
            r"\b(?:ireland|republic\s+of\s+ireland|europe|european\s+union|eu|emea|worldwide|anywhere|global|all\s+locations?)\b",
            location_section,
            re.IGNORECASE,
        ):
            return True

        # Himalayas phrases this block as e.g. "working rights in one of
        # these countries ... Brazil".  If a location section exists but does
        # not name Ireland or a broad scope, fail closed instead of treating
        # the API's generic remote label as worldwide.
        return False

    def _verify_detail_location(self, url: str) -> bool:
        raw_html = self._fetch_job_detail(url)
        if raw_html is None:
            logger.info("[Himalayas] Defer ambiguous job: detail page unavailable (%s)", url)
            return False
        return self._detail_location_is_eligible(raw_html)

    @staticmethod
    def is_qa_title(title: str) -> bool:
        from linkedin_scraper import LinkedInJobScraper
        return LinkedInJobScraper.is_qa_title(title)

    def search_jobs(
        self,
        max_pages: Optional[int] = None,
        remote_only: bool = True,
        qa_only: bool = True,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        pages_to_crawl = max_pages or getattr(config, "HIMALAYAS_MAX_PAGES", self.max_pages) if config else self.max_pages
        allowed_tz = getattr(config, "HIMALAYAS_ALLOWED_TIMEZONES", [-2, -1, 0, 1, 2, 3, 4]) if config else [-2, -1, 0, 1, 2, 3, 4]
        all_jobs = []

        for page in range(pages_to_crawl):
            if len(all_jobs) >= limit:
                break

            offset = page * self.limit_per_page
            data = self._fetch_page(offset=offset)
            if not data:
                break

            raw_jobs = data.get("jobs", [])
            if not raw_jobs:
                break

            for job in raw_jobs:
                if len(all_jobs) >= limit:
                    break

                title = (job.get("title") or "").strip()
                if qa_only and not self.is_qa_title(title):
                    continue

                parsed = self._parse_single_job(
                    job,
                    allowed_timezones=allowed_tz,
                    verify_detail_location=True,
                )
                if parsed:
                    all_jobs.append(parsed)

        return all_jobs

    def _parse_single_job(
        self,
        job: Dict[str, Any],
        allowed_timezones: Optional[List[float]] = None,
        verify_detail_location: bool = False,
    ) -> Optional[Dict[str, Any]]:
        guid = job.get("guid") or str(job.get("id") or "")
        if not guid:
            return None

        title = (job.get("title") or "").strip()
        company = (job.get("companyName") or "Unknown Company").strip()
        loc_restrictions = _job_location_restrictions(job)
        normalised_locations = _normalise_himalayas_location_values(loc_restrictions)
        tz_restrictions = job.get("timezoneRestrictions") or []

        # 1. Geographic and timezone eligibility for Ireland
        if not is_himalayas_location_eligible(loc_restrictions, tz_restrictions, allowed_timezones):
            return None

        canonical_url = f"https://himalayas.app/companies/{job.get('companySlug') or 'company'}/jobs/{guid}"
        url = job.get("applicationLink") or canonical_url
        parsed_url = urllib.parse.urlparse(url)
        detail_url = url
        if parsed_url.scheme != "https" or parsed_url.netloc.lower() not in {"himalayas.app", "www.himalayas.app"}:
            detail_url = canonical_url

        # The API sometimes labels a domestic job as generic remote and leaves
        # its location restrictions empty.  Verify those ambiguous cards on
        # the public detail page before they enter the common delivery path.
        if verify_detail_location and not normalised_locations and not self._verify_detail_location(detail_url):
            return None

        # 2. Check description stop patterns
        raw_desc = job.get("description") or job.get("excerpt") or ""
        clean_desc = html.unescape(re.sub(r"<[^>]+>", " ", raw_desc))
        clean_desc = re.sub(r"\s+", " ", clean_desc).strip()

        from linkedin_scraper import LinkedInJobScraper
        if LinkedInJobScraper.is_description_blocked(clean_desc):
            return None

        # Format location label
        if not normalised_locations:
            location_label = "Remote (Worldwide)"
        elif "ireland" in normalised_locations:
            location_label = "Remote (Ireland)"
        else:
            loc_summary = ", ".join(normalised_locations[:3])
            location_label = f"Remote ({loc_summary})"

        # Format salary if structured or from text
        salary = ""
        min_sal = job.get("minSalary")
        max_sal = job.get("maxSalary")
        curr = job.get("currency") or "$"
        period = job.get("salaryPeriod") or "year"

        if min_sal and max_sal:
            salary = f"{curr}{min_sal:,.0f} - {curr}{max_sal:,.0f} / {period}"
        elif min_sal:
            salary = f"{curr}{min_sal:,.0f} / {period}"
        else:
            sal_m = re.search(r'([$€£][\d,\s–-]+\b|\b\d+k\b)', title + " " + clean_desc[:400])
            if sal_m:
                salary = sal_m.group(1).strip()

        # Date formatting
        pub_date = job.get("pubDate")
        posted_date = ""
        if pub_date:
            try:
                # Handles ISO or RFC formats e.g. 2026-11-20T...
                posted_date = pub_date[:10]
            except Exception:
                posted_date = ""

        return {
            "id": f"himalayas_{guid}",
            "title": title,
            "company": company,
            "location": location_label,
            "url": url,
            "posted_date": posted_date,
            "description": clean_desc,
            "salary": salary,
            "source": "Himalayas",
            "workplace_type": "remote",
        }
