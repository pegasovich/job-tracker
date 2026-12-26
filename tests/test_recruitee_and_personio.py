"""Unit tests for Recruitee and Personio direct ATS scrapers."""

import io
import json
import logging
import urllib.error
from unittest.mock import MagicMock, patch

from personio_scraper import PersonioJobScraper
from recruitee_scraper import RecruiteeJobScraper, _format_structured_salary


def _make_url_response(body: str, status: int = 200):
    resp = MagicMock()
    resp.status = status
    resp.read.return_value = body.encode("utf-8")
    resp.__enter__.return_value = resp
    resp.__exit__.return_value = False
    return resp


SAMPLE_RECRUITEE_PAYLOAD = {
    "offers": [
        {
            "id": 101,
            "status": "published",
            "title": "Senior QA Automation Engineer",
            "company_name": "EuroTech Cloud",
            "location": "Remote, Europe",
            "country_code": "NL",
            "remote": True,
            "hybrid": False,
            "careers_url": "https://eurotech.recruitee.com/o/senior-qa-automation",
            "published_at": "2026-12-20 09:00:00 UTC",
            "employment_type_code": "fulltime_permanent",
            "salary": {"min": "65000.00", "max": "80000.00", "currency": "EUR", "period": "year"},
            "description": "<p>Build Playwright tests for our SaaS API.</p>",
            "requirements": "<ul><li>Python and pytest experience</li></ul>",
        },
        {
            "id": 102,
            "status": "published",
            "title": "QA Engineer",
            "company_name": "EuroTech Cloud",
            "location": "Amsterdam, Netherlands",
            "country_code": "NL",
            "remote": True,
            "hybrid": True,
            "careers_url": "https://eurotech.recruitee.com/o/qa-hybrid",
            "description": "Hybrid role in Amsterdam.",
        },
        {
            "id": 103,
            "status": "published",
            "title": "SDET",
            "company_name": "EuroTech Cloud",
            "location": "Remote, US",
            "country_code": "US",
            "remote": True,
            "hybrid": False,
            "careers_url": "https://eurotech.recruitee.com/o/sdet-us",
            "description": "US remote only.",
        },
        {
            "id": 104,
            "status": "draft",
            "title": "QA Lead",
            "company_name": "EuroTech Cloud",
            "location": "Remote, Europe",
            "remote": True,
            "hybrid": False,
            "description": "Unpublished draft.",
        },
        {
            "id": 105,
            "status": "published",
            "title": "Backend Developer",
            "company_name": "EuroTech Cloud",
            "location": "Remote, Europe",
            "remote": True,
            "hybrid": False,
            "description": "Not a QA role.",
        },
        {
            "id": 106,
            "status": "published",
            "title": "Software Tester",
            "company_name": "EuroTech Cloud",
            "location": "Remote, Worldwide",
            "remote": True,
            "hybrid": False,
            "careers_url": "javascript:alert(1)",
            "description": "Fully remote software testing role. Compensation: €55k.",
        },
    ]
}

SAMPLE_PERSONIO_XML = """<?xml version="1.0" encoding="UTF-8"?>
<workzag-jobs>
  <position>
    <id>501</id>
    <subcompany>Acme EU Tech</subcompany>
    <office>Remote - Europe</office>
    <additionalOffices><office>Dublin</office></additionalOffices>
    <name>Senior SDET (Remote)</name>
    <jobDescriptions>
      <jobDescription>
        <name>Responsibilities</name>
        <value>&lt;p&gt;Automate REST API and UI testing with Playwright.&lt;/p&gt;</value>
      </jobDescription>
      <jobDescription>
        <name>Requirements</name>
        <value>&lt;p&gt;Python, SQL, and CI/CD pipelines.&lt;/p&gt;</value>
      </jobDescription>
    </jobDescriptions>
    <employmentType>permanent</employmentType>
    <schedule>full-time</schedule>
    <keywords>remote,qa,sdet</keywords>
    <createdAt>2026-12-19T10:15:00+00:00</createdAt>
    <salaryInformation>EUR 70,000 - 85,000</salaryInformation>
    <applyUrl>https://acme-eu.jobs.personio.de/job/501</applyUrl>
  </position>
  <position>
    <id>502</id>
    <subcompany>Acme EU Tech</subcompany>
    <office>Munich</office>
    <name>QA Engineer (m/f/d)</name>
    <jobDescriptionCombined>&lt;p&gt;On-site in Munich office.&lt;/p&gt;</jobDescriptionCombined>
    <applyUrl>https://acme-eu.jobs.personio.de/job/502</applyUrl>
  </position>
  <position>
    <id>503</id>
    <subcompany>Acme EU Tech</subcompany>
    <office>Remote</office>
    <name>QA Engineer</name>
    <jobDescriptionCombined>&lt;p&gt;Must be based in Germany.&lt;/p&gt;</jobDescriptionCombined>
    <applyUrl>https://acme-eu.jobs.personio.de/job/503</applyUrl>
  </position>
  <position>
    <id>504</id>
    <subcompany>Acme EU Tech</subcompany>
    <office>Remote - Worldwide</office>
    <name>Test Automation Engineer</name>
    <jobDescriptionCombined>&lt;p&gt;Fully remote automation testing role.&lt;/p&gt;</jobDescriptionCombined>
    <applyUrl>javascript:alert(1)</applyUrl>
  </position>
</workzag-jobs>
"""


