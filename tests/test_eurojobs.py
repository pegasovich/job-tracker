"""Unit tests for the EuroJobs public REST API scraper."""

from unittest.mock import patch

from eurojobs_scraper import EuroJobsScraper, is_eurojobs_eligible
from telegram_notifier import _resolve_source_presentation


def _sample_item(**overrides):
    item = {
        "id": "123456",
        "url": "https://eurojobs.ai/jobs/companies/acme/senior-qa-engineer-123456",
        "apply_url": "https://eurojobs.ai/apply/123456?from=api",
        "title": "Senior QA Automation Engineer",
        "company_name": "Acme Ltd",
        "location": "Remote · Europe",
        "countries": ["PT", "IE", "ES"],
        "work_mode": "remote",
        "remote": True,
        "remote_scope": "Europe",
        "employment_type": "full_time",
        "salary": {"min": 70000, "max": 85000, "currency": "EUR", "period": "year"},
        "posted_at": "2026-12-21T10:00:00.000Z",
        "live": True,
        "description_snippet": "<p>Python and <b>Playwright</b> role.</p>",
    }
    item.update(overrides)
    return item


def test_is_eurojobs_eligible_filters_invalid_records():
    assert is_eurojobs_eligible(_sample_item()) is True
    assert is_eurojobs_eligible(_sample_item(live=False)) is False
    assert is_eurojobs_eligible(_sample_item(work_mode="hybrid", remote=False)) is False
    assert is_eurojobs_eligible(_sample_item(title="Engineering Manager, iOS")) is False
    assert is_eurojobs_eligible(_sample_item(countries=["DE"], remote_scope="DE")) is False
    assert is_eurojobs_eligible(_sample_item(url="javascript:alert(1)")) is False


def test_parse_list_items_uses_public_url_not_apply_url():
    jobs = EuroJobsScraper.parse_list_items([_sample_item()], keyword="QA")

    assert len(jobs) == 1
    job = jobs[0]
    assert job["id"] == "eurojobs_123456"
    assert job["url"] == "https://eurojobs.ai/jobs/companies/acme/senior-qa-engineer-123456"
    assert "apply/123456" not in job["url"]
    assert job["company"] == "Acme Ltd"
    assert job["workplace_type"] == "remote"
    assert job["source"] == "EuroJobs"
    assert job["posted_date"] == "2026-12-21"
    assert job["salary"] == "70000-85000 EUR / year"
    assert job["employment_type"] == "Full Time"
    assert job["description"] == "Python and Playwright role."
    assert job["keyword"] == "QA"


def test_search_jobs_fetches_description_html_and_respects_skip_ids():
    scraper = EuroJobsScraper()
    item_new = _sample_item(id="101")
    item_seen = _sample_item(id="202", url="https://eurojobs.ai/jobs/companies/acme/qa-202")
    item_non_qa = _sample_item(id="303", title="Data Engineer", url="https://eurojobs.ai/jobs/companies/acme/de-303")

    list_payload = {
        "data": [item_new, item_seen, item_non_qa],
        "meta": {"total": 3, "page": 1, "per_page": 50},
    }
    detail_payload = {
        "data": {
            "id": "101",
            "description_html": "<div><h2>Requirements</h2><p>PyTest, SQL &amp; CI/CD</p></div>",
        }
    }
    called_urls = []

    def fake_fetch_json(url):
        called_urls.append(url)
        if "/api/v1/jobs/101" in url:
            return detail_payload
        if "/api/v1/jobs?" in url:
            return list_payload
        return None

    with patch.object(scraper, "_fetch_json", side_effect=fake_fetch_json):
        jobs = scraper.search_jobs(
            queries=["QA"],
            max_pages=2,
            limit=10,
            max_detail_fetches=5,
            skip_ids={"eurojobs_202"},
        )

    assert len(jobs) == 2
    assert jobs[0]["id"] == "eurojobs_101"
    assert "PyTest, SQL & CI/CD" in jobs[0]["description"]
    assert jobs[1]["id"] == "eurojobs_202"
    assert jobs[1]["description"] == "Python and Playwright role."
    assert any("/api/v1/jobs/101" in url for url in called_urls)
    assert not any("/api/v1/jobs/202" in url for url in called_urls)
    assert not any("/api/v1/jobs/303" in url for url in called_urls)


def test_search_jobs_falls_back_to_snippet_when_detail_fails():
    scraper = EuroJobsScraper()

    def fake_fetch_json(url):
        if "/api/v1/jobs?" in url:
            return {
                "data": [_sample_item(id="555")],
                "meta": {"total": 1, "page": 1, "per_page": 50},
            }
        return None

    with patch.object(scraper, "_fetch_json", side_effect=fake_fetch_json):
        jobs = scraper.search_jobs(queries=["QA"], max_pages=1, limit=5)

    assert len(jobs) == 1
    assert jobs[0]["description"] == "Python and Playwright role."


def test_search_jobs_returns_empty_list_on_network_error():
    scraper = EuroJobsScraper()
    with patch("eurojobs_scraper.urllib.request.urlopen", side_effect=OSError("network down")):
        assert scraper.search_jobs(queries=["QA"], max_pages=1, limit=5) == []


def test_telegram_source_presentation_for_eurojobs():
    badge, link_text = _resolve_source_presentation("EuroJobs")
    assert "EuroJobs" in badge
    assert "eurojobs.ai" in badge
    assert link_text == "Открыть вакансию на EuroJobs"
