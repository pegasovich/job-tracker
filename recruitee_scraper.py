"""Recruitee ATS scraper for direct tech company career portals.

Queries public Recruitee Offers JSON endpoints:
https://{company}.recruitee.com/api/offers/
"""

import html
import json
import logging
import random
import re
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Optional

try:
    import config
except ImportError:
    config = None

from linkedin_scraper import LinkedInJobScraper
from scraper_utils import USER_AGENTS, is_safe_http_url, parallel_fetch_all

logger = logging.getLogger(__name__)


def _format_structured_salary(salary_obj: Any) -> str:
    """Format Recruitee's structured salary dict into a concise string."""
    if not isinstance(salary_obj, dict):
        return ""
    currency = str(salary_obj.get("currency") or "").strip().upper()
    period = str(salary_obj.get("period") or "").strip().lower()

    def _clean_num(raw: Any) -> str:
        text = str(raw or "").strip()
        if not text:
            return ""
        try:
            num = float(text.replace(",", ""))
        except ValueError:
            return text
        if num <= 0:
            return ""
        if num.is_integer():
            return f"{int(num):,}"
        return f"{num:,.2f}"

    low = _clean_num(salary_obj.get("min"))
    high = _clean_num(salary_obj.get("max"))
    if not low and not high:
        return ""
    span = f"{low}–{high}" if low and high and low != high else (low or high)
    prefix = f"{currency} " if currency else ""
    suffix = f"/{period}" if period else ""
    return f"{prefix}{span}{suffix}".strip()


def _format_employment_type(code: Any) -> str:
    raw = str(code or "").strip()
    if not raw:
        return ""
    return raw.replace("_", " ").replace("-", " ").strip().capitalize()


def _strip_html(raw_html: str) -> str:
    if not raw_html:
        return ""
    clean = html.unescape(re.sub(r"<[^>]+>", " ", str(raw_html)))
    return re.sub(r"\s+", " ", clean).strip()


