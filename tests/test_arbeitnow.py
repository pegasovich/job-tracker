from unittest.mock import patch, MagicMock
import urllib.error
import json
import pytest
from arbeitnow_scraper import ArbeitnowJobScraper, is_non_english_text
from telegram_notifier import TelegramNotifier


SAMPLE_ARBEITNOW_RESPONSE = {
    "data": [
        {
            "slug": "senior-qa-automation-engineer-remote-12345",
            "company_name": "EuroTech Solutions",
            "title": "Senior QA Automation Engineer",
            "description": "<p>We offer a great salary of €75,000 per year. Fully remote anywhere in Europe.</p>",
            "remote": True,
            "url": "https://www.arbeitnow.com/jobs/companies/eurotech/senior-qa-12345",
            "tags": ["QA", "Python", "Automation"],
            "job_types": ["Full-Time"],
            "location": "Berlin",
            "created_at": 1732100000
        },
        {
            "slug": "onsite-manual-tester-munich-67890",
            "company_name": "Munich Auto",
            "title": "Manual Tester",
            "description": "Onsite testing in lab environment.",
            "remote": False,
            "url": "https://www.arbeitnow.com/jobs/companies/munich-auto/tester-67890",
            "tags": ["Testing"],
            "job_types": ["Full-Time"],
            "location": "Munich",
            "created_at": 1732100000
        }
    ]
}


UK_ONLY_JOB_PAGE = """
<html><head>
<script type="application/ld+json">
{"@context":"https://schema.org/","@type":"JobPosting",
 "title":"Lead QA Engineer",
 "applicantLocationRequirements":{"@type":"Country","name":"United Kingdom"}}
</script>
</head></html>
"""


UK_ONLY_VISIBLE_TEXT_PAGE = """
<html><body>
<h2>UK-specific requirements</h2>
<p>UK resident (onshore), with the right to work in the UK.</p>
<p>BPSS background check required.</p>
</body></html>
"""


IRELAND_JOB_PAGE = """
<html><head>
<script type="application/ld+json">
{"@context":"https://schema.org/","@graph":[
 {"@type":"BreadcrumbList","name":"Lead QA Engineer"},
 {"@type":"JobPosting","title":"QA Automation Engineer",
  "applicantLocationRequirements":[
   {"@type":"Country","name":"Ireland"},
   {"@type":"Country","name":"United Kingdom"}
  ]}
]}
</script>
</head></html>
"""


