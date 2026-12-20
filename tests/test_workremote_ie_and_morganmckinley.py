from datetime import datetime, timezone
from unittest.mock import patch

from morganmckinley_scraper import MorganMcKinleyJobScraper
from telegram_notifier import _resolve_source_presentation
from workremote_ie_scraper import WorkRemoteIEScraper


def test_workremote_ie_accepts_eligible_remote_qa_and_skips_ineligible_or_hybrid():
    sample_html = """
    <div class="job-card" data-job="qa123" data-verdict="eligible">
      <div class="job-top">
        <div>
          <h3><a href="/jobs/senior-qa-automation-engineer-acme-qa123/">Senior QA Automation Engineer</a></h3>
          <div class="co">Acme Ltd</div>
        </div>
        <span class="badge ok">Open to Ireland</span>
      </div>
      <div class="meta">Posted 2 days ago</div>
      <div class="why"><b>Why you qualify:</b> Ireland is named in the listing's locations; fully remote</div>
    </div>
    <div class="job-card" data-job="hyb456" data-verdict="eligible">
      <h3><a href="/jobs/qa-engineer-hybrid-hyb456/">QA Engineer</a></h3>
      <div class="co">Office Corp</div>
      <div class="meta">Posted today</div>
      <div class="why">Hybrid role based in Dublin</div>
    </div>
    <div class="job-card" data-job="uk789" data-verdict="ineligible">
      <h3><a href="/jobs/sdet-uk-uk789/">Senior SDET</a></h3>
      <div class="co">UK Only Ltd</div>
      <div class="meta">Posted yesterday</div>
      <div class="why">UK only</div>
    </div>
    <div class="job-card" data-job="dev000" data-verdict="eligible">
      <h3><a href="/jobs/backend-engineer-dev000/">Senior Backend Engineer</a></h3>
      <div class="co">Dev Co</div>
      <div class="meta">Posted 1 day ago</div>
      <div class="why">Ireland remote</div>
    </div>
    """
    now = datetime(2026, 12, 20, tzinfo=timezone.utc)
    jobs = WorkRemoteIEScraper.parse_jobs(sample_html, now=now)
    assert len(jobs) == 1
    assert jobs[0]["id"] == "workremote_ie_qa123"
    assert jobs[0]["company"] == "Acme Ltd"
    assert jobs[0]["posted_date"] == "2026-12-18"
    assert jobs[0]["workplace_type"] == "remote"
    assert jobs[0]["source"] == "WorkRemote.ie"
    assert jobs[0]["url"] == "https://workremote.ie/jobs/senior-qa-automation-engineer-acme-qa123/"


def test_workremote_ie_rejects_external_host_links():
    sample_html = """
    <div class="job-card" data-job="ext1" data-verdict="eligible">
      <h3><a href="https://evil.example.com/jobs/qa-engineer/">QA Engineer</a></h3>
      <div class="co">Bad Co</div>
      <div class="why">Remote Ireland</div>
    </div>
    """
    assert WorkRemoteIEScraper.parse_jobs(sample_html) == []


def test_morgan_mckinley_keeps_only_confirmed_remote_qa():
    listing_html = """
    <div class="job-card-item" data-page="/ie/jobs/cork/test-automation-engineer-it/1106989">
      <div class="job-title-header"><h3>Test Automation Engineer - IT</h3></div>
      <div class="job-card-info">
        <span class="lj-location icon-location">Cork</span>
        <span class="jc-type icon-job-type">Contract</span>
        <span class="jc-salary icon-salary">Competitive</span>
      </div>
    </div>
    <div class="job-card-item" data-page="/ie/jobs/dublin/senior-qa-automation-engineer/2200001">
      <div class="job-title-header"><h3>Senior QA Automation Engineer</h3></div>
      <div class="job-card-info">
        <span class="lj-location icon-location">Dublin</span>
        <span class="jc-type icon-job-type">Contract</span>
        <span class="jc-salary icon-salary">€550 per day</span>
      </div>
    </div>
    <div class="job-card-item" data-page="/ie/jobs/dublin/backend-developer/3300002">
      <div class="job-title-header"><h3>Backend Developer</h3></div>
      <div class="job-card-info">
        <span class="lj-location icon-location">Dublin</span>
        <span class="jc-type icon-job-type">Permanent</span>
        <span class="jc-salary icon-salary">€80,000</span>
      </div>
    </div>
    """
    hybrid_detail = """
    <script type="application/ld+json">
    {"@type":"JobPosting","datePosted":"2026-12-18","description":"<p><strong>Working Model:</strong> Hybrid options available</p><p>Cork office 2 days.</p>"}
    </script>
    """
    remote_detail = """
    <script type="application/ld+json">
    {"@type":"JobPosting","datePosted":"2026-12-19","jobLocationType":"TELECOMMUTE","description":"<p><strong>Working Model:</strong> Fully Remote</p><p>Playwright and Python automation across Ireland.</p>"}
    </script>
    """
    scraper = MorganMcKinleyJobScraper()

    def fake_fetch(url: str) -> str:
        if "discipline/technology-jobs" in url:
            return listing_html if "page=" not in url else ""
        if url.endswith("/1106989"):
            return hybrid_detail
        if url.endswith("/2200001"):
            return remote_detail
        return ""

    with patch.object(scraper, "_fetch", side_effect=fake_fetch):
        jobs = scraper.search_jobs(limit=10)

    assert len(jobs) == 1
    assert jobs[0]["id"] == "morganmckinley_2200001"
    assert jobs[0]["company"] == "Morgan McKinley"
    assert jobs[0]["salary"] == "€550 per day"
    assert jobs[0]["employment_type"] == "Contract"
    assert jobs[0]["posted_date"] == "2026-12-19"
    assert jobs[0]["workplace_type"] == "remote"