class RecruiteeJobScraper:
    """Fetch QA/SDET roles from public Recruitee company offer feeds."""

    BASE_URL = "https://{company}.recruitee.com/api/offers/"

    def __init__(self, companies: Optional[List[str]] = None):
        if companies is not None:
            self.companies = companies
        elif config and hasattr(config, "RECRUITEE_COMPANIES"):
            self.companies = config.RECRUITEE_COMPANIES
        else:
            self.companies = []

    def _fetch_company_jobs(self, company: str) -> Optional[Dict[str, Any]]:
        slug = urllib.parse.quote(company.strip(), safe="-")
        url = self.BASE_URL.format(company=slug)
        headers = {
            "User-Agent": random.choice(USER_AGENTS),
            "Accept": "application/json",
            "Accept-Language": "en-US,en;q=0.9",
        }
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=12) as resp:
                if resp.status == 200:
                    data = json.loads(resp.read().decode("utf-8", errors="ignore"))
                    if isinstance(data, dict) and isinstance(data.get("offers"), list):
                        return data
                    logger.warning(
                        "Unexpected response format for Recruitee company '%s': %s",
                        company,
                        type(data).__name__,
                    )
                else:
                    logger.warning(
                        "Unexpected status %s for Recruitee company: %s",
                        resp.status,
                        company,
                    )
        except Exception as exc:
            logger.error("Error querying Recruitee API for '%s': %s", company, exc)
        return None

    @staticmethod
    def is_qa_title(title: str) -> bool:
        return LinkedInJobScraper.is_qa_title(title)

    def search_jobs(
        self,
        companies: Optional[List[str]] = None,
        remote_only: bool = True,
        limit_per_company: int = 30,
        qa_only: bool = True,
    ) -> List[Dict[str, Any]]:
        target_companies = companies if companies is not None else self.companies
        all_jobs: List[Dict[str, Any]] = []
        classifier = LinkedInJobScraper(location="Ireland")

        prefetched = parallel_fetch_all(target_companies, self._fetch_company_jobs)

        for company, payload in prefetched:
            if not payload:
                continue

            offers = payload.get("offers") or []
            company_jobs_count = 0

            for offer in offers:
                if company_jobs_count >= limit_per_company:
                    break
                if not isinstance(offer, dict):
                    continue
                status = str(offer.get("status") or "").strip().lower()
                if status and status != "published":
                    continue

                title = str(offer.get("title") or "").strip()
                if qa_only and not self.is_qa_title(title):
                    continue

                parsed = self._parse_single_job(
                    offer,
                    company_slug=company,
                    remote_only=remote_only,
                    classifier=classifier,
                )
                if parsed:
                    all_jobs.append(parsed)
                    company_jobs_count += 1

        return all_jobs

    def _parse_single_job(
        self,
        offer: Dict[str, Any],
        company_slug: str,
        remote_only: bool = True,
        classifier: Optional[LinkedInJobScraper] = None,
    ) -> Optional[Dict[str, Any]]:
        job_id = str(offer.get("id") or offer.get("guid") or "").strip()
        if not job_id:
            return None

        title = str(offer.get("title") or "").strip()
        company = (
            str(offer.get("company_name") or "").strip()
            or company_slug.replace("-", " ").title()
        )

        primary_loc = str(offer.get("location") or "").strip()
        if not primary_loc:
            city = str(offer.get("city") or "").strip()
            country = str(offer.get("country") or "").strip()
            primary_loc = ", ".join(p for p in (city, country) if p)

        extra_locs: List[str] = []
        raw_locations = offer.get("locations")
        if isinstance(raw_locations, list):
            for entry in raw_locations:
                if not isinstance(entry, dict):
                    continue
                loc_str = str(entry.get("name") or "").strip()
                if not loc_str:
                    c_name = str(entry.get("city") or "").strip()
                    co_name = str(entry.get("country") or "").strip()
                    loc_str = ", ".join(p for p in (c_name, co_name) if p)
                if loc_str and loc_str not in extra_locs:
                    extra_locs.append(loc_str)

        location_candidates = list(
            dict.fromkeys(loc for loc in (primary_loc, *extra_locs) if loc)
        )
        country_code = str(offer.get("country_code") or "").strip().lower()
        is_remote_flag = offer.get("remote") is True
        is_hybrid_flag = offer.get("hybrid") is True

        tags_raw = offer.get("tags") or []
        tags_text = " ".join(str(t) for t in tags_raw if t) if isinstance(tags_raw, list) else ""
        text_for_remote = f"{title} {' '.join(location_candidates)} {tags_text}".lower()
        is_remote = is_remote_flag or any(
            token in text_for_remote
            for token in ("remote", "home based", "anywhere", "wfh", "distributed")
        )

        if remote_only:
            if is_hybrid_flag or not is_remote:
                return None

            has_eligible_scope = any(
                LinkedInJobScraper.has_eligible_remote_scope(loc)
                for loc in location_candidates
            )
            blocked_codes = (
                getattr(config, "BLOCKED_DOMESTIC_COUNTRY_CODES", set()) if config else set()
            )
            if not has_eligible_scope:
                if country_code and country_code in blocked_codes:
                    return None
                if any(LinkedInJobScraper.is_location_blocked(loc) for loc in location_candidates):
                    return None

        desc_parts = [
            _strip_html(offer.get("description") or ""),
            _strip_html(offer.get("requirements") or ""),
        ]
        description = " ".join(part for part in desc_parts if part).strip()

        if remote_only and LinkedInJobScraper.is_description_blocked(description):
            return None

        active_classifier = classifier if classifier is not None else LinkedInJobScraper(location="Ireland")
        title_hint = f"{title} (Remote)" if is_remote and "remote" not in title.lower() else title
        loc_for_check = primary_loc or (" / ".join(extra_locs)) or ("Remote" if is_remote else "")
        detected = active_classifier.detect_workplace_type(title_hint, loc_for_check, description)

        if remote_only and detected != "remote":
            return None

        if is_remote and (not remote_only or detected == "remote"):
            workplace_type = detected if detected in ("remote", "hybrid", "onsite") else "remote"
            location = (
                f"Remote ({loc_for_check})"
                if loc_for_check and "remote" not in loc_for_check.lower()
                else (loc_for_check or "Remote")
            )
        elif is_hybrid_flag or detected == "hybrid":
            workplace_type = "hybrid"
            location = loc_for_check or "Hybrid"
        else:
            workplace_type = "onsite"
            location = loc_for_check or "On-Site"

        salary = _format_structured_salary(offer.get("salary"))
        if not salary:
            sal_m = re.search(
                r'([$€£]\s*[\d,\.]+\s*(?:k|K)?(?:\s*[-–]\s*[$€£]?\s*[\d,\.]+\s*(?:k|K)?)?(?:/(?:hr|hour|day|year|mo|month|yr))?|\b\d+k\b)',
                f"{title} {description[:400]}",
                re.IGNORECASE,
            )
            if sal_m:
                salary = sal_m.group(1).strip()

        raw_url = str(
            offer.get("careers_url") or offer.get("careers_apply_url") or ""
        ).strip()
        fallback_url = f"https://{company_slug}.recruitee.com/"
        url = raw_url if is_safe_http_url(raw_url) else fallback_url

        published_at = str(offer.get("published_at") or offer.get("created_at") or "").strip()
        posted_date = published_at[:10] if len(published_at) >= 10 else ""
        emp_type = _format_employment_type(offer.get("employment_type_code"))

        result: Dict[str, Any] = {
            "id": f"recruitee_{company_slug}_{job_id}",
            "title": title,
            "company": company,
            "location": location,
            "url": url,
            "posted_date": posted_date,
            "description": description,
            "salary": salary,
            "source": "Recruitee",
            "workplace_type": workplace_type,
        }
        if emp_type:
            result["employment_type"] = emp_type
        return result
