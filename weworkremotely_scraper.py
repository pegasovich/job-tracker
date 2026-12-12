"""
WeWorkRemotely (WWR) RSS Scraper for Remote QA / SDET positions.
Parses official WWR RSS feeds for curated 100% remote tech jobs.
"""

import urllib.request
import urllib.parse
import re
import html
import random
import logging
from typing import List, Dict, Optional, Any

from scraper_utils import is_safe_http_url, safe_fromstring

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

DEFAULT_FEEDS = [
    "https://weworkremotely.com/remote-jobs.rss",
    "https://weworkremotely.com/categories/remote-programming-jobs.rss",
    "https://weworkremotely.com/categories/remote-devops-sysadmin-jobs.rss",
]

_WWR_DETAIL_HOSTS = {"weworkremotely.com", "www.weworkremotely.com"}
_OFFICIAL_SCOPE_HOSTS = {
    "boards.greenhouse.io",
    "job-boards.greenhouse.io",
    "jobs.lever.co",
    "jobs.ashbyhq.com",
    "apply.workable.com",
    "jobs.smartrecruiters.com",
}
_US_SCOPE_LABEL = r"(?:u\.?\s*s\.?\s*a?\.?|united\s+states(?:\s+of\s+america)?)"
_US_ONLY_SCOPE_PATTERNS = (
    rf"\bremote\s*[-–—:]\s*{_US_SCOPE_LABEL}\b",
    r"\b(?:ca|california)\s*[-–—:,]\s*remote\b",
    r"\bremote\s*[-–—:,]\s*(?:ca|california)\b",
    rf"\b(?:remote|work|working)\s+(?:only\s+)?(?:in|from|within)\s+(?:the\s+)?{_US_SCOPE_LABEL}\b",
    rf"\b{_US_SCOPE_LABEL}\s+only\b",
    rf"\b(?:must|need|required)\s+(?:be\s+)?(?:authorized|eligible)\s+to\s+work\s+in\s+(?:the\s+)?{_US_SCOPE_LABEL}\b",
    rf"\b{_US_SCOPE_LABEL}\s+work\s+authorization\b",
)