def test_source_badges_registered_for_new_irish_sources():
    badge_wr, link_wr = _resolve_source_presentation("WorkRemote.ie")
    badge_mm, link_mm = _resolve_source_presentation("Morgan McKinley")
    assert "WorkRemote.ie" in badge_wr
    assert "WorkRemote.ie" in link_wr
    assert "Morgan McKinley" in badge_mm
    assert "Morgan McKinley" in link_mm


def test_morgan_mckinley_accepts_kerry_hybrid_and_rejects_cork_hybrid():
    listing_html = """
    <div class="job-card-item" data-page="/ie/jobs/kerry/application-support-engineer/4400001">
      <div class="job-title-header"><h3>Application Support Engineer</h3></div>
      <div class="job-card-info">
        <span class="lj-location icon-location">Killorglin, Kerry</span>
        <span class="jc-type icon-job-type">Permanent</span>
        <span class="jc-salary icon-salary">€45,000</span>
      </div>
    </div>
    <div class="job-card-item" data-page="/ie/jobs/cork/qa-engineer-hybrid/4400002">
      <div class="job-title-header"><h3>QA Engineer</h3></div>
      <div class="job-card-info">
        <span class="lj-location icon-location">Cork</span>
        <span class="jc-type icon-job-type">Permanent</span>
        <span class="jc-salary icon-salary">€55,000</span>
      </div>
    </div>
    """
    kerry_detail = """
    <script type="application/ld+json">
    {"@type":"JobPosting","datePosted":"2026-12-20","jobLocation":{"address":{"addressLocality":"Killorglin","addressRegion":"Kerry"}},"description":"<p><strong>Working Model:</strong> Hybrid (2 days per week in Killorglin office)</p>"}
    </script>
    """
    cork_detail = """
    <script type="application/ld+json">
    {"@type":"JobPosting","datePosted":"2026-12-20","jobLocation":{"address":{"addressLocality":"Cork","addressRegion":"Cork"}},"description":"<p><strong>Working Model:</strong> Hybrid</p>"}
    </script>
    """
    scraper = MorganMcKinleyJobScraper()

    def fake_fetch(url: str) -> str:
        if "discipline/technology-jobs" in url:
            return listing_html if "page=" not in url else ""
        if url.endswith("/4400001"):
            return kerry_detail
        if url.endswith("/4400002"):
            return cork_detail
        return ""

    with patch.object(scraper, "_fetch", side_effect=fake_fetch):
        jobs = scraper.search_jobs(limit=10)

    assert len(jobs) == 1
    assert jobs[0]["id"] == "morganmckinley_4400001"
    assert jobs[0]["workplace_type"] == "hybrid"
    assert "Kerry" in jobs[0]["location"]


def test_linkedin_workplace_types_override():
    from unittest.mock import patch as mock_patch
    from linkedin_scraper import LinkedInJobScraper

    scraper = LinkedInJobScraper(
        location="County Kerry, Ireland",
        remote_only=False,
        time_filter="r604800",
        workplace_types="3,2",
    )
    with mock_patch.object(scraper, "_make_request", return_value="") as mock_req:
        scraper.search_jobs("QA", limit=5, max_pages=1)
    called_url = mock_req.call_args[0][0]
    assert "f_WT=3%2C2" in called_url
    assert "f_TPR=r604800" in called_url
