import html
import json
from io import BytesIO
from unittest.mock import call, patch

from backtoworkconnect_scraper import BackToWorkConnectJobScraper


def _job(**overrides):
    row = {
        "id": 43998,
        "alias": "senior-sdet-fully-remote-opportunity",
        "title": "Senior SDET – Fully Remote Opportunity!",
        "description": "<p>Build automated regression tests with Playwright and .NET.</p>",
        "mobile_description": "Senior SDET role.",
        "remote_type": "Full remote",
        "city": None,
        "region": "Dublin",
        "contract_type": "Full-time",
        "minimum_salary": 84000,
        "maximum_salary": 90000,
        "salary_type": "per annum",
        "organization": {
            "name": "Archer Recruitment",
            "email": "private-contact@example.test",
            "phone": "private-contact-number",
        },
    }
    row.update(overrides)
    return row


def _inertia_html(jobs, last_page=1):
    payload = {
        "component": "Jobs/Results",
        "props": {"jobs": {"data": jobs, "last_page": last_page}},
    }
    return f'<div id="app" data-page="{html.escape(json.dumps(payload), quote=True)}"></div>'


class TestBackToWorkConnectJobScraper:
    def test_parse_jobs_keeps_eligible_qa_and_excludes_nonremote_or_ineligible_jobs(self):
        hybrid_kerry = _job(
            id=44001,
            alias="qa-automation-engineer",
            title="QA Automation Engineer",
            remote_type="Hybrid",
            region="Kerry",
            description="Automate regression tests for our product.",
        )
        rows = [
            _job(),
            hybrid_kerry,
            _job(id=44002, alias="backend-engineer", title="Backend Engineer"),
            _job(id=44003, alias="qa-onsite", remote_type="In-person"),
            _job(id=44004, alias="qa-london", region="London"),
            _job(
                id=44005,
                alias="qa-us-person",
                description="Fully remote QA role. Must be a U.S. Person.",
            ),
        ]

        jobs = BackToWorkConnectJobScraper.parse_jobs(rows, limit=10)

        assert [job["id"] for job in jobs] == [
            "backtoworkconnect_43998",
            "backtoworkconnect_44001",
        ]
        assert jobs[0]["url"] == (
            "https://backtoworkconnect.ie/job/senior-sdet-fully-remote-opportunity_43998"
        )
        assert jobs[0]["location"] == "Dublin, Ireland"
        assert jobs[0]["workplace_type"] == "remote"
        assert jobs[1]["location"] == "Kerry, Ireland"
        assert jobs[1]["workplace_type"] == "hybrid"
        assert jobs[0]["salary"] == "84000–90000 per annum"
        assert jobs[0]["company"] == "Archer Recruitment"
        assert "private-contact@example.test" not in repr(jobs)
        assert "private-contact-number" not in repr(jobs)

    def test_search_jobs_reads_inertia_payload_and_follows_pages_until_limit(self):
        first_page = {"last_page": 2, "data": [_job(id=44002, alias="backend", title="Backend Engineer")]}
        second_page = {"last_page": 2, "data": [_job()]}
        scraper = BackToWorkConnectJobScraper()
        with patch.object(scraper, "_fetch_page", side_effect=[first_page, second_page]) as fetch_page:
            jobs = scraper.search_jobs(limit=1)

        assert [job["id"] for job in jobs] == ["backtoworkconnect_43998"]
        assert fetch_page.call_args_list == [call(1), call(2)]

    def test_fetch_page_extracts_only_jobs_from_public_inertia_payload(self):
        response = BytesIO(_inertia_html([_job()]).encode("utf-8"))
        scraper = BackToWorkConnectJobScraper()
        with patch("backtoworkconnect_scraper.urllib.request.urlopen", return_value=response):
            page = scraper._fetch_page()

        assert page["last_page"] == 1
        assert page["data"][0]["id"] == 43998