class TestArbeitnowScraper:
    """Tests for Arbeitnow REST API scraper."""

    def test_parse_single_item_extracts_correct_fields(self):
        scraper = ArbeitnowJobScraper()
        item = SAMPLE_ARBEITNOW_RESPONSE["data"][0]
        parsed = scraper._parse_single_item(item, remote_only=True)

        assert parsed is not None
        assert parsed["id"] == "arbeitnow_senior-qa-automation-engineer-remote-12345"
        assert parsed["title"] == "Senior QA Automation Engineer"
        assert parsed["company"] == "EuroTech Solutions"
        assert parsed["location"] == "Remote (Berlin)"
        assert parsed["url"] == "https://www.arbeitnow.com/jobs/companies/eurotech/senior-qa-12345"
        assert parsed["salary"] == "€75,000"
        assert "Python" in parsed["description"]
        assert "<p>" not in parsed["description"]
        assert parsed["source"] == "Arbeitnow"
        assert parsed["workplace_type"] == "remote"

    def test_search_jobs_remote_only_filters_out_onsite(self):
        scraper = ArbeitnowJobScraper()
        with patch.object(scraper, "_fetch_page", return_value=SAMPLE_ARBEITNOW_RESPONSE):
            jobs = scraper.search_jobs(remote_only=True, max_pages=1)
            assert len(jobs) == 1
            assert jobs[0]["title"] == "Senior QA Automation Engineer"

    def test_search_jobs_allows_onsite_when_not_remote_only(self):
        scraper = ArbeitnowJobScraper()
        with patch.object(scraper, "_fetch_page", return_value=SAMPLE_ARBEITNOW_RESPONSE):
            jobs = scraper.search_jobs(remote_only=False, max_pages=1)
            assert len(jobs) == 2
            assert jobs[1]["workplace_type"] == "onsite"
            assert jobs[1]["location"] == "Munich"

    def test_parse_single_item_rejects_uk_only_applicant_scope_from_page(self):
        scraper = ArbeitnowJobScraper()
        item = {
            "slug": "remote-lead-qa-engineer-458942",
            "company_name": "Akersystems",
            "title": "Lead QA Engineer",
            "description": "<p>Lead QA role.</p>",
            "remote": False,
            "url": "https://arbeitnow.co.uk/jobs/companies/akersystems/remote-lead-qa-engineer-458942",
            "tags": ["Delivery"],
            "location": "Remote/Home Based",
        }

        with patch.object(scraper, "_fetch_job_page", return_value=UK_ONLY_JOB_PAGE) as fetch:
            assert scraper._parse_single_item(item, remote_only=True) is None
            fetch.assert_called_once_with(item["url"])

    def test_parse_single_item_rejects_uk_only_visible_page_requirements(self):
        scraper = ArbeitnowJobScraper()
        item = {
            "slug": "remote-senior-test-automation-engineer-1369",
            "company_name": "gravity9",
            "title": "Senior Test Automation Engineer (Java)",
            "description": "<p>Build a performance test framework for Kafka.</p>",
            "remote": True,
            "url": "https://arbeitnow.co.uk/jobs/companies/gravity9/remote-senior-test-automation-engineer-1369",
            "location": "Remote job",
        }

        with patch.object(scraper, "_fetch_job_page", return_value=UK_ONLY_VISIBLE_TEXT_PAGE):
            assert scraper._parse_single_item(item, remote_only=True) is None

    def test_parse_single_item_defers_ambiguous_remote_when_page_unavailable(self):
        scraper = ArbeitnowJobScraper()
        item = {
            "slug": "remote-qa-engineer-page-unavailable-123",
            "company_name": "EuroTech Solutions",
            "title": "QA Automation Engineer",
            "description": "<p>Remote QA role.</p>",
            "remote": True,
            "url": "https://www.arbeitnow.com/jobs/companies/eurotech/remote-qa-engineer-page-unavailable-123",
            "location": "Remote job",
        }

        with patch.object(scraper, "_fetch_job_page", return_value=None):
            assert scraper._parse_single_item(item, remote_only=True) is None

    def test_parse_single_item_accepts_scope_including_ireland(self):
        scraper = ArbeitnowJobScraper()
        item = {
            "slug": "remote-qa-engineer-ireland-123",
            "company_name": "EuroTech Solutions",
            "title": "QA Automation Engineer",
            "description": "<p>Remote QA role.</p>",
            "remote": False,
            "url": "https://www.arbeitnow.com/jobs/companies/eurotech/remote-qa-engineer-ireland-123",
            "location": "Remote/Home Based",
        }

        with patch.object(scraper, "_fetch_job_page", return_value=IRELAND_JOB_PAGE):
            parsed = scraper._parse_single_item(item, remote_only=True)

        assert parsed is not None
        assert parsed["workplace_type"] == "remote"

    def test_extract_applicant_location_requirements_ignores_non_jobposting_json_ld(self):
        page = """
        <script type="application/ld+json">
        {"@type":"BreadcrumbList","name":"United Kingdom"}
        </script>
        """
        assert ArbeitnowJobScraper._extract_applicant_location_requirements(page) == []

    @patch("urllib.request.urlopen")
    def test_fetch_job_page_rejects_non_arbeitnow_host(self, mock_urlopen):
        scraper = ArbeitnowJobScraper()
        assert scraper._fetch_job_page("https://example.com/job") is None
        mock_urlopen.assert_not_called()

    @patch("urllib.request.urlopen")
    def test_fetch_page_network_error(self, mock_urlopen):
        mock_urlopen.side_effect = urllib.error.URLError("Connection refused")

        scraper = ArbeitnowJobScraper()
        result = scraper._fetch_page(page=1)
        assert result is None

    def test_arbeitnow_telegram_badge_formatting(self, notifier_configured):
        job = {
            "id": "arbeitnow_senior-qa-automation-engineer-remote-12345",
            "title": "Senior QA Automation Engineer",
            "company": "EuroTech Solutions",
            "location": "Remote (Berlin)",
            "url": "https://www.arbeitnow.com/jobs/companies/eurotech/senior-qa-12345",
            "source": "Arbeitnow",
            "salary": "€75,000",
        }
        with patch("urllib.request.urlopen") as mock_urlopen:
            mock_resp = MagicMock()
            mock_resp.status = 200
            mock_urlopen.return_value.__enter__.return_value = mock_resp

            notifier_configured.send_job_alert(job)
            assert mock_urlopen.called

            request_obj = mock_urlopen.call_args[0][0]
            payload_data = json.loads(request_obj.data.decode("utf-8"))
            text = payload_data["text"]
            assert "Arbeitnow (arbeitnow.com)" in text
            assert "€75,000" in text
            assert "Открыть вакансию на Arbeitnow" in text


    @pytest.mark.parametrize(
        "location",
        [
            "Austria, Germany, Spain, Italy, Hungary, Portugal, Croatia",
            "Germany, Poland, Czech Republic",
            "Poland, Portugal - Remote",
            "Spain, France, Netherlands",
            "Austria / Germany / Switzerland",
        ],
    )
    def test_multi_country_location_without_ireland_rejected(self, location):
        """Remote jobs listing multiple specific countries without Ireland must be rejected."""
        scraper = ArbeitnowJobScraper()
        item = {
            "slug": "ecosio-qa-test-automation-456789",
            "company_name": "ecosio",
            "title": "(Senior) Java Test Automation Engineer",
            "description": "<p>Great remote role for QA engineers.</p>",
            "remote": True,
            "url": "https://www.arbeitnow.com/jobs/companies/ecosio/qa-456789",
            "tags": ["QA", "Java"],
            "location": location,
            "created_at": 1732100000,
        }
        parsed = scraper._parse_single_item(item, remote_only=True)
        assert parsed is None

    @pytest.mark.parametrize(
        "location",
        [
            "Ireland, Germany, Poland",
            "Europe",
            "Remote",
            "Berlin",
            "Worldwide",
            "Germany, Ireland, Spain",
            "Austria, Germany, Europe",
            "",
        ],
    )
    def test_location_with_ireland_or_broad_scope_accepted(self, location):
        """Remote jobs with Ireland, broad scope, or a single city must be accepted."""
        scraper = ArbeitnowJobScraper()
        item = {
            "slug": "acme-qa-engineer-123456",
            "company_name": "Acme Corp",
            "title": "QA Automation Engineer",
            "description": "<p>Remote QA role open across the region.</p>",
            "remote": True,
            "url": "https://www.arbeitnow.com/jobs/companies/acme/qa-123456",
            "tags": ["QA"],
            "location": location,
            "created_at": 1732100000,
        }
        page = "<html><body><p>Remote QA role open across the region.</p></body></html>"
        with patch.object(scraper, "_fetch_job_page", return_value=page):
            parsed = scraper._parse_single_item(item, remote_only=True)
        assert parsed is not None


