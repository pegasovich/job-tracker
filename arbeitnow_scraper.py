"""
Arbeitnow API Scraper for European and Remote QA / SDET positions.
Free public REST API providing structured job postings across Europe.
"""

import urllib.request
import urllib.parse
import json
import re
import html
import datetime
import random
import logging
from typing import List, Dict, Optional, Any

from scraper_utils import is_safe_http_url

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

# Common non-English words that indicate the job posting is not in English
# Covers German, French, Spanish, Italian, Dutch, Portuguese, Polish, Czech
NON_ENGLISH_MARKER_WORDS = re.compile(
    r'\b(?:'
    # German
    r'für|und|oder|mit|bei|als|wir|suchen|ihre?|dein[e]?|unser[e]?|aufgaben|anforderungen'
    r'|stellenangebot|qualitätsmanager|entwickler|berufserfahrung|mindestens|arbeiten'
    r'|erfahrung|kenntnisse|verantwortlich|bewerbung|sofort|festanstellung|homeoffice'
    # French
    r'|nous|vous|avec|pour|dans|notre|votre|poste|expérience|recherchons|missions'
    r'|compétences|responsable|développeur|ingénieur'
    # Spanish
    r'|para|como|nuestro|nuestra|experiencia|conocimientos|responsabilidades|buscamos'
    r'|empresa|puesto|requisitos|habilidades'
    # Polish
    r'|praca|doświadczenie|wymagania|obowiązki|stanowisko|szukamy|oferujemy|umiejętności'
    r')\b',
    re.IGNORECASE,
)

# Minimum number of non-English markers to classify text as non-English
NON_ENGLISH_MARKER_THRESHOLD = 3

# Arbeitnow sometimes renders country and security requirements in the visible
# vacancy text rather than in the API card or JobPosting JSON-LD.  These are
# unambiguous UK-only signals for a candidate working from Ireland.
INCOMPATIBLE_UK_PAGE_PATTERNS = (
    r"\b(?:uk|united kingdom)\s+resident(?:s)?\b",
    r"\bright\s+to\s+work\s+in\s+(?:the\s+)?(?:uk|united kingdom)\b",
    r"\b(?:eligible|authori[sz]ed)\s+to\s+work\s+in\s+(?:the\s+)?(?:uk|united kingdom)\b",
    r"\b(?:uk|united kingdom)[-\s]+specific\s+requirements?\b",
    r"\bbpss\s+(?:background\s+)?check\b",
)


def is_non_english_text(title: str, description: str = "") -> bool:
    """Detect if job title + description snippet is NOT in English using common marker words.

    Returns True if the text contains enough non-English marker words to be
    confidently classified as a non-English posting.
    """
    combined = f"{title} {description[:500]}"
    matches = NON_ENGLISH_MARKER_WORDS.findall(combined)
    return len(matches) >= NON_ENGLISH_MARKER_THRESHOLD