class TestRecruiteeScraper:
    def test_format_structured_salary(self):
        assert _format_structured_salary({"min": "40000.00", "max": "50000.00", "currency": "eur", "period": "year"}) == "EUR 40,000–50,000/year"
        assert _format_structured_salary({"min": "60000", "max": "60000", "currency": "USD", "period": "year"}) == "USD 60,000/year"
        assert _format_structured_salary({"min": "", "max": "0", "currency": "EUR"}) == ""
        assert _format_structured_salary(None) == ""

    def test_search_jobs_filters_hybrid_draft_us_and_sanitizes_urls(self):
        scraper = RecruiteeJobScraper(companies=["eurotech"])
        with patch.object(scraper, "_fetch_company_jobs", return_value=SAMPLE_RECRUITEE_PAYLOAD):
            jobs = scraper.search_jobs(remote_only=True, qa_only=True)

        assert [j["id"] for j in jobs] == ["recruitee_eurotech_101", "recruitee_eurotech_106"]
        first, second = jobs
        assert first["company"] == "EuroTech Cloud"
        assert first["salary"] == "EUR 65,000–80,000/year"
        assert first["employment_type"] == "Fulltime permanent"
        assert first["posted_date"] == "2026-12-20"
        assert "Playwright" in first["description"]
        assert "pytest" in first["description"]
        assert first["source"] == "Recruitee"
        assert first["workplace_type"] == "remote"
        # Unsafe javascript: URL falls back to public board URL.
        assert second["url"] == "https://eurotech.recruitee.com/"
        assert second["salary"] == "€55k"

    def test_fetch_handles_http_error_and_unexpected_shape(self, caplog):
        scraper = RecruiteeJobScraper(companies=["bad"])
        with caplog.at_level(logging.WARNING, logger="recruitee_scraper"):
            with patch("urllib.request.urlopen", side_effect=urllib.error.URLError("timeout")):
                assert scraper._fetch_company_jobs("bad") is None
            with patch("urllib.request.urlopen", return_value=_make_url_response(json.dumps({"wrong": []}))):
                assert scraper._fetch_company_jobs("bad") is None
        assert any("Error querying Recruitee API" in r.message for r in caplog.records)
        assert any("Unexpected response format" in r.message for r in caplog.records)


class TestPersonioScraper:
    def test_search_jobs_parses_xml_and_filters_onsite_and_geo_locked(self):
        scraper = PersonioJobScraper(companies=["acme-eu"])
        with patch.object(scraper, "_fetch_company_xml", return_value=SAMPLE_PERSONIO_XML):
            jobs = scraper.search_jobs(remote_only=True, qa_only=True)

        assert [j["id"] for j in jobs] == ["personio_acme-eu_501", "personio_acme-eu_504"]
        first, second = jobs
        assert first["company"] == "Acme EU Tech"
        assert first["location"] == "Remote - Europe, Dublin"
        assert first["salary"] == "EUR 70,000 - 85,000"
        assert first["employment_type"] == "permanent / full-time"
        assert first["posted_date"] == "2026-12-19"
        assert "Responsibilities:" in first["description"]
        assert "Playwright" in first["description"]
        assert first["source"] == "Personio"
        assert first["workplace_type"] == "remote"
        assert second["url"] == "https://acme-eu.jobs.personio.de/job/504"

    def test_rejects_xxe_doctype_and_logs_warning(self, caplog):
        xxe_xml = '<!DOCTYPE foo [<!ENTITY xxe SYSTEM "file:///etc/passwd">]><workzag-jobs/>'
        scraper = PersonioJobScraper(companies=["evil"])
        with caplog.at_level(logging.WARNING, logger="personio_scraper"):
            with patch.object(scraper, "_fetch_company_xml", return_value=xxe_xml):
                assert scraper.search_jobs(remote_only=True, qa_only=True) == []
        assert any("Could not parse Personio XML" in r.message for r in caplog.records)

    def test_fetch_handles_network_error(self, caplog):
        scraper = PersonioJobScraper(companies=["down"])
        with caplog.at_level(logging.ERROR, logger="personio_scraper"):
            with patch("urllib.request.urlopen", side_effect=urllib.error.URLError("refused")):
                assert scraper._fetch_company_xml("down") is None
        assert any("Error querying Personio XML feed" in r.message for r in caplog.records)
