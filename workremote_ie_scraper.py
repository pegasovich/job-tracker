"""Public WorkRemote.ie scraper (Ireland-eligible fully remote QA/SDET roles).

Respects robots.txt: reads only public HTML category pages (never /j/, /data/, /api/).
"""

from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser
import logging
import re
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Optional

import config
from linkedin_scraper import LinkedInJobScraper
from scraper_utils import is_safe_http_url

logger = logging.getLogger(__name__)


class _WorkRemoteCardParser(HTMLParser):
    """Extract job cards from WorkRemote.ie public category listing HTML."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.cards: List[Dict[str, Any]] = []
        self._current: Optional[Dict[str, Any]] = None
        self._card_depth = 0
        self._in_title_link = False
        self._in_company = False
        self._in_meta = False
        self._in_why = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, Optional[str]]]) -> None:
        attr_map = dict(attrs)
        cls = attr_map.get("class") or ""
        if self._current is None:
            job_id = attr_map.get("data-job")
            if job_id:
                self._current = {
                    "job_id": job_id.strip(),
                    "verdict": (attr_map.get("data-verdict") or "").strip().lower(),
                    "href": "",
                    "title": [],
                    "company": [],
                    "meta": [],
                    "why": [],
                }
                self._card_depth = 1
            return

        self._card_depth += 1
        if tag == "a" and not self._current["href"]:
            href = (attr_map.get("href") or "").strip()
            path = urllib.parse.urlsplit(href).path
            if path.startswith("/jobs/"):
                self._current["href"] = href
                self._in_title_link = True
        elif tag == "div" and re.search(r"\bco\b", cls):
            self._in_company = True
        elif tag == "div" and re.search(r"\bmeta\b", cls):
            self._in_meta = True
        elif tag == "div" and re.search(r"\bwhy\b", cls):
            self._in_why = True

    def handle_endtag(self, tag: str) -> None:
        if self._current is None:
            return
        if tag == "a" and self._in_title_link:
            self._in_title_link = False
        elif tag == "div":
            if self._in_company:
                self._in_company = False
            if self._in_meta:
                self._in_meta = False
            if self._in_why:
                self._in_why = False
        self._card_depth -= 1
        if self._card_depth <= 0:
            if self._current["href"]:
                self.cards.append(self._current)
            self._current = None
            self._card_depth = 0
            self._in_title_link = False
            self._in_company = False
            self._in_meta = False
            self._in_why = False

    def handle_data(self, data: str) -> None:
        if self._current is None or not data.strip():
            return
        chunk = " ".join(data.split())
        if self._in_title_link:
            self._current["title"].append(chunk)
        elif self._in_company:
            self._current["company"].append(chunk)
        elif self._in_meta:
            self._current["meta"].append(chunk)
        elif self._in_why:
            self._current["why"].append(chunk)


class WorkRemoteIEScraper:
    """Poll public WorkRemote.ie remote-software/AI category pages (strictly remote-only)."""

    BASE_URL = "https://workremote.ie"
    CATEGORY_URLS = (
        "https://workremote.ie/remote-software-jobs-ireland/",
        "https://workremote.ie/remote-ai-jobs-ireland/",
    )
    ALLOWED_HOSTS = {"workremote.ie", "www.workremote.ie"}
    USER_AGENT = (
        "QA-SDET-Job-Tracker/1.0 "
        "(+https://github.com/pegasovich/job-tracker; personal job search)"
    )

    def _fetch(self, url: str) -> str:
        if not is_safe_http_url(url):
            return ""
        request = urllib.request.Request(
            url,
            headers={"User-Agent": self.USER_AGENT, "Accept": "text/html"},
        )
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                return response.read().decode("utf-8", errors="replace")
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            logger.error("WorkRemote.ie listing request failed (%s): %s", url, exc)
            return ""

    @staticmethod
    def _parse_relative_date(meta_text: str, now: Optional[datetime] = None) -> str:
        text = (meta_text or "").lower()
        ref = now or datetime.now(timezone.utc)
        if "today" in text or "just posted" in text:
            return ref.strftime("%Y-%m-%d")
        if "yesterday" in text:
            return (ref - timedelta(days=1)).strftime("%Y-%m-%d")
        days_m = re.search(r"\b(\d+)\s+days?\s+ago\b", text)
        if days_m:
            return (ref - timedelta(days=int(days_m.group(1)))).strftime("%Y-%m-%d")
        return ""

    @classmethod
    def parse_jobs(
        cls,
        page_html: str,
        limit: int = 50,
        *,
        now: Optional[datetime] = None,
    ) -> List[Dict[str, Any]]:
        if limit <= 0 or not page_html:
            return []
        parser = _WorkRemoteCardParser()
        try:
            parser.feed(page_html)
            parser.close()
        except (ValueError, AssertionError) as exc:
            logger.warning("Could not parse WorkRemote.ie listing: %s", exc)
            return []

        found: Dict[str, Dict[str, Any]] = {}
        for card in parser.cards:
            if card["verdict"] and card["verdict"] != "eligible":
                continue

            title = " ".join(card["title"]).strip()
            if not title or not LinkedInJobScraper.is_qa_title(title):
                continue
            if LinkedInJobScraper.is_non_software_healthcare_role(title, ""):
                continue
            if LinkedInJobScraper.is_non_software_quality_evaluation_role(title, ""):
                continue
            if getattr(config, "EXCLUDE_POLISH_DOMESTIC_ROLES", True) and config.is_polish_domestic_title(title):
                continue
            if config.has_non_allowed_language_requirement(title):
                continue

            why_text = " ".join(card["why"]).strip()
            meta_text = " ".join(card["meta"]).strip()
            combined = f"{title} {why_text} {meta_text}"
            if re.search(r"\b(?:hybrid|on[\s-]*site|onsite)\b", combined, re.IGNORECASE):
                continue
            if LinkedInJobScraper.is_description_blocked(why_text):
                continue

            href = card["href"]
            parsed_href = urllib.parse.urlsplit(href)
            if parsed_href.hostname and parsed_href.hostname.lower() not in cls.ALLOWED_HOSTS:
                continue
            url = urllib.parse.urljoin(cls.BASE_URL, href)
            if not is_safe_http_url(url):
                continue

            job_id = card["job_id"] or urllib.parse.urlsplit(url).path.rstrip("/").rsplit("/", 1)[-1]
            if not job_id or job_id in found:
                continue

            company = " ".join(card["company"]).strip() or "Unknown Company"
            desc = why_text or "Listed on WorkRemote.ie as Open to Ireland (fully remote)."

            found[job_id] = {
                "id": f"workremote_ie_{job_id}",
                "title": title,
                "company": company,
                "location": "Remote (Ireland eligible; WorkRemote.ie)",
                "url": url,
                "posted_date": cls._parse_relative_date(meta_text, now=now),
                "description": desc,
                "source": "WorkRemote.ie",
                "workplace_type": "remote",
            }
            if len(found) >= limit:
                break
        return list(found.values())

    def search_jobs(self, limit: int = 50) -> List[Dict[str, Any]]:
        if limit <= 0:
            return []
        found: Dict[str, Dict[str, Any]] = {}
        for url in self.CATEGORY_URLS:
            for job in self.parse_jobs(self._fetch(url), limit=limit - len(found)):
                found.setdefault(job["id"], job)
                if len(found) >= limit:
                    return list(found.values())
        return list(found.values())
