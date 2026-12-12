from unittest.mock import patch, MagicMock
import urllib.error
import pytest
from weworkremotely_scraper import WeWorkRemotelyJobScraper
from telegram_notifier import TelegramNotifier

SAMPLE_WWR_XML = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <title>We Work Remotely</title>
    <link>https://weworkremotely.com</link>
    <description>Remote Jobs</description>
    <item>
      <title>Awesome Tech: Senior QA Automation Engineer ($90-$120/hr)</title>
      <link>https://weworkremotely.com/remote-jobs/awesome-tech-senior-qa-automation-engineer</link>
      <guid>https://weworkremotely.com/remote-jobs/awesome-tech-senior-qa-automation-engineer</guid>
      <pubDate>Fri, 20 Nov 2026 12:00:00 +0000</pubDate>
      <region>Anywhere in the World</region>
      <country></country>
      <state></state>
      <description><![CDATA[<p><strong>Headquarters:</strong> Dublin, Ireland<br />We are hiring a Senior QA Automation Engineer with Python and Playwright skills.</p>]]></description>
    </item>
    <item>
      <title>Dev House: Senior Backend Python Developer</title>
      <link>https://weworkremotely.com/remote-jobs/dev-house-senior-backend-python-developer</link>
      <guid>https://weworkremotely.com/remote-jobs/dev-house-senior-backend-python-developer</guid>
      <pubDate>Fri, 20 Nov 2026 11:00:00 +0000</pubDate>
      <description><![CDATA[<p>Django and FastAPI backend engineer.</p>]]></description>
    </item>
    <item>
      <title>Global QA: Lead Software Test Engineer</title>
      <link>https://weworkremotely.com/remote-jobs/global-qa-lead-software-test-engineer</link>
      <guid>https://weworkremotely.com/remote-jobs/global-qa-lead-software-test-engineer</guid>
      <pubDate>Fri, 20 Nov 2026 10:00:00 +0000</pubDate>
      <description><![CDATA[<p>Must be based in Latin America only. Residents of Brazil only.</p>]]></description>
    </item>
  </channel>