class TestNonEnglishTextDetection:
    """Tests for detecting non-English (German, French, Spanish, Polish) job postings."""

    @pytest.mark.parametrize(
        "title,description",
        [
            (
                "Qualitätsmanager/in für App, Website und Filialen-Tests",
                "Wir suchen eine zuverlässige Person mit Erfahrung und Kenntnisse im Bereich Qualitätsmanagement.",
            ),
            (
                "Senior QA Tester (m/w/d)",
                "Für unser Team suchen wir einen erfahrenen QA Tester mit mindestens 3 Jahren Berufserfahrung und Kenntnisse in der Testautomatisierung.",
            ),
            (
                "Testingenieur Softwareentwicklung",
                "Ihre Aufgaben umfassen die Verantwortlich für automatisierte Tests und die Bewerbung neuer Testverfahren.",
            ),
        ],
    )
    def test_german_postings_detected(self, title, description):
        """German-language job postings must be detected as non-English."""
        assert is_non_english_text(title, description) is True

    @pytest.mark.parametrize(
        "title,description",
        [
            (
                "Ingénieur QA Automatisation",
                "Nous recherchons un ingénieur avec expérience pour notre poste. Vos missions incluent les compétences de test.",
            ),
        ],
    )
    def test_french_postings_detected(self, title, description):
        """French-language job postings must be detected as non-English."""
        assert is_non_english_text(title, description) is True

    @pytest.mark.parametrize(
        "title,description",
        [
            (
                "Ingeniero de QA",
                "Buscamos un profesional con experiencia para nuestro puesto. Requisitos incluyen conocimientos y habilidades técnicas.",
            ),
        ],
    )
    def test_spanish_postings_detected(self, title, description):
        """Spanish-language job postings must be detected as non-English."""
        assert is_non_english_text(title, description) is True

    @pytest.mark.parametrize(
        "title,description",
        [
            (
                "Senior QA Automation Engineer",
                "We are looking for a skilled QA engineer with 5 years of experience in test automation. Proficiency in Python and Selenium required.",
            ),
            (
                "SDET - Remote Europe",
                "Join our team to build and maintain test frameworks. This is a fully remote role open to candidates across Europe.",
            ),
            (
                "Test Automation Engineer",
                "Design, implement, and maintain automated test suites for web applications. Experience with Playwright and CI/CD pipelines.",
            ),
        ],
    )
    def test_english_postings_not_blocked(self, title, description):
        """English-language job postings must NOT be detected as non-English."""
        assert is_non_english_text(title, description) is False

    def test_german_title_with_empty_description(self):
        """Short German titles without enough markers should not false-positive."""
        # Only 1 marker ("für") — below threshold of 3
        assert is_non_english_text("QA Test für Berlin", "") is False

    def test_probantica_case_blocked(self):
        """The specific Probantica posting that triggered this filter should be blocked."""
        title = "Qualitätsmanager:in für App-, Website- und Filialen-Tests (m/w/d)"
        desc = (
            "Wir suchen eine zuverlässige Person für unsere Tests. "
            "Deine Aufgaben umfassen die Bewerbung und Erfahrung im Bereich Qualitätsmanagement. "
            "Anforderungen: mindestens 18 Jahre alt, eigenes Smartphone oder Laptop mit Internetzugang."
        )
        assert is_non_english_text(title, desc) is True

    def test_scraper_skips_german_posting(self):
        """Arbeitnow scraper should return None for a German-language posting."""
        scraper = ArbeitnowJobScraper()
        item = {
            "slug": "probantica-qualitatsmanagerin-berlin-74117",
            "company_name": "Probantica",
            "title": "Qualitätsmanager:in für App-, Website- und Filialen-Tests",
            "description": (
                "<p>Wir suchen eine zuverlässige Person für unsere Tests. "
                "Deine Aufgaben umfassen Erfahrung und Kenntnisse im Bereich "
                "Qualitätsmanagement und Anforderungen.</p>"
            ),
            "remote": True,
            "url": "https://www.arbeitnow.com/jobs/companies/probantica/qualitatsmanagerin-berlin-74117",
            "tags": ["Quality Assurance", "Remote"],
            "location": "Berlin",
            "created_at": 1732200000,
        }
        parsed = scraper._parse_single_item(item, remote_only=True)
        assert parsed is None

    def test_scraper_checks_language_requirement_beyond_first_500_chars(self):
        scraper = ArbeitnowJobScraper()
        long_english_intro = "<p>" + ("We build distributed cloud QA automation pipelines. " * 20) + "</p>"
        item = {
            "slug": "late-german-req-999",
            "company_name": "EuroSaaS",
            "title": "Senior QA Automation Engineer",
            "description": long_english_intro + "<p>Fluency in German is required to collaborate with stakeholders.</p>",
            "remote": True,
            "url": "https://www.arbeitnow.com/jobs/companies/eurosaas/late-german-req-999",
            "tags": ["QA", "Remote"],
            "location": "Europe",
            "created_at": 1732200000,
        }
        assert scraper._parse_single_item(item, remote_only=True) is None

    @pytest.mark.parametrize(
        "url,allowed",
        [
            ("https://www.arbeitnow.com/jobs/companies/acme/qa-1", True),
            ("https://www.arbeitnow.fr/jobs/companies/acme/qa-2", True),
            ("https://www.arbeitnow.de/jobs/companies/acme/qa-3", True),
            ("https://www.arbeitnow.nl/jobs/companies/acme/qa-4", True),
            ("https://evil.example.com/jobs/qa-5", False),
        ],
    )
    def test_regional_arbeitnow_hosts_allowed(self, url, allowed):
        scraper = ArbeitnowJobScraper()
        mock_resp = MagicMock()
        mock_resp.status = 200
        mock_resp.read.return_value = b"<html><body>ok</body></html>"
        mock_resp.__enter__.return_value = mock_resp
        with patch("urllib.request.urlopen", return_value=mock_resp) as mock_open:
            result = scraper._fetch_job_page(url)
        if allowed:
            assert result == "<html><body>ok</body></html>"
            mock_open.assert_called_once()
        else:
            assert result is None
            mock_open.assert_not_called()

    @pytest.mark.parametrize(
        "title,description,location",
        [
            ("Account Executive", "<p>Drive SaaS enterprise sales.</p>", "Remote"),
            ("Quality Control (Affiliate/Support)", "<p>Audit partner SLA and support chats.</p>", "Remote job"),
            ("QA Automation Engineer", "<p>Must be located in the United States only.</p>", "Remote"),
            ("Senior QA Tester", "<p>Wir suchen eine Person mit Erfahrung und Kenntnisse für Aufgaben.</p>", "Remote"),
        ],
    )
    def test_ambiguous_ineligible_items_do_not_fetch_job_page(self, title, description, location):
        scraper = ArbeitnowJobScraper()
        item = {
            "slug": "skip-page-fetch-1",
            "company_name": "Acme Corp",
            "title": title,
            "description": description,
            "remote": True,
            "url": "https://www.arbeitnow.com/jobs/companies/acme/skip-page-fetch-1",
            "location": location,
            "created_at": 1732100000,
        }
        with patch.object(scraper, "_fetch_job_page") as mock_fetch:
            assert scraper._parse_single_item(item, remote_only=True) is None
            mock_fetch.assert_not_called()
