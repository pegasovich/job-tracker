"""Personio ATS scraper for direct European company career portals.

Queries public Personio XML job feeds:
https://{company}.jobs.personio.de/xml
"""

import html
import logging
import random
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from typing import Any, Dict, List, Optional

try:
    import config
except ImportError:
    config = None

from linkedin_scraper import LinkedInJobScraper
from scraper_utils import USER_AGENTS, is_safe_http_url, parallel_fetch_all, safe_fromstring

logger = logging.getLogger(__name__)


def _strip_html(raw_html: str) -> str:
    if not raw_html:
        return ""
    clean = html.unescape(re.sub(r"<[^>]+>", " ", str(raw_html)))
    return re.sub(r"\s+", " ", clean).strip()


class PersonioJobScraper:
    """Fetch QA/SDET roles from public Personio XML career feeds."""

    BASE_URL = "https://{company}.jobs.personio.de/xml"

    def __init__(self, companies: Optional[List[str]] = None):
        if companies is not None:
            self.companies = companies
        elif config and hasattr(config, "PERSONIO_COMPANIES"):
            self.companies = config.PERSONIO_COMPANIES
        else:
            self.companies = []

    def _fetch_company_xml(self, company: str) -> Optional[str]:
        slug = urllib.parse.quote(company.strip(), safe="-")
        url = self.BASE_URL.format(company=slug)
        headers = {
            "User-Agent": random.choice(USER_AGENTS),
            "Accept": "application/xml,text/xml,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
        }
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=12) as resp:
                if resp.status == 200:
                    return resp.read().decode("utf-8", errors="ignore")
                logger.warning(
                    "Unexpected status %s for Personio company: %s",
                    resp.status,
                    company,
                )
        except Exception as exc:
            logger.error("Error querying Personio XML feed for '%s': %s", company, exc)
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

        prefetched = parallel_fetch_all(target_companies, self._fetch_company_xml)

        for company, xml_text in prefetched:
            if not xml_text:
                continue

            try:
                root = safe_fromstring(xml_text)
            except (ET.ParseError, ValueError) as exc:
                logger.warning("Could not parse Personio XML for '%s': %s", company, exc)
                continue

            positions = root.findall("position")
            if not positions and root.tag == "position":
                positions = [root]

            company_jobs_count = 0
            for pos in positions:
                if company_jobs_count >= limit_per_company:
                    break

                title = (pos.findtext("name") or "").strip()
                if qa_only and not self.is_qa_title(title):
                    continue

                parsed = self._parse_position(
                    pos,
                    company_slug=company,
                    remote_only=remote_only,
                    classifier=classifier,
                )
                if parsed:
                    all_jobs.append(parsed)
                    company_jobs_count += 1

        return all_jobs

    def _parse_position(
        self,
        pos: ET.Element,
        company_slug: str,
        remote_only: bool = True,
        classifier: Optional[LinkedInJobScraper] = None,
    ) -> Optional[Dict[str, Any]]:
        job_id = (pos.findtext("id") or "").strip()
        if not job_id:
            return None

        title = (pos.findtext("name") or "").strip()
        company = (
            (pos.findtext("subcompany") or "").strip()
            or company_slug.replace("-", " ").title()
        )

        office = (pos.findtext("office") or "").strip()
        offices: List[str] = [office] if office else []
        for add_office in pos.findall("additionalOffices/office"):
            text = (add_office.text or "").strip()
            if text and text not in offices:
                offices.append(text)
        raw_loc = ", ".join(offices)

        keywords = (pos.findtext("keywords") or "").strip()
        text_for_remote = f"{title} {raw_loc} {keywords}".lower()
        is_remote = any(
            token in text_for_remote
            for token in ("remote", "home based", "anywhere", "wfh", "distributed")
        )

        if remote_only and not is_remote:
            return None

        if remote_only and offices:
            has_eligible_scope = any(
                LinkedInJobScraper.has_eligible_remote_scope(loc)
                for loc in offices
            )
            if not has_eligible_scope and any(
                LinkedInJobScraper.is_location_blocked(loc) for loc in offices
            ):
                return None

        # Prefer structured jobDescriptions blocks; fall back to jobDescriptionCombined.
        desc_chunks: List[str] = []
        for jd in pos.findall("jobDescriptions/jobDescription"):
            heading = _strip_html(jd.findtext("name") or "")
            value = _strip_html(jd.findtext("value") or "")
            if heading and value:
                desc_chunks.append(f"{heading}: {value}")
            elif value:
                desc_chunks.append(value)
        if desc_chunks:
            description = " ".join(desc_chunks).strip()
        else:
            description = _strip_html(pos.findtext("jobDescriptionCombined") or "")

        if remote_only and LinkedInJobScraper.is_description_blocked(description):
            return None

        active_classifier = classifier if classifier is not None else LinkedInJobScraper(location="Ireland")
        # Join multiple offices with ";" so detect_workplace_type evaluates each office independently
        # (matching LinkedIn's "Home based - Americas; Home based - EMEA" format).
        loc_for_check = "; ".join(offices) if offices else ("Remote" if is_remote else "")
        detected = active_classifier.detect_workplace_type(
            title,
            loc_for_check,
            description,
        )

        if remote_only and detected != "remote":
            return None

        if detected == "remote":
            workplace_type = "remote"
            location = (
                f"Remote ({raw_loc})"
                if raw_loc and "remote" not in raw_loc.lower()
                else (raw_loc or "Remote")
            )
        elif detected == "hybrid":
            workplace_type = "hybrid"
            location = raw_loc or "Hybrid"
        else:
            workplace_type = "onsite"
            location = raw_loc or "On-Site"

        salary = _strip_html(pos.findtext("salaryInformation") or "")
        if not salary:
            sal_m = re.search(
                r'([$€£]\s*[\d,\.]+\s*(?:k|K)?(?:\s*[-–]\s*[$€£]?\s*[\d,\.]+\s*(?:k|K)?)?(?:/(?:hr|hour|day|year|mo|month|yr))?|\b\d+k\b)',
                f"{title} {description[:400]}",
                re.IGNORECASE,
            )
            if sal_m:
                salary = sal_m.group(1).strip()

        raw_url = (pos.findtext("applyUrl") or "").strip()
        fallback_url = f"https://{company_slug}.jobs.personio.de/job/{urllib.parse.quote(job_id)}"
        url = raw_url if is_safe_http_url(raw_url) else fallback_url

        created_at = (pos.findtext("createdAt") or "").strip()
        posted_date = created_at[:10] if len(created_at) >= 10 else ""
        emp_type = " / ".join(
            part
            for part in (
                (pos.findtext("employmentType") or "").strip(),
                (pos.findtext("schedule") or "").strip(),
            )
            if part
        )

        result: Dict[str, Any] = {
            "id": f"personio_{company_slug}_{job_id}",
            "title": title,
            "company": company,
            "location": location,
            "url": url,
            "posted_date": posted_date,
            "description": description,
            "salary": salary,
            "source": "Personio",
            "workplace_type": workplace_type,
        }
        if emp_type:
            result["employment_type"] = emp_type
        return result
