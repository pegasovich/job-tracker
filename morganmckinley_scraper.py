"""Public Morgan McKinley Ireland technology listings scraper (strictly remote-only).

Scans the public technology discipline pages, then fetches Schema.org JobPosting JSON-LD
only for QA/SDET titles so hybrid and on-site roles are rejected reliably.
"""

import html as html_lib
from html.parser import HTMLParser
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


class _MorganMcKinleyCardParser(HTMLParser):
    """Extract job-card paths, titles, location, contract type, and salary."""

    JOB_PATH_RE = re.compile(r"^/ie/jobs/[^/?#]+/[^/?#]+/(\d+)/?$")

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.cards: List[Dict[str, Any]] = []
        self._current: Optional[Dict[str, Any]] = None
        self._depth = 0
        self._in_title = False
        self._in_location = False
        self._in_type = False
        self._in_salary = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, Optional[str]]]) -> None:
        attr_map = dict(attrs)
        cls = attr_map.get("class") or ""
        if self._current is None:
            data_page = (attr_map.get("data-page") or "").strip()
            match = self.JOB_PATH_RE.match(data_page)
            if match:
                self._current = {
                    "job_id": match.group(1),
                    "path": data_page,
                    "title": [],
                    "location": [],
                    "contract_type": [],
                    "salary": [],
                }
                self._depth = 1
            return

        self._depth += 1
        if tag == "h3":
            self._in_title = True
        elif tag == "span" and "lj-location" in cls:
            self._in_location = True
        elif tag == "span" and "jc-type" in cls:
            self._in_type = True
        elif tag == "span" and "jc-salary" in cls:
            self._in_salary = True

    def handle_endtag(self, tag: str) -> None:
        if self._current is None:
            return
        if tag == "h3" and self._in_title:
            self._in_title = False
        elif tag == "span":
            self._in_location = False
            self._in_type = False
            self._in_salary = False
        self._depth -= 1
        if self._depth <= 0:
            self.cards.append(self._current)
            self._current = None
            self._depth = 0
            self._in_title = False
            self._in_location = False
            self._in_type = False
            self._in_salary = False

    def handle_data(self, data: str) -> None:
        if self._current is None or not data.strip():
            return
        chunk = " ".join(data.split())
        if self._in_title:
            self._current["title"].append(chunk)
        elif self._in_location:
            self._current["location"].append(chunk)
        elif self._in_type:
            self._current["contract_type"].append(chunk)
        elif self._in_salary:
            self._current["salary"].append(chunk)