class WeWorkRemotelyJobScraper:
    def __init__(self, feeds: Optional[List[str]] = None):
        self.feeds = feeds or DEFAULT_FEEDS
        self._scope_cache: Dict[str, str] = {}
        self._application_url_cache: Dict[str, str] = {}

    @staticmethod
    def _html_to_text(raw_html: str) -> str:
        text = html.unescape(re.sub(r"<[^>]+>", " ", raw_html or ""))
        return re.sub(r"\s+", " ", text).strip()

    @staticmethod
    def has_us_only_scope(text: str) -> bool:
        """Return True for explicit US-only remote/work authorization wording."""
        return any(re.search(pattern, text or "", re.IGNORECASE) for pattern in _US_ONLY_SCOPE_PATTERNS)

    @staticmethod
    def _allowed_detail_host(url: str, allowed_hosts: set[str]) -> bool:
        if not is_safe_http_url(url):
            return False
        host = (urllib.parse.urlsplit(url).hostname or "").lower().rstrip(".")
        return host in allowed_hosts

    def _fetch_scope_page(self, url: str, allowed_hosts: set[str]) -> Optional[str]:
        if not self._allowed_detail_host(url, allowed_hosts):
            return None

        headers = {
            "User-Agent": random.choice(USER_AGENTS),
            "Accept": "text/html,application/xhtml+xml,text/plain;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
        }
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=10) as resp:
                if getattr(resp, "status", 200) != 200:
                    return None
                return resp.read(1_000_000).decode("utf-8", errors="ignore")
        except Exception as exc:
            logger.debug("Could not verify WWR scope for %s: %s", url, exc)
            return None

    @staticmethod
    def _extract_official_scope_links(raw_html: str, source_url: str) -> List[str]:
        links: List[str] = []
        for href in re.findall(r'''href\s*=\s*["']([^"']+)["']''', raw_html or "", re.IGNORECASE):
            link = urllib.parse.urljoin(source_url, html.unescape(href).strip())
            if not is_safe_http_url(link):
                continue
            host = (urllib.parse.urlsplit(link).hostname or "").lower().rstrip(".")
            if host in _OFFICIAL_SCOPE_HOSTS and link not in links:
                links.append(link)
            if len(links) >= 3:
                break
        return links

    def verify_remote_scope(self, job: Dict[str, Any]) -> str:
        """Verify broad WWR scopes against the listing and linked official ATS page."""
        location = str(job.get("location", ""))
        country = str(job.get("country", "")).strip()
        if country or not re.search(r"\b(?:worldwide|anywhere|global|europe|emea|eu)\b", location, re.IGNORECASE):
            return ""

        url = str(job.get("url", "")).strip()
        if not self._allowed_detail_host(url, _WWR_DETAIL_HOSTS):
            return ""
        if url in self._scope_cache:
            if self._application_url_cache.get(url):
                job["application_url"] = self._application_url_cache[url]
            return self._scope_cache[url]

        listing_html = self._fetch_scope_page(url, _WWR_DETAIL_HOSTS)
        if not listing_html:
            self._scope_cache[url] = ""
            return ""

        listing_text = self._html_to_text(listing_html)
        if self.has_us_only_scope(f"{location} {job.get('description', '')} {listing_text}"):
            reason = "WWR listing confirms a US-only remote scope"
            self._scope_cache[url] = reason
            return reason

        for official_url in self._extract_official_scope_links(listing_html, url):
            official_html = self._fetch_scope_page(official_url, _OFFICIAL_SCOPE_HOSTS)
            if official_html and not self._application_url_cache.get(url):
                self._application_url_cache[url] = official_url
                job["application_url"] = official_url
            official_text = self._html_to_text(official_html or "")
            if self.has_us_only_scope(official_text):
                reason = "official job page confirms a US-only remote scope"
                self._scope_cache[url] = reason
                self._application_url_cache[url] = official_url
                return reason

        self._scope_cache[url] = ""
        self._application_url_cache.setdefault(url, "")
        return ""

    def _fetch_feed(self, url: str) -> Optional[str]:
        headers = {
            "User-Agent": random.choice(USER_AGENTS),
            "Accept": "application/rss+xml, application/xml, text/xml, */*",
            "Accept-Language": "en-US,en;q=0.9",
        }
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                if resp.status == 200:
                    return resp.read().decode("utf-8", errors="ignore")
                logger.warning(f"Unexpected status {resp.status} for WWR feed: {url}")
        except Exception as e:
            logger.error(f"Error fetching WWR feed {url}: {e}")
        return None

    @staticmethod
    def is_qa_title(title: str) -> bool:
        from linkedin_scraper import LinkedInJobScraper
        return LinkedInJobScraper.is_qa_title(title)

    def search_jobs(
        self,
        remote_only: bool = True,
        limit: int = 50,
        qa_only: bool = True,
    ) -> List[Dict[str, Any]]:
        seen_urls = set()
        all_jobs = []

        for feed_url in self.feeds:
            if len(all_jobs) >= limit:
                break

            xml_content = self._fetch_feed(feed_url)
            if not xml_content:
                continue

            parsed_items = self.parse_feed(xml_content, limit=limit - len(all_jobs), qa_only=qa_only)
            for job in parsed_items:
                if job["url"] not in seen_urls:
                    seen_urls.add(job["url"])
                    all_jobs.append(job)
                    if len(all_jobs) >= limit:
                        break

        return all_jobs

    def parse_feed(self, xml_content: str, limit: int = 50, qa_only: bool = True) -> List[Dict[str, Any]]:
        jobs = []
        try:
            root = safe_fromstring(xml_content)
        except Exception as e:
            logger.error(f"Failed to parse WWR RSS XML: {e}")
            return []

        channel = root.find("channel")
        if channel is None:
            return []

        for item in channel.findall("item"):
            if len(jobs) >= limit:
                break

            raw_title = item.findtext("title", "").strip()
            link = item.findtext("link", "").strip()
            guid = item.findtext("guid", "").strip() or link
            pub_date = item.findtext("pubDate", "").strip()
            raw_desc = item.findtext("description", "").strip()
            region = item.findtext("region", "").strip()
            country = item.findtext("country", "").strip()
            state = item.findtext("state", "").strip()

            if not raw_title or not link:
                continue

            # WWR titles are usually "Company Name: Job Title"
            if ":" in raw_title:
                parts = raw_title.split(":", 1)
                company = parts[0].strip()
                title = parts[1].strip()
            else:
                company = "Unknown Company"
                title = raw_title

            if qa_only and not self.is_qa_title(title):
                continue

            # Clean HTML description
            clean_desc = html.unescape(re.sub(r"<[^>]+>", " ", raw_desc))
            clean_desc = re.sub(r"\s+", " ", clean_desc).strip()

            # Regional stop patterns check (Americas/LATAM/Asia-only restrictions)
            if config and hasattr(config, "LINKEDIN_DESCRIPTION_STOP_PATTERNS"):
                text_to_check = f"{title} {clean_desc}".lower()
                is_blocked = any(re.search(pat, text_to_check, re.IGNORECASE) for pat in config.LINKEDIN_DESCRIPTION_STOP_PATTERNS)
                if is_blocked:
                    continue

            # Check for salary mentions
            salary = ""
            sal_m = re.search(
                r'([$€£]\s*[\d,\.]+\s*(?:k|K)?(?:\s*[-–]\s*[$€£]?\s*[\d,\.]+\s*(?:k|K)?)?(?:/(?:hr|hour|day|year|mo|month|yr))?|\b\d+k\b)',
                raw_title + " " + clean_desc[:400],
                re.IGNORECASE,
            )
            if sal_m:
                salary = sal_m.group(1).strip()

            # Slug or ID from GUID/link
            slug = guid.rstrip("/").split("/")[-1]
            job_id = f"wwr_{slug}" if slug else f"wwr_{abs(hash(link))}"

            # WWR provides the employer's remote region and optional country/state
            # separately. Keep all of them so country restrictions are not hidden by
            # a broad region such as "Anywhere in the World".
            location_scope = " | ".join(part for part in (region, country, state) if part)
            location = f"Remote ({location_scope})" if location_scope else "Remote (scope not stated)"

            jobs.append({
                "id": job_id,
                "title": title,
                "company": company,
                "location": location,
                "country": country,
                "url": link,
                "posted_date": pub_date[:16] if pub_date else "",
                "description": clean_desc,
                "salary": salary,
                "source": "WeWorkRemotely",
                "workplace_type": "remote" if location_scope else "unclear",
            })

        return jobs
