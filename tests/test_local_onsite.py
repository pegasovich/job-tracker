"""On-site roles are accepted only in Tralee and Killarney."""

from unittest.mock import MagicMock, patch

import pytest

import config
from backtoworkconnect_scraper import BackToWorkConnectJobScraper
from irish_agencies_scraper import _classify_agency_workplace
from job_scorer import score_job
from linkedin_scraper import LinkedInJobScraper
from main import process_linkedin_jobs, process_standard_jobs
from morganmckinley_scraper import MorganMcKinleyJobScraper

SOFTWARE_DESC = "This role is fully on-site. You will write automated tests with Playwright."
PLANT_DESC = "This position requires you to be 100% on site. Ensure cGMP compliance of manufacturing activities."


@pytest.mark.parametrize(
    "location, text, expected",
    [
        ("Tralee, County Kerry, Ireland", "", "Tralee"),
        ("Killarney, Co. Kerry", "", "Killarney"),
        ("County Kerry, Ireland", "Based in our Tralee office", "Tralee"),
        ("County Kerry, Ireland", "Based in our office", ""),
        ("Killorglin, County Kerry, Ireland", "30 minutes from Killarney", ""),
        ("Cork, County Cork, Ireland", "We also have a Tralee office", ""),
        ("Limerick, Ireland", "", ""),
        ("", "Tralee", ""),
    ],
)
def test_local_onsite_town(location, text, expected):
    assert config.local_onsite_town(location, text) == expected


@pytest.mark.parametrize(
    "title, description, expected",
    [
        ("Quality Assurance for Integrated Batch Release 12 month FTC", "", True),
        ("Primary Qualified Person - Quality Assurance", "", True),
        ("Quality Engineer", "Working in accordance with cGMP standards. Six Sigma Green Belt an asset.", True),
        ("Quality Engineer", "Own test automation for our medical device manufacturing software.", False),
        ("QA Engineer", "Test our web product.", False),
        ("Application Support Engineer", "Support GMP systems.", False),
    ],
)
def test_plant_quality_roles(title, description, expected):
    assert config.is_plant_quality_role(title, description) is expected


def _run_linkedin(memory_db, title, location, description):
    scraper = LinkedInJobScraper(location="Killarney, County Kerry, Ireland", remote_only=False)
    notifier = MagicMock()
    notifier.send_job_alert.return_value = True
    job = {"id": "900", "title": title, "company": "Acme", "location": location, "url": "https://example.test/900"}
    with patch("main.time.sleep"), patch.object(scraper, "get_job_description", return_value=description) as detail:
        counts = process_linkedin_jobs([job], "Kerry", scraper, memory_db, notifier, dry_run=False)
    return counts, detail, notifier


@pytest.mark.parametrize("location", ["Tralee, County Kerry, Ireland", "Killarney, County Kerry, Ireland"])
def test_linkedin_delivers_onsite_in_allowed_towns(memory_db, location):
    counts, _, notifier = _run_linkedin(memory_db, "QA Automation Engineer", location, SOFTWARE_DESC)
    assert counts == (1, 0)
    assert notifier.send_job_alert.call_args.kwargs["workplace_type"] == "onsite"


@pytest.mark.parametrize(
    "location, description",
    [
        ("Cork, County Cork, Ireland", SOFTWARE_DESC),
        ("Limerick, County Limerick, Ireland", SOFTWARE_DESC),
        ("Killorglin, County Kerry, Ireland", SOFTWARE_DESC),
        ("Tralee, County Kerry, Ireland", SOFTWARE_DESC + " Must be a U.S. Person."),
        ("Tralee, County Kerry, Ireland", PLANT_DESC),
    ],
)
def test_linkedin_rejects_other_onsite_and_plant_roles(memory_db, location, description):
    counts, _, notifier = _run_linkedin(memory_db, "QA Engineer", location, description)
    assert counts == (0, 1)
    notifier.send_job_alert.assert_not_called()


def test_plant_title_in_kerry_does_not_spend_a_detail_request(memory_db):
    counts, detail, _ = _run_linkedin(
        memory_db, "Primary Qualified Person - Quality Assurance", "Killorglin, County Kerry, Ireland", ""
    )
    assert counts == (0, 1)
    detail.assert_not_called()


@pytest.mark.parametrize("location, delivered", [("Tralee, Ireland", 1), ("Cork, Ireland", 0)])
def test_standard_sources_check_onsite_town(memory_db, location, delivered):
    notifier = MagicMock()
    notifier.send_job_alert.return_value = True
    job = {
        "id": "x1", "title": "QA Engineer", "company": "Acme", "location": location,
        "url": "https://example.test/x1", "description": SOFTWARE_DESC, "workplace_type": "onsite",
    }
    with patch("main.time.sleep"):
        assert process_standard_jobs(
            "Reperio", [job], memory_db, notifier, False, allow_nearby_hybrid=True
        ) == (delivered, 1 - delivered)


def test_agency_and_backtoworkconnect_onsite():
    classifier = LinkedInJobScraper(location="Ireland")
    assert _classify_agency_workplace(classifier, "QA Engineer", "Tralee, Ireland", SOFTWARE_DESC) == "onsite"
    assert _classify_agency_workplace(classifier, "QA Engineer", "Dublin, Ireland", SOFTWARE_DESC) == ""
    assert _classify_agency_workplace(classifier, "QA Engineer", "Ireland", "Test software.") == ""

    row = {
        "id": 1, "alias": "qa-engineer", "title": "QA Engineer", "description": "Test our web product.",
        "remote_type": "In-person", "city": "Tralee", "region": "Kerry",
    }
    jobs = BackToWorkConnectJobScraper.parse_jobs([row, {**row, "id": 2, "city": "Cork", "region": "Cork"}])
    assert [(job["id"], job["workplace_type"]) for job in jobs] == [("backtoworkconnect_1", "onsite")]


@pytest.mark.parametrize("town, expected", [("Tralee", "On-site (Tralee, Co. Kerry, Ireland)"), ("Killorglin", None)])
def test_morgan_mckinley_onsite(town, expected):
    card = {
        "job_id": "7", "title": "QA Engineer", "location": "Kerry", "contract_type": "Permanent",
        "salary": "", "url": "https://www.morganmckinley.com/ie/jobs/kerry/qa/7",
    }
    detail = (
        '<script type="application/ld+json">{"@type":"JobPosting","jobLocation":{"address":{"addressLocality":"'
        + town + '","addressRegion":"Kerry"}},"description":"<p>Working Model: On-site</p>"}</script>'
    )
    scraper = MorganMcKinleyJobScraper()
    with patch.object(scraper, "_fetch", return_value=detail):
        job = scraper._build_remote_job(card)
    assert (job["location"] if job else None) == expected
    if job:
        assert job["workplace_type"] == "onsite"


def test_linkedin_search_sends_distance():
    scraper = LinkedInJobScraper(location="Killarney", remote_only=False, distance=25)
    with patch.object(scraper, "_make_request", return_value="") as request:
        scraper.search_jobs("QA", limit=5, max_pages=1)
    assert "distance=25" in request.call_args[0][0]


def test_onsite_is_shown_in_alert_and_score(notifier_configured):
    with patch.object(notifier_configured, "send_message", return_value=True) as send:
        notifier_configured.send_job_alert(
            {"title": "QA Engineer", "company": "Acme", "location": "Tralee", "url": "https://example.test"},
            workplace_type="onsite",
        )
    assert "On-site (Офис)" in str(send.call_args)
    result = score_job({"title": "QA Engineer", "workplace_type": "onsite"}, SOFTWARE_DESC)
    assert "on-site" in str(result)
