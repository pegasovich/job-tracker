"""Unit tests for the FreeHire public agent API scraper."""

from unittest.mock import patch

from freehire_scraper import FreeHireScraper, is_freehire_eligible
from linkedin_scraper import LinkedInJobScraper
from telegram_notifier import _resolve_source_presentation


def _sample_item(**overrides):
    item = {
        "public_slug": "senior-qa-engineer-acme-abc123",
        "url": "https://jobs.acme.example/senior-qa-engineer",
        "apply_url": "https://freehire.me/api/v1/go/senior-qa-engineer-acme-abc123?src=web",
        "title": "Senior QA Automation Engineer",
        "company": "Acme Corp",
        "location": "Remote, Europe",
        "countries": ["ie", "de", "es"],
        "work_mode": "remote",
        "remote": True,
        "employment_type": "full_time",
        "posted_at": "2026-12-20T12:00:00Z",
        "closed_at": None,
        "description": "<div><p>Python &amp; <b>Playwright</b> testing.</p></div>",
    }
    item.update(overrides)
    return item


def test_build_search_url_uses_countries_and_work_mode():
    scraper = FreeHireScraper()
    url = scraper._build_search_url(
        "",
        limit=150,
        offset=0,
        category="qa",
        exclude_sources=["jobgether"],
        posted_within_days=30,
    )
    assert "category=qa" in url
    assert "countries=ie" in url
    assert "work_mode=remote" in url
    assert "source_exclude=jobgether" in url
    assert "posted_within_days=30" in url
    assert "description_format=text" in url
    assert "limit=100" in url
    assert "q=" not in url
    assert "exclude_source=" not in url
    assert "exclude_sources=" not in url
    assert "country=IE" not in url
    assert "remote=true" not in url


def test_is_freehire_eligible_filters_invalid_records():
    assert is_freehire_eligible(_sample_item()) is True
    assert is_freehire_eligible(_sample_item(countries=[])) is True
    assert is_freehire_eligible(_sample_item(closed_at="2026-12-21T00:00:00Z")) is False
    assert is_freehire_eligible(_sample_item(source="jobgether")) is False
    assert is_freehire_eligible(_sample_item(source="Jobgether")) is False
    assert is_freehire_eligible(_sample_item(work_mode="hybrid", remote=False)) is False
    assert is_freehire_eligible(_sample_item(countries=["in", "us"])) is False
    assert is_freehire_eligible(_sample_item(title="Backend Software Engineer")) is False
    assert is_freehire_eligible(_sample_item(url="javascript:alert(1)", apply_url="")) is False
    assert is_freehire_eligible(_sample_item(public_slug="")) is False


def test_missing_location_is_not_presented_as_ireland():
    job = FreeHireScraper.parse_items([_sample_item(location="")])[0]
    assert job["location"] == "Remote (страна не указана)"
    assert LinkedInJobScraper.is_location_blocked(job["location"]) is False


def test_parse_items_falls_back_to_apply_url_and_cleans_html():
    item = _sample_item(url="")
    jobs = FreeHireScraper.parse_items([item], keyword="QA")

    assert len(jobs) == 1
    job = jobs[0]
    assert job["id"] == "freehire_senior-qa-engineer-acme-abc123"
    assert job["url"] == "https://freehire.me/api/v1/go/senior-qa-engineer-acme-abc123?src=web"
    assert job["company"] == "Acme Corp"
    assert job["description"] == "Python & Playwright testing."
    assert job["workplace_type"] == "remote"
    assert job["source"] == "FreeHire"
    assert job["employment_type"] == "Full Time"
    assert job["posted_date"] == "2026-12-20"
    assert job["keyword"] == "QA"


def test_parse_items_prefers_direct_url_over_apply_url():
    jobs = FreeHireScraper.parse_items([_sample_item()])
    assert len(jobs) == 1
    assert jobs[0]["url"] == "https://jobs.acme.example/senior-qa-engineer"


def test_parse_items_reads_enrichment_salary_and_reality_metadata():
    item = _sample_item(
        source="comeet",
        enrichment={
            "employment_type": "contract",
            "salary_min": 70000,
            "salary_max": 85000,
            "salary_currency": "eur",
            "salary_period": "year",
        },
        reality={
            "class": "fresh",
            "age_days": 2,
            "repost_count": 3,
            "fake_freshness": True,
        },
    )
    jobs = FreeHireScraper.parse_items([item])
    assert len(jobs) == 1
    job = jobs[0]
    assert job["salary"] == "70000-85000 EUR / year"
    assert job["source_origin"] == "comeet"
    assert job["reality_class"] == "fresh"
    assert job["repost_count"] == 3
    assert job["fake_freshness"] is True
    assert job["posted_age_days"] == 2


def test_search_jobs_logs_warning_for_ignored_params(caplog):
    scraper = FreeHireScraper()
    payload = {
        "data": [_sample_item()],
        "meta": {"total": 1, "limit": 10, "offset": 0, "ignored_params": [{"param": "bad_param"}]},
    }
    with patch.object(scraper, "_fetch_json", return_value=payload):
        with caplog.at_level("WARNING"):
            jobs = scraper.search_jobs(queries=[""], limit=10)
    assert len(jobs) == 1
    assert "ignored query filters" in caplog.text


def test_search_jobs_deduplicates_across_queries_and_passes_correct_params():
    scraper = FreeHireScraper()
    called_urls = []
    item = _sample_item()

    def fake_fetch_json(url):
        called_urls.append(url)
        return {"data": [item, _sample_item(public_slug="dev-1", title="Data Engineer")]}

    with patch.object(scraper, "_fetch_json", side_effect=fake_fetch_json):
        jobs = scraper.search_jobs(queries=["QA", "SDET"], limit=10)

    assert len(jobs) == 1
    assert len(called_urls) == 2
    assert all("countries=ie" in u and "work_mode=remote" in u for u in called_urls)


def test_search_jobs_returns_empty_list_on_network_error():
    scraper = FreeHireScraper()
    with patch("freehire_scraper.urllib.request.urlopen", side_effect=OSError("timeout")):
        assert scraper.search_jobs(queries=["QA"], limit=5) == []


def test_telegram_source_presentation_for_freehire():
    badge, link_text = _resolve_source_presentation("FreeHire")
    assert "FreeHire" in badge
    assert "freehire.me" in badge
    assert link_text == "Открыть вакансию на FreeHire"
