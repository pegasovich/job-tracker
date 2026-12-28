from datetime import datetime, timezone
from io import BytesIO
import json
from unittest.mock import patch

from jobgether_scraper import JobgetherJobScraper
from telegram_notifier import _resolve_source_presentation


def _job(**overrides):
    row = {
        "id": "6b1fc57601fb81cd015c5e8e",
        "title": "Senior QA Automation Engineer",
        "company": "Acme QA",
        "url": "https://jobgether.com/offer/6b1fc57601fb81cd015c5e8e-senior-qa-automation-engineer",
        "location": "Europe, European Union, EMEA, Ireland",
        "remote": "Full Remote",
        "contractType": "Full time",
        "experience": "Senior (5-10 years)",
        "salaryRange": "70000-90000 EUR",
        "jobFunctions": ["QA Automation Engineer"],
        "postedAt": "2026-12-10T10:00:00.000Z",
    }
    row.update(overrides)
    return row


class TestJobgetherJobScraper:
    def test_parse_jobs_keeps_fresh_eligible_qa_and_filters_noise(self):
        now = datetime(2026, 12, 14, 12, 0, tzinfo=timezone.utc)
        rows = [
            _job(),
            _job(
                id="sdet1",
                title="Software Development Engineer in Test (SDET)",
                location="European Union",
                salaryRange="",
            ),
            _job(
                id="nonqa",
                title="Senior Backend Engineer",
            ),
            _job(
                id="spanish",
                title="Analista Funcional QA / Tester Automatizador",
                location="Anywhere",
            ),
            _job(
                id="german",
                title="Werkstudent QA Automation (m/w/d)",
                location="Anywhere",
            ),
            _job(
                id="hybrid1",
                title="QA Engineer",
                remote="Hybrid",
            ),
            _job(
                id="usonly",
                title="QA Automation Engineer",
                location="United States",
            ),
            _job(
                id="ukonly",
                title="QA Automation Engineer",
                location="United Kingdom",
            ),
            _job(
                id="stale",
                title="Principal SDET",
                postedAt="2026-11-15T10:00:00.000Z",
            ),
            _job(
                id="badurl",
                title="QA Engineer",
                url="javascript:alert(1)",
            ),
            _job(
                id="healthcare",
                title="RN Clinical Quality Assurance Reviewer",
            ),
        ]

        jobs, saw_stale = JobgetherJobScraper.parse_jobs(
            rows, limit=10, max_age_days=14, now=now
        )

        assert saw_stale is True
        assert [job["id"] for job in jobs] == [
            "jobgether_6b1fc57601fb81cd015c5e8e",
            "jobgether_sdet1",
        ]
        assert jobs[0]["source"] == "Jobgether"
        assert jobs[0]["workplace_type"] == "remote"
        assert jobs[0]["salary"] == "70000-90000 EUR"
        assert jobs[0]["employment_type"] == "Full time"
        assert jobs[0]["description"] == ""

    def test_search_jobs_stops_pagination_when_stale_or_no_more_pages(self):
        now = datetime(2026, 12, 14, 12, 0, tzinfo=timezone.utc)
        page_1 = {
            "jobs": [_job(id="fresh1", postedAt="2026-12-12T00:00:00.000Z")],
            "pagination": {"page": 1, "limit": 25, "hasMore": True},
        }
        page_2 = {
            "jobs": [
                _job(id="fresh2", postedAt="2026-12-11T00:00:00.000Z"),
                _job(id="old1", postedAt="2026-11-01T00:00:00.000Z"),
            ],
            "pagination": {"page": 2, "limit": 25, "hasMore": True},
        }
        scraper = JobgetherJobScraper()
        with patch.object(scraper, "_fetch_page", side_effect=[page_1, page_2]) as mock_fetch:
            jobs = scraper.search_jobs(limit=10, max_age_days=14, now=now)

        assert [job["id"] for job in jobs] == ["jobgether_fresh1", "jobgether_fresh2"]
        assert mock_fetch.call_count == 2

    def test_fetch_page_parses_json_and_handles_errors(self):
        payload = {"jobs": [_job()], "pagination": {"page": 1, "limit": 25, "hasMore": False}}
        response = BytesIO(json.dumps(payload).encode("utf-8"))
        scraper = JobgetherJobScraper()

        with patch("jobgether_scraper.urllib.request.urlopen", return_value=response) as mock_open:
            result = scraper._fetch_page(page=1, limit=25)
        assert len(result["jobs"]) == 1
        requested_url = mock_open.call_args.args[0].full_url
        assert "qa-automation-engineer" in requested_url

        with patch("jobgether_scraper.urllib.request.urlopen", side_effect=OSError("network down")):
            assert scraper._fetch_page(page=1, limit=25) == {}

    def test_telegram_source_presentation_for_jobgether(self):
        badge, link_text = _resolve_source_presentation("Jobgether")
        assert "Jobgether" in badge
        assert link_text == "Открыть вакансию на Jobgether"