class MorganMcKinleyJobScraper:
    """Fetch Morgan McKinley Ireland technology roles and keep only confirmed remote QA/SDET."""

    BASE_URL = "https://www.morganmckinley.com"
    TECH_JOBS_URL = "https://www.morganmckinley.com/ie/jobs/discipline/technology-jobs"
    ALLOWED_HOSTS = {"morganmckinley.com", "www.morganmckinley.com"}
    MAX_PAGES = 4
    USER_AGENT = (
        "QA-SDET-Job-Tracker/1.0 "
        "(+https://github.com/pegasovich/job-tracker; personal job search)"
    )

    def _fetch(self, url: str) -> str:
        if not is_safe_http_url(url):
            return ""
        host = (urllib.parse.urlsplit(url).hostname or "").lower().rstrip(".")
        if host not in self.ALLOWED_HOSTS:
            return ""
        request = urllib.request.Request(
            url,
            headers={"User-Agent": self.USER_AGENT, "Accept": "text/html"},
        )
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                return response.read().decode("utf-8", errors="replace")
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            logger.error("Morgan McKinley request failed (%s): %s", url, exc)
            return ""

    @staticmethod
    def _extract_job_posting_ld(page_html: str) -> Optional[Dict[str, Any]]:
        for block in re.findall(
            r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
            page_html or "",
            re.IGNORECASE | re.DOTALL,
        ):
            try:
                data = json.loads(html_lib.unescape(block).strip())
            except (TypeError, ValueError):
                continue
            items = data if isinstance(data, list) else [data]
            for item in items:
                if isinstance(item, dict) and item.get("@type") == "JobPosting":
                    return item
        return None

    @staticmethod
    def _is_confirmed_remote(ld_data: Dict[str, Any], clean_desc: str) -> bool:
        """Accept only explicitly remote listings; reject hybrid, on-site, or ambiguous roles."""
        if str(ld_data.get("jobLocationType") or "").upper() == "TELECOMMUTE":
            if re.search(r"\b(?:hybrid|on[\s-]*site|onsite)\b", clean_desc, re.IGNORECASE):
                return False
            return True

        model_m = re.search(r"working\s+model\s*:\s*([^\n.|;]{1,80})", clean_desc, re.IGNORECASE)
        if model_m:
            model_val = model_m.group(1)
            if re.search(r"\b(?:hybrid|on[\s-]*site|onsite)\b", model_val, re.IGNORECASE):
                return False
            if re.search(r"\b(?:fully\s+)?remote\b", model_val, re.IGNORECASE):
                return True
            return False

        if re.search(r"\b(?:hybrid|on[\s-]*site|onsite)\b", clean_desc, re.IGNORECASE):
            return False
        if re.search(r"\b(?:100%\s*remote|fully\s+remote|remote\s+(?:only|role|position|across\s+ireland|in\s+ireland))\b", clean_desc, re.IGNORECASE):
            return True
        return False

    @classmethod
    def parse_listing_cards(cls, page_html: str) -> List[Dict[str, str]]:
        parser = _MorganMcKinleyCardParser()
        try:
            parser.feed(page_html or "")
            parser.close()
        except (ValueError, AssertionError) as exc:
            logger.warning("Could not parse Morgan McKinley listing: %s", exc)
            return []

        results: List[Dict[str, str]] = []
        seen_ids = set()
        for card in parser.cards:
            job_id = card["job_id"]
            if job_id in seen_ids:
                continue
            seen_ids.add(job_id)
            title = " ".join(card["title"]).strip()
            if not title:
                continue
            url = urllib.parse.urljoin(cls.BASE_URL, card["path"])
            if not is_safe_http_url(url):
                continue
            results.append(
                {
                    "job_id": job_id,
                    "title": title,
                    "location": " ".join(card["location"]).strip() or "Ireland",
                    "contract_type": " ".join(card["contract_type"]).strip() or "Not specified",
                    "salary": " ".join(card["salary"]).strip(),
                    "url": url,
                }
            )
        return results

    def _build_remote_job(self, card: Dict[str, str]) -> Optional[Dict[str, Any]]:
        title = card["title"]
        if not LinkedInJobScraper.is_qa_title(title):
            return None
        if LinkedInJobScraper.is_non_software_healthcare_role(title, ""):
            return None
        if LinkedInJobScraper.is_non_software_quality_evaluation_role(title, ""):
            return None
        if getattr(config, "EXCLUDE_POLISH_DOMESTIC_ROLES", True) and config.is_polish_domestic_title(title):
            return None
        if config.has_non_allowed_language_requirement(title):
            return None

        detail_html = self._fetch(card["url"])
        if not detail_html:
            return None
        ld_data = self._extract_job_posting_ld(detail_html)
        if not ld_data:
            return None

        clean_desc = clean_html(str(ld_data.get("description") or ""))
        if not self._is_confirmed_remote(ld_data, clean_desc):
            return None
        if LinkedInJobScraper.is_description_blocked(clean_desc):
            return None
        if config.has_non_allowed_language_requirement(f"{title} {clean_desc}"):
            return None

        raw_salary = card["salary"]
        salary = "" if raw_salary.lower() == "competitive" else raw_salary
        posted_date = str(ld_data.get("datePosted") or "").strip()[:10]
        location_label = f"Remote (Ireland — {card['location']})" if card["location"] else "Remote (Ireland)"

        return {
            "id": f"morganmckinley_{card['job_id']}",
            "title": title,
            "company": "Morgan McKinley",
            "location": location_label,
            "url": card["url"],
            "posted_date": posted_date,
            "description": clean_desc[:2000],
            "salary": salary,
            "employment_type": card["contract_type"],
            "source": "Morgan McKinley",
            "workplace_type": "remote",
        }

    def search_jobs(self, limit: int = 30) -> List[Dict[str, Any]]:
        if limit <= 0:
            return []
        found: Dict[str, Dict[str, Any]] = {}
        seen_card_ids = set()

        for page_num in range(1, self.MAX_PAGES + 1):
            url = self.TECH_JOBS_URL if page_num == 1 else f"{self.TECH_JOBS_URL}?page={page_num}"
            page_html = self._fetch(url)
            if not page_html:
                break
            cards = self.parse_listing_cards(page_html)
            if not cards:
                break
            new_cards = [c for c in cards if c["job_id"] not in seen_card_ids]
            if not new_cards:
                break
            for card in new_cards:
                seen_card_ids.add(card["job_id"])
                job = self._build_remote_job(card)
                if job and job["id"] not in found:
                    found[job["id"]] = job
                    if len(found) >= limit:
                        return list(found.values())
        return list(found.values())