class ArbeitnowJobScraper:
    BASE_URL = "https://www.arbeitnow.com/api/job-board-api"
    JOB_PAGE_HOST_RE = re.compile(
        r"^(?:www\.)?arbeitnow\.(?:com|co\.uk|fr|de|nl|es|it|at|ch|be|pl|pt|ie)$",
        re.IGNORECASE,
    )

    def __init__(self):
        self._job_page_cache: Dict[str, Optional[str]] = {}

    def _fetch_page(self, page: int = 1) -> Optional[Dict[str, Any]]:
        url = f"{self.BASE_URL}?page={page}"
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
                logger.warning(f"Unexpected status {resp.status} for Arbeitnow page {page}")
        except Exception as e:
            logger.error(f"Error querying Arbeitnow API (page {page}): {e}")
        return None

    def _fetch_job_page(self, url: str) -> Optional[str]:
        """Fetch one public Arbeitnow vacancy page for structured metadata."""
        if not is_safe_http_url(url):
            logger.warning("Skipping unsafe Arbeitnow job URL")
            return None
        host = (urllib.parse.urlsplit(url).hostname or "").lower().rstrip(".")
        if not self.JOB_PAGE_HOST_RE.fullmatch(host):
            logger.warning("Skipping non-Arbeitnow job URL (host=%s)", host or "<empty>")
            return None
        if url in self._job_page_cache:
            return self._job_page_cache[url]

        headers = {
            "User-Agent": random.choice(USER_AGENTS),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "none",
            "Upgrade-Insecure-Requests": "1",
        }
        req = urllib.request.Request(url, headers=headers)
        page_html: Optional[str] = None
        try:
            with urllib.request.urlopen(req, timeout=12) as resp:
                if resp.status == 200:
                    page_html = resp.read().decode("utf-8", errors="ignore")
                else:
                    logger.warning("Unexpected status %s for Arbeitnow job page", resp.status)
        except Exception as exc:
            logger.warning("Error querying Arbeitnow job page: %s", exc)

        self._job_page_cache[url] = page_html
        return page_html

    @staticmethod
    def _iter_job_postings(value: Any):
        """Yield JobPosting objects from JSON-LD objects, arrays, or @graph nodes."""
        if isinstance(value, list):
            for item in value:
                yield from ArbeitnowJobScraper._iter_job_postings(item)
            return
        if not isinstance(value, dict):
            return

        job_type = value.get("@type")
        if job_type == "JobPosting" or (
            isinstance(job_type, list) and "JobPosting" in job_type
        ):
            yield value

        for nested in value.values():
            if isinstance(nested, (dict, list)):
                yield from ArbeitnowJobScraper._iter_job_postings(nested)

    @staticmethod
    def _location_requirement_names(value: Any) -> List[str]:
        """Flatten applicantLocationRequirements into human-readable names."""
        names: List[str] = []
        if isinstance(value, str):
            if value.strip():
                names.append(value.strip())
        elif isinstance(value, list):
            for item in value:
                names.extend(ArbeitnowJobScraper._location_requirement_names(item))
        elif isinstance(value, dict):
            name = value.get("name")
            if isinstance(name, str) and name.strip():
                names.append(name.strip())
            else:
                # Be tolerant of schema.org variants such as addressCountry.
                for key in ("addressCountry", "addressLocality", "addressRegion"):
                    nested = value.get(key)
                    if isinstance(nested, str) and nested.strip():
                        names.append(nested.strip())
                    elif isinstance(nested, (dict, list)):
                        names.extend(ArbeitnowJobScraper._location_requirement_names(nested))
        return names

    @classmethod
    def _extract_applicant_location_requirements(cls, page_html: str) -> List[str]:
        """Read applicantLocationRequirements from JobPosting JSON-LD."""
        script_pattern = re.compile(
            r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
            re.IGNORECASE | re.DOTALL,
        )
        for script in script_pattern.findall(page_html or ""):
            try:
                data = json.loads(html.unescape(script).strip())
            except (TypeError, ValueError):
                continue
            for posting in cls._iter_job_postings(data):
                requirements = posting.get("applicantLocationRequirements")
                names = cls._location_requirement_names(requirements)
                if names:
                    return names
        return []

    @staticmethod
    def _extract_visible_page_text(page_html: str) -> str:
        """Extract rendered page text without script/style metadata."""
        visible = re.sub(
            r"<(?:script|style|noscript)\b[^>]*>.*?</(?:script|style|noscript)>\s*",
            " ",
            page_html or "",
            flags=re.IGNORECASE | re.DOTALL,
        )
        visible = re.sub(r"<[^>]+>", " ", visible)
        return re.sub(r"\s+", " ", html.unescape(visible)).strip()

    @staticmethod
    def _has_incompatible_uk_page_requirement(page_text: str) -> bool:
        return any(
            re.search(pattern, page_text or "", re.IGNORECASE)
            for pattern in INCOMPATIBLE_UK_PAGE_PATTERNS
        )

    @staticmethod
    def _is_generic_remote_location(location: str) -> bool:
        """Return True for remote labels that contain no geographic scope."""
        remaining = re.sub(
            r'\b(?:remote|home\s*office|home\s*based|homeoffice|hybrid|'
            r'work\s+from\s+home|work\s+from\s+anywhere|job)\b',
            " ",
            location or "",
            flags=re.IGNORECASE,
        )
        remaining = re.sub(r"[\s()/|,;–—-]+", " ", remaining).strip()
        return not remaining

    def search_jobs(
        self,
        remote_only: bool = True,
        max_pages: int = 2,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        jobs = []
        seen_slugs = set()

        for page in range(1, max_pages + 1):
            data = self._fetch_page(page=page)
            if not data:
                break

            items = data.get("data", [])
            if not items:
                break

            for item in items:
                slug = item.get("slug")
                if not slug or slug in seen_slugs:
                    continue
                seen_slugs.add(slug)

                parsed_job = self._parse_single_item(item, remote_only=remote_only)
                if parsed_job:
                    jobs.append(parsed_job)

                if len(jobs) >= limit:
                    break

            if len(jobs) >= limit:
                break

        return jobs

    def _parse_single_item(self, item: Dict[str, Any], remote_only: bool = True) -> Optional[Dict[str, Any]]:
        slug = item.get("slug", "")
        title = (item.get("title") or "").strip()
        company = (item.get("company_name") or "Unknown Company").strip()
        raw_loc = (item.get("location") or "").strip()
        is_remote = item.get("remote") is True or "remote" in raw_loc.lower() or "homeoffice" in raw_loc.lower()

        if remote_only and not is_remote:
            return None

        # Geographical location filter (reject US, Latam, APAC, etc. for remote candidate in Ireland)
        from linkedin_scraper import LinkedInJobScraper
        if remote_only and LinkedInJobScraper.is_location_blocked(raw_loc):
            return None

        # Reject remote roles restricted to a list of specific foreign countries
        # without Ireland or a broad scope (Europe, EU, Worldwide …).
        # E.g. "Austria, Germany, Spain, Italy, Hungary, Portugal, Croatia" lists
        # eligible countries explicitly and Ireland is not among them.
        # A single city/country (e.g. "Berlin") is NOT blocked — it is likely just
        # the company HQ, not a country-restriction list.
        if remote_only and is_remote and raw_loc:
            loc_parts = [p.strip() for p in re.split(r'[,;/–—-]+', raw_loc) if p.strip()]
            # Strip filler tokens that are not country names
            geo_parts = [
                p for p in loc_parts
                if p.lower() not in ("remote", "homeoffice", "home office", "hybrid")
            ]
            if len(geo_parts) >= 2 and not LinkedInJobScraper.has_eligible_remote_scope(raw_loc):
                logger.debug(
                    f"Skipping Arbeitnow job without Ireland-eligible scope: "
                    f"'{title}' @ {company} [{raw_loc}]"
                )
                return None

        # Description cleaning and local filters run before any HTML page fetch
        # so irrelevant, non-English, or geo-blocked cards never hit the site.
        raw_desc = item.get("description", "")
        clean_desc = html.unescape(re.sub(r"<[^>]+>", " ", raw_desc))
        clean_desc = re.sub(r"\s+", " ", clean_desc).strip()

        # Reject jobs with domestic US/foreign regional restrictions in description
        if remote_only and LinkedInJobScraper.is_description_blocked(clean_desc):
            return None

        # Non-English language detection: skip postings written in German, French, etc.
        if is_non_english_text(title, clean_desc):
            logger.debug(f"Skipping Arbeitnow non-English posting: '{title}' @ {company}")
            return None
        if config and config.has_non_allowed_language_requirement(f"{title} {clean_desc}"):
            logger.debug(f"Skipping Arbeitnow posting with non-English requirement: '{title}' @ {company}")
            return None

        # Arbeitnow's API can label a UK-only posting simply as "Remote/Home Based"
        # or "Remote job".  Inspect the public page only for QA-eligible cards
        # whose API location has no geographic information, avoiding unnecessary
        # HTML requests for unrelated professions.
        if remote_only and is_remote and self._is_generic_remote_location(raw_loc):
            if (
                LinkedInJobScraper.is_non_software_healthcare_role(title, clean_desc)
                or LinkedInJobScraper.is_non_software_quality_evaluation_role(title, clean_desc)
                or (config and config.is_quality_role_outside_software(title, clean_desc))
                or not LinkedInJobScraper.is_qa_title(title)
            ):
                return None

            job_url = item.get("url") or f"https://www.arbeitnow.com/jobs/companies/{slug}"
            page_html = self._fetch_job_page(job_url)
            if not page_html:
                # Do not fail open on an ambiguous remote card: retry it on a
                # later run instead of delivering a potentially country-locked job.
                logger.debug(
                    "Skipping Arbeitnow job because its detail page was unavailable: "
                    "'%s' @ %s",
                    title,
                    company,
                )
                return None

            applicant_scope = self._extract_applicant_location_requirements(page_html or "")
            if applicant_scope:
                scope_text = " | ".join(applicant_scope)
                if LinkedInJobScraper.is_location_blocked(scope_text):
                    logger.debug(
                        "Skipping Arbeitnow job restricted to an incompatible applicant scope: "
                        "'%s' @ %s [%s]",
                        title,
                        company,
                        scope_text,
                    )
                    return None

            page_text = self._extract_visible_page_text(page_html)
            if self._has_incompatible_uk_page_requirement(page_text):
                logger.debug(
                    "Skipping Arbeitnow job with incompatible UK page requirement: "
                    "'%s' @ %s",
                    title,
                    company,
                )
                return None

        workplace_type = "remote" if is_remote else "onsite"
        location_label = f"Remote ({raw_loc})" if is_remote and raw_loc else ("Remote" if is_remote else raw_loc)

        # Date formatting
        ts = item.get("created_at")
        posted_date = ""
        if ts and isinstance(ts, (int, float)):
            try:
                posted_date = datetime.datetime.fromtimestamp(ts, datetime.timezone.utc).strftime("%Y-%m-%d")
            except Exception:
                pass

        # Tags and snippet
        tags = item.get("tags") or []
        snippet_parts = []
        if tags:
            snippet_parts.append(f"Теги: {', '.join(tags[:6])}")
        if clean_desc:
            snippet_parts.append(clean_desc[:2000])
        description = " | ".join(snippet_parts) if snippet_parts else "Arbeitnow job posting"

        # Check for salary mentions in description or title
        salary = ""
        sal_m = re.search(r'([€$£][\d,\s–-]+\b|\b\d+k\b)', title + " " + clean_desc[:300])
        if sal_m:
            salary = sal_m.group(1).strip()

        return {
            "id": f"arbeitnow_{slug}",
            "title": title,
            "company": company,
            "location": location_label,
            "url": item.get("url") or f"https://www.arbeitnow.com/jobs/companies/{slug}",
            "posted_date": posted_date,
            "description": description,
            "salary": salary,
            "source": "Arbeitnow",
            "workplace_type": workplace_type,
        }