</rss>
"""


class TestWeWorkRemotelyScraper:
    """Tests for WeWorkRemotely RSS scraper."""

    class _Response:
        def __init__(self, body):
            self.status = 200
            self._body = body.encode("utf-8")

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_value, traceback):
            return False

        def read(self, limit=-1):
            return self._body if limit < 0 else self._body[:limit]

    def test_parse_feed_extracts_correct_fields(self):
        scraper = WeWorkRemotelyJobScraper()
        jobs = scraper.parse_feed(SAMPLE_WWR_XML, qa_only=True)

        assert len(jobs) == 1  # 2nd is backend, 3rd is Latam only
        job = jobs[0]
        assert job["title"] == "Senior QA Automation Engineer ($90-$120/hr)"
        assert job["company"] == "Awesome Tech"
        assert job["url"] == "https://weworkremotely.com/remote-jobs/awesome-tech-senior-qa-automation-engineer"
        assert job["id"] == "wwr_awesome-tech-senior-qa-automation-engineer"
        assert "$90-$120/hr" in job["salary"]
        assert "<p>" not in job["description"]
        assert "Playwright" in job["description"]
        assert job["source"] == "WeWorkRemotely"
        assert job["workplace_type"] == "remote"

    def test_parse_feed_filters_non_qa_roles(self):
        scraper = WeWorkRemotelyJobScraper()
        jobs = scraper.parse_feed(SAMPLE_WWR_XML, qa_only=True)
        titles = [j["title"] for j in jobs]
        assert "Senior Backend Python Developer" not in titles

    def test_parse_feed_filters_latam_only_description(self):
        scraper = WeWorkRemotelyJobScraper()
        jobs = scraper.parse_feed(SAMPLE_WWR_XML, qa_only=True)
        titles = [j["title"] for j in jobs]
        assert "Lead Software Test Engineer" not in titles

    def test_parse_feed_rejects_us_person_requirement_even_when_region_is_worldwide(self):
        xml = """<?xml version="1.0"?>
        <rss><channel><item>
          <title>Keeper Security: Lead QA Engineer, Enterprise Platform</title>
          <link>https://weworkremotely.com/remote-jobs/keeper-security-lead-qa-engineer-enterprise-platform</link>
          <guid>https://weworkremotely.com/remote-jobs/keeper-security-lead-qa-engineer-enterprise-platform</guid>
          <region>Anywhere in the World</region>
          <description><![CDATA[Qualified candidates must be a U.S. Person, defined as a U.S. citizen or lawful permanent resident.]]></description>
        </item></channel></rss>"""

        jobs = WeWorkRemotelyJobScraper().parse_feed(xml, qa_only=True)

        assert jobs == []

    def test_parse_feed_preserves_country_even_with_worldwide_region(self):
        xml = """<?xml version="1.0"?>
        <rss><channel><item>
          <title>Welo Data: QA Engineer</title>
          <link>https://weworkremotely.com/remote-jobs/welo-data-qa-engineer</link>
          <guid>https://weworkremotely.com/remote-jobs/welo-data-qa-engineer</guid>
          <region>Anywhere in the World</region>
          <country>🇺🇸 United States of America</country>
          <state>California</state>
          <description>Software QA automation role.</description>
        </item></channel></rss>"""

        jobs = WeWorkRemotelyJobScraper().parse_feed(xml)

        assert len(jobs) == 1
        assert "Anywhere in the World" in jobs[0]["location"]
        assert "United States of America" in jobs[0]["location"]
        assert "California" in jobs[0]["location"]
        assert jobs[0]["country"] == "🇺🇸 United States of America"
        assert jobs[0]["workplace_type"] == "remote"

    def test_parse_feed_marks_missing_scope_unclear(self):
        xml = """<?xml version="1.0"?>
        <rss><channel><item>
          <title>Example: QA Engineer</title>
          <link>https://weworkremotely.com/remote-jobs/example-qa-engineer</link>
          <guid>https://weworkremotely.com/remote-jobs/example-qa-engineer</guid>
          <description>Software QA role.</description>
        </item></channel></rss>"""

        jobs = WeWorkRemotelyJobScraper().parse_feed(xml)

        assert jobs[0]["workplace_type"] == "unclear"
        assert jobs[0]["location"] == "Remote (scope not stated)"

    def test_parse_feed_malformed_xml(self):
        scraper = WeWorkRemotelyJobScraper()
        jobs = scraper.parse_feed("<not valid xml>", qa_only=True)
        assert jobs == []

    def test_parse_feed_rejects_doctype_entity_expansion(self):
        scraper = WeWorkRemotelyJobScraper()
        xxe_xml = '<?xml version="1.0"?><!DOCTYPE rss [<!ENTITY x "boom">]><rss><channel></channel></rss>'
        assert scraper.parse_feed(xxe_xml, qa_only=True) == []

    def test_fetch_feed_network_error(self):
        scraper = WeWorkRemotelyJobScraper()
        with patch("urllib.request.urlopen", side_effect=urllib.error.URLError("Network down")):
            result = scraper._fetch_feed("https://weworkremotely.com/remote-jobs.rss")
            assert result is None

    def test_verify_remote_scope_rejects_us_scope_on_wwr_detail_page(self):
        scraper = WeWorkRemotelyJobScraper()
        job = {
            "location": "Remote (Anywhere in the World)",
            "country": "",
            "description": "Software QA role.",
            "url": "https://weworkremotely.com/remote-jobs/example-qa",
        }
        with patch(
            "urllib.request.urlopen",
            return_value=self._Response("<main><strong>Remote - USA</strong></main>"),
        ):
            reason = scraper.verify_remote_scope(job)

        assert "US-only" in reason

    def test_verify_remote_scope_checks_linked_official_ats_page(self):
        scraper = WeWorkRemotelyJobScraper()
        job = {
            "location": "Remote (Anywhere in the World)",
            "country": "",
            "description": "Software QA role.",
            "url": "https://weworkremotely.com/remote-jobs/example-qa",
        }
        responses = [
            self._Response('<a href="https://job-boards.greenhouse.io/example/jobs/123">Apply</a>'),
            self._Response("<main><span>Remote - USA</span></main>"),
        ]
        with patch("urllib.request.urlopen", side_effect=responses):
            reason = scraper.verify_remote_scope(job)

        assert "official job page" in reason

    def test_verify_remote_scope_stores_direct_ats_application_url(self):
        scraper = WeWorkRemotelyJobScraper()
        job = {
            "location": "Remote (Anywhere in the World)",
            "country": "",
            "description": "Software QA role.",
            "url": "https://weworkremotely.com/remote-jobs/example-qa",
        }
        application_url = "https://job-boards.greenhouse.io/example/jobs/123"
        responses = [
            self._Response(f'<a href="{application_url}">Apply</a>'),
            self._Response("<main><h1>Software QA role</h1><p>Remote worldwide</p></main>"),
        ]
        with patch("urllib.request.urlopen", side_effect=responses):
            reason = scraper.verify_remote_scope(job)

        assert reason == ""
        assert job["application_url"] == application_url

    def test_verify_remote_scope_restores_cached_application_url(self):
        scraper = WeWorkRemotelyJobScraper()
        url = "https://weworkremotely.com/remote-jobs/example-qa"
        application_url = "https://job-boards.greenhouse.io/example/jobs/123"
        first_job = {
            "location": "Remote (Worldwide)",
            "country": "",
            "description": "Software QA role.",
            "url": url,
        }
        responses = [
            self._Response(f'<a href="{application_url}">Apply</a>'),
            self._Response("<main><h1>Software QA role</h1><p>Remote worldwide</p></main>"),
        ]
        with patch("urllib.request.urlopen", side_effect=responses):
            scraper.verify_remote_scope(first_job)

        second_job = {**first_job}
        second_job.pop("application_url")
        assert scraper.verify_remote_scope(second_job) == ""
        assert second_job["application_url"] == application_url

    def test_verify_remote_scope_rejects_ca_remote_on_linked_official_page(self):
        scraper = WeWorkRemotelyJobScraper()
        job = {
            "location": "Remote (Anywhere in the World)",
            "country": "",
            "description": "Software QA role.",
            "url": "https://weworkremotely.com/remote-jobs/ping-identity-staff-software-quality-engineer",
        }
        responses = [
            self._Response('<a href="https://job-boards.greenhouse.io/pingidentity/jobs/8975283002">Apply</a>'),
            self._Response("<main><h1>Staff Software Quality Engineer</h1><p>CA - Remote</p></main>"),
        ]
        with patch("urllib.request.urlopen", side_effect=responses):
            reason = scraper.verify_remote_scope(job)

        assert "official job page" in reason

    def test_verify_remote_scope_rejects_ca_remote_in_listing_description(self):
        scraper = WeWorkRemotelyJobScraper()
        job = {
            "location": "Remote (Anywhere in the World)",
            "country": "",
            "description": "Headquarters: CA - Remote. Software QA role.",
            "url": "https://weworkremotely.com/remote-jobs/ping-identity-staff-software-quality-engineer",
        }
        with patch(
            "urllib.request.urlopen",
            return_value=self._Response("<main>Apply</main>"),
        ):
            reason = scraper.verify_remote_scope(job)

        assert "WWR listing" in reason

    def test_search_jobs_deduplicates_by_url(self):
        scraper = WeWorkRemotelyJobScraper(feeds=["https://feed1.rss", "https://feed2.rss"])
        with patch.object(scraper, "_fetch_feed", return_value=SAMPLE_WWR_XML):
            jobs = scraper.search_jobs(remote_only=True, qa_only=True)
            # Both feeds return identical XML, so duplicate URL must be deduped
            assert len(jobs) == 1

    def test_wwr_telegram_badge_formatting(self):
        notifier = TelegramNotifier("fake_token", "fake_chat")
        job = {
            "title": "Software Test Engineer",
            "company": "Remote Works",
            "location": "Remote (Worldwide)",
            "url": "https://weworkremotely.com/remote-jobs/123",
            "source": "WeWorkRemotely",
            "salary": "$100,000",
        }
        with patch.object(notifier, "send_message", return_value=True) as mock_send:
            sent = notifier.send_job_alert(job, snippet="Remote QA SDET testing", workplace_type="remote")
            assert sent is True
            msg = mock_send.call_args[0][0]
            assert "WeWorkRemotely (weworkremotely.com)" in msg
            assert "Remote Works" in msg
            assert "Software Test Engineer" in msg
            assert "Remote (Удалёнка)" in msg
            assert "Открыть вакансию на WeWorkRemotely" in msg
