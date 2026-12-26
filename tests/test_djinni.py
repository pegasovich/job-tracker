import json
from unittest.mock import patch
import urllib.error

import pytest

import config
from djinni_scraper import DjinniJobScraper, has_ukrainian_remote_phrase, is_djinni_country_eligible


def _html_with_jsonld(payload) -> str:
    return f'<html><body><script type="application/ld+json">{json.dumps(payload)}</script></body></html>'


class TestDjinniScraper:
    """Tests for Djinni Schema.org JSON-LD scraper and country eligibility."""

    @patch("djinni_scraper.time.sleep", return_value=None)
    def test_search_jobs_parses_jsonld_cleans_html_and_filters_non_qa(self, mock_sleep):
        payload = {
            "@type": "ItemList",
            "itemListElement": [
                {
                    "@type": "JobPosting",
                    "identifier": "860100",
                    "title": "Senior QA Automation Engineer",
                    "hiringOrganization": {"name": "EuroQA"},
                    "url": "https://djinni.co/jobs/860100-senior-qa/",
                    "datePosted": "2026-11-28",
                    "description": "<p>Build Python &amp; Playwright tests. Salary: $5000-$6500.</p>",
                    "jobLocationType": "TELECOMMUTE",
                    "applicantLocationRequirements": [
                        {"address": {"addressRegion": "Europe"}},
                        {"address": {"addressCountry": "IE"}},
                    ],
                },
                {
                    "@type": "JobPosting",
                    "identifier": "860101",
                    "title": "Senior Backend Python Developer",
                    "hiringOrganization": {"name": "DevCorp"},
                    "url": "https://djinni.co/jobs/860101-backend/",
                    "description": "<p>FastAPI microservices</p>",
                    "jobLocationType": "TELECOMMUTE",
                },
                {
                    "@type": "JobPosting",
                    "identifier": "860102",
                    "title": "Manual QA Engineer",
                    "hiringOrganization": {"name": "OfficeSoft"},
                    "url": "https://djinni.co/jobs/860102-manual/",
                    "description": "<p>Hybrid setup working with remote team, 3 days in office.</p>",
                },
            ],
        }
        scraper = DjinniJobScraper()
        with patch.object(scraper, "_make_request", side_effect=[_html_with_jsonld(payload), None]):
            jobs = scraper.search_jobs(keyword="QA Automation", max_pages=2, limit=10)

        assert len(jobs) == 2
        remote_job = jobs[0]
        assert remote_job["id"] == "djinni_860100"
        assert remote_job["company"] == "EuroQA"
        assert "<p>" not in remote_job["description"]
        assert "Python & Playwright" in remote_job["description"]
        assert remote_job["salary"] == "$5000-$6500"
        assert remote_job["workplace_type"] == "remote"
        assert remote_job["applicant_regions"] == ["Europe"]
        assert remote_job["applicant_countries"] == ["IE"]

        # Non-TELECOMMUTE posting mentioning "remote team" + hybrid must NOT be marked remote
        hybrid_job = jobs[1]
        assert hybrid_job["id"] == "djinni_860102"
        assert hybrid_job["workplace_type"] == "hybrid"

    @pytest.mark.parametrize(
        "description,expected",
        [
            ("Турбота про твій комфорт: Віддалена робота або можливість працювати з офісу", "remote"),
            ("Формат роботи: віддалений", "remote"),
            ("Пропонуємо віддалений формат роботи.", "remote"),
            ("Віддалена робота або гібрид", "hybrid"),
            ("Віддалена робота 2 дні на тиждень", "hybrid"),
            ("Частково віддалена робота", "hybrid"),
            ("Не передбачає віддаленої роботи", "hybrid"),
            ("Тестування віддаленого доступу", "hybrid"),
            ("Віддалена робота. Hybrid setup in Kyiv.", "hybrid"),
        ],
    )
    @patch("djinni_scraper.time.sleep", return_value=None)
    def test_ukrainian_remote_wording(self, mock_sleep, description, expected):
        payload = {
            "@type": "JobPosting",
            "identifier": "860245",
            "title": "General QA Engineer",
            "url": "https://djinni.co/jobs/860245-general-qa/",
            "description": description,
        }
        scraper = DjinniJobScraper()
        with patch.object(scraper, "_make_request", side_effect=[_html_with_jsonld(payload), None]):
            jobs = scraper.search_jobs(keyword="QA Manual", max_pages=2, limit=10)
        assert [job["workplace_type"] for job in jobs] == [expected]
        if "Hybrid" not in description:
            assert has_ukrainian_remote_phrase(description) is (expected == "remote")

    def test_make_request_handles_network_error(self):
        scraper = DjinniJobScraper()
        with patch("urllib.request.urlopen", side_effect=urllib.error.URLError("timeout")):
            assert scraper._make_request("https://djinni.co/jobs/") is None

    def test_is_djinni_country_eligible_checks_regions_and_countries(self):
        assert is_djinni_country_eligible({"applicant_countries": [], "applicant_regions": []}) is True
        assert is_djinni_country_eligible({"applicant_countries": ["PL"], "applicant_regions": ["Europe"]}) is True
        assert is_djinni_country_eligible({"applicant_countries": ["IE"], "applicant_regions": []}) is True
        assert is_djinni_country_eligible({"applicant_countries": ["PL", "UA"], "applicant_regions": []}) is False


def test_configured_categories_exist_on_djinni():
    # Djinni answers an unknown category such as the former "QA Manual" with its general job list.
    assert config.DJINNI_KEYWORDS == ["QA Automation", "QA"]
