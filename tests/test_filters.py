from pathlib import Path
from unittest.mock import patch, MagicMock
import urllib.error
import pytest
import config
from main import is_hybrid_nearby
from djinni_scraper import is_djinni_country_eligible


class TestHybridNearbyFilter:
    """Tests the geographical distance filter for hybrid positions around Co. Kerry."""

    @pytest.mark.parametrize(
        "location",
        [
            "Cahersiveen, Co. Kerry",
            "Tralee, Kerry, Ireland",
            "Killarney, County Kerry",
            "Dingle, Co Kerry",
            "Killorglin, Kerry",
            "Castleisland, Co. Kerry",
            "Milltown, Kerry",
            "Kenmare, Ireland",
            "Listowel, Kerry",
        ],
    )
    def test_hybrid_nearby_allowed_locations(self, location):
        """Locations within or near Kerry commuting distance must be accepted."""
        assert is_hybrid_nearby(location) is True

    @pytest.mark.parametrize(
        "location",
        [
            "Dublin, Ireland",
            "Galway, Ireland",
            "Limerick, Ireland",
            "Cork, Ireland",  # Removed in commit be57b75
            "London, United Kingdom",
            "Berlin, Germany",
            "Warsaw, Poland",
        ],
    )
    def test_hybrid_nearby_disallowed_locations(self, location):
        """Locations too far from Cahersiveen must be rejected."""
        assert is_hybrid_nearby(location) is False


class TestLinkedInWorkplaceTypeDetection:
    """Tests workplace type categorization (remote, hybrid, onsite, blocked regions)."""

    @pytest.mark.parametrize(
        "description",
        [
            "We are looking for an SDET based in Poland to join our team.",
            "Candidate must currently be living in Germany.",
            "Residents of United Kingdom only.",
            "Remote work is only permitted within France.",
            "This position is strictly for Latam candidates.",
            "Must be resident in Spain with local tax registration.",
        ],
    )
    def test_domestic_country_restrictions_blocked(self, linkedin_scraper, description):
        """Roles requiring residence in a foreign domestic country must be treated as onsite/blocked."""
        detected = linkedin_scraper.detect_workplace_type(
            title="QA Automation Engineer",
            location="European Union",
            description=description,
        )
        assert detected == "onsite"

    @pytest.mark.parametrize(
        "location",
        [
            "Home Based - EMEA",
            "Remote - EMEA",
            "Remote - Global",
        ],
    )
    def test_emea_and_global_remote_locations_detected_as_remote(self, linkedin_scraper, location):
        assert linkedin_scraper.detect_workplace_type(
            title="Senior QA Engineer",
            location=location,
            description="Fully remote software QA engineering role.",
        ) == "remote"

    def test_americas_location_is_blocked_unless_broad_scope(self, linkedin_scraper):
        assert linkedin_scraper.is_location_blocked("Home Based - Americas") is True
        assert linkedin_scraper.is_location_blocked("EMEA, Americas") is False

    @pytest.mark.parametrize(
        "description",
        [
            "This is a pan-European remote role open for all EU residents.",
            "Remote across Europe with flexible B2B contractor agreement.",
            "Work from anywhere in the EU. Candidates worldwide considered.",
            "Remote in Ireland. Flexible hours.",
        ],
    )
    def test_pan_european_and_ireland_remote_allowed(self, linkedin_scraper, description):
        """Explicit pan-European or Ireland-wide remote roles should be recognized as remote."""
        detected = linkedin_scraper.detect_workplace_type(
            title="Senior QA Engineer",
            location="Europe",
            description=description,
        )
        assert detected == "remote"

    @pytest.mark.parametrize(
        "description",
        [
            "Hybrid setup with 2 days a week in the office.",
            "We offer a flexible hybrid working model.",
            "Split between home and office with core office days.",
            "Candidate must be commutable to our office hub.",
            "We will require you to access the office in Dublin 3 x a week, and 2 days remote working from home.",
            "Expectation of 2 days remote and 3 days in office.",
            "Requires attending the office 2 times a week.",
            "Flexible/remote working, Version 1 is understanding of life events.",
            "Employees work in a hybrid mode across all locations.",
        ],
    )
    def test_hybrid_markers_detected(self, linkedin_scraper, description):
        """Hybrid policies and office-day requirements must be classified as hybrid."""
        detected = linkedin_scraper.detect_workplace_type(
            title="SDET",
            location="Kerry, Ireland",
            description=description,
        )
        assert detected == "hybrid"

    @pytest.mark.parametrize(
        "description",
        [
            "Office-based position in Dublin city centre.",
            "100% on-site presence required at our headquarters.",
            "Relocation required to Frankfurt, Germany. Relocation package provided.",
        ],
    )
    def test_onsite_markers_detected(self, linkedin_scraper, description):
        """Explicit on-site requirements must be classified as onsite."""
        detected = linkedin_scraper.detect_workplace_type(
            title="Automation QA",
            location="Dublin",
            description=description,
        )
        assert detected == "onsite"

    @pytest.mark.parametrize(
        "location",
        [
            "Belfast, Northern Ireland, United Kingdom",
            "London, England, United Kingdom",
            "Manchester, United Kingdom",
            "Edinburgh, Scotland, United Kingdom",
            "Berlin, Germany",
        ],
    )
    def test_uk_and_foreign_cities_treated_as_onsite_for_domestic_remote(self, linkedin_scraper, location):
        """Domestic remote roles in UK/foreign cities without pan-European/Ireland remote markers are onsite."""
        detected = linkedin_scraper.detect_workplace_type(
            title="QA Engineer",
            location=location,
            description="We offer remote work for our UK-based team with great benefits.",
        )
        assert detected == "onsite"


    @pytest.mark.parametrize(
        "location,description",
        [
            (
                "Mazowieckie, Poland",
                "Contract Senior QA Automation Engineer – GenAI / LLM | Remote (Europe) | 6–12 Months. Remote, nearshore. ASAP start.",
            ),
            (
                "Warsaw, Mazowieckie, Poland",
                "Fully remote role. Our team is spread across Europe.",
            ),
            (
                "Madrid, Spain",
                "Fully remote. Candidates must be based in the EU (Spain or Portugal).",
            ),
            (
                "Berlin, Germany",
                "b2b contract, remote (europe), nearshore.",
            ),
            (
                "Paris, Île-de-France, France",
                "Work from anywhere in Europe. B2B contractor agreement.",
            ),
            (
                "Lisbon, Portugal",
                "Fully remote worldwide. No office requirement.",
            ),
        ],
    )
    def test_specific_foreign_city_ignores_description_remote_europe_claim(
        self, linkedin_scraper, location, description
    ):
        """A specific foreign city card must NOT be classified as remote only because the
        description mentions Remote (Europe) or similar — LinkedIn Guest API hides the
        Hybrid badge from unauthenticated requests."""
        detected = linkedin_scraper.detect_workplace_type(
            title="QA Automation Engineer",
            location=location,
            description=description,
        )
        assert detected == "onsite"

    @pytest.mark.parametrize(
        "location,description",
        [
            ("European Union", "Remote (Europe). B2B contractor agreement."),
            ("European Economic Area", "Work from anywhere in Europe."),
            ("Europe", "b2b contract, remote (europe), nearshore."),
            ("Worldwide", "Fully remote worldwide."),
            ("Remote", "Fully remote worldwide. Work from anywhere."),
            ("Ireland", "b2b contractor, remote (europe)."),
        ],
    )
    def test_broad_location_with_international_remote_description_still_passes(
        self, linkedin_scraper, location, description
    ):
        """Broad card locations (Europe, EEA, Worldwide, etc.) paired with
        international remote description phrases must still resolve to remote."""
        detected = linkedin_scraper.detect_workplace_type(
            title="QA Automation Engineer",
            location=location,
            description=description,
        )
        assert detected == "remote"


    @pytest.mark.parametrize(
        "title,location,description",
        [
            (
                "Senior QA Manager",
                "Germany",
                "Candidates must be based in the European Union. Work fully remote from wherever you do your "
                "best work, or drop into our modern Berlin office whenever you like.",
            ),
            ("QA Engineer", "Warsaw, Mazowieckie, Poland", "Fully remote role open to candidates anywhere in Europe."),
            ("Senior QA Engineer - Europe (M/W/D)", "Lisbon, Portugal", "We'll support you working remotely."),
        ],
    )
    def test_explicit_europe_wide_remote_role_passes_under_a_foreign_city(
        self, linkedin_scraper, title, location, description
    ):
        assert linkedin_scraper.detect_workplace_type(title, location, description) == "remote"

    @pytest.mark.parametrize(
        "title,description",
        [
            ("Senior QA Engineer - Europe", "Hybrid role, two days in the office. Remote work on other days."),
            ("Senior QA Engineer - Europe", "Remote work is only possible within Germany."),
            ("QA Engineer (EU citizenship required)", "This is a remote position."),
        ],
    )
    def test_europe_in_title_does_not_override_other_limits(self, linkedin_scraper, title, description):
        assert linkedin_scraper.detect_workplace_type(title, "Berlin, Germany", description) != "remote"

    @pytest.mark.parametrize("location", ["Greater Dublin", "Cork Metropolitan Area", "Galway"])
    def test_irish_area_without_the_country_counts_as_ireland(self, linkedin_scraper, location):
        assert linkedin_scraper.has_eligible_remote_scope(location)
        assert linkedin_scraper.detect_workplace_type("QA Engineer", location, "This is a remote position.") == "remote"
        assert linkedin_scraper.detect_workplace_type("QA Engineer", location, "Join our team.") == "onsite"

    @pytest.mark.parametrize("location", ["Dublin, OH", "Dublin, California, United States", "Waterford, MI"])
    def test_american_towns_with_irish_names_stay_blocked(self, linkedin_scraper, location):
        assert linkedin_scraper.is_location_blocked(location)

    def test_mentioning_the_dublin_office_is_not_an_office_requirement(self, linkedin_scraper):
        detect = linkedin_scraper.detect_workplace_type
        assert detect("QA Engineer", "Ireland", "Fully remote. Visit our Dublin office if you like.") == "remote"
        assert detect("QA Engineer", "Ireland", "Remote work policy. Based in our Dublin office.") == "onsite"
        assert detect("QA Engineer", "Ireland", "Remote work allowed after 6 months in office.") == "onsite"


class TestDjinniCountryEligibility:
    """Tests geographic applicant restrictions from Djinni JSON-LD."""

    def test_open_worldwide_when_no_restrictions(self):
        """Jobs with empty applicant countries/regions are open worldwide."""
        job = {"applicant_countries": [], "applicant_regions": []}
        assert is_djinni_country_eligible(job) is True

    def test_allowed_when_europe_or_worldwide_in_regions(self):
        """Jobs allowing Europe or Worldwide regions should accept candidates in Ireland."""
        job = {"applicant_countries": ["PL"], "applicant_regions": ["Europe"]}
        assert is_djinni_country_eligible(job) is True

    def test_allowed_when_ireland_explicitly_included(self):
        """Jobs listing IE/Ireland in country codes must be accepted."""
        job = {"applicant_countries": ["IE", "GB"], "applicant_regions": []}
        assert is_djinni_country_eligible(job) is True

    def test_rejected_when_restricted_to_other_countries(self):
        """Jobs restricted to specific other countries must be rejected for candidate in Ireland."""
        job = {"applicant_countries": ["UA", "PL"], "applicant_regions": []}
        assert is_djinni_country_eligible(job) is False


class TestQATitleFilter:
    """Tests title validation ensuring developer, DevOps, PM, etc. positions are rejected."""

    @pytest.mark.parametrize(
        "title",
        [
            "Software Engineer, Backend - Engineering Operations",
            "Senior Backend Developer",
            "Frontend Engineer (React / TypeScript)",
            "DevOps Engineer",
            "Site Reliability Engineer (SRE)",
            "Full Stack Developer (Java + Vue)",
            "Data Engineer - ETL / Pipelines",
            "Product Manager - Core Platform",
            "Scrum Master / Agile Coach",
            "Engineering Operations Specialist",
            "Java Developer",
            "Cloud Infrastructure Architect",
            "Backend Developer (TDD)",
            "Software Engineer, Backend (Unit Testing)",
            "PLC Automation Engineer",
            "Compliance Lead, Testing",
            "Compliance Testing Analyst",
            "Audit Manager - Financial & Controls Testing",
            "SOX Testing Lead",
            "Regulatory Reporting & Testing Analyst",
            "Penetration Tester / Security Consultant",
            "Clinical Testing Coordinator",
            "Materials Testing Technician",
            "A/B Testing Specialist",
            "PAT Testing Engineer",
            "Non-Destructive Testing (NDT) Inspector",
            "Quality Assurance Rater - Spanish speakers in Spain",
            "Quality Assurance Rater - German speakers in Germany",
            "QA Rater - French speakers in France",
        ],
    )
    def test_non_qa_titles_rejected(self, linkedin_scraper, title):
        """Pure developer, ops, management, compliance, and non-software testing titles must be rejected."""
        assert linkedin_scraper.is_qa_title(title) is False

    @pytest.mark.parametrize(
        "title",
        [
            "QA Analyst",
            "QA Engineer",
            "Senior QA Engineer",
            "SDET",
            "Senior SDET",
            "Software Development Engineer in Test (SDET)",
            "Software Engineer in Test",
            "Test Automation Engineer",
            "Automation QA Lead",
            "Manual QA Tester",
            "Software Tester",
            "Quality Assurance Engineer",
            "Lead Quality Engineer",
            "Performance Test Engineer",
            "QA / Automation Engineer",
            "Backend QA Automation Engineer",
            "AQA Engineer (Python)",
            "SQA Specialist",
            "Automation Engineer",
        ],
    )
    def test_valid_qa_titles_accepted(self, linkedin_scraper, title):
        """Legitimate QA, SDET, Tester, and Quality Engineering titles must be accepted."""
        assert linkedin_scraper.is_qa_title(title) is True

    @pytest.mark.parametrize(
        "title",
        [
            "Application Support Engineer",
            "Production Support Analyst (FinTech)",
            "Technical Support Engineer",
            "L2 Technical Support Engineer",
            "Software Support Analyst",
            "API Support Engineer",
            "Cloud Support Engineer",
            "Systems Support Specialist",
            "IT Support Specialist",
            "UAT Analyst",
            "UAT Lead",
            "User Acceptance Testing Coordinator",
            "Software Validation Engineer",
            "Verification and Validation Engineer",
            "API Integration Engineer",
            "Build and Release Engineer",
            "CI/CD Engineer",
            "TestOps Engineer",
            "Data Migration Analyst",
            "Data Quality Analyst",
            "Virtualization Engineer",
            "Storage Support Engineer",
            "Technical Systems Analyst",
            "SaaS Implementation Specialist",
            "SOC Analyst",
            "L1 Security Operations Analyst",
            "Junior Cybersecurity Analyst",
            "Information Security Analyst",
            "IAM Analyst",
            "Application Security QA Engineer",
            "Security Support Engineer",
            "Network Security Analyst",
            "Vulnerability Management Analyst",
        ],
    )
    def test_adjacent_cv_aligned_titles_accepted_when_enabled(self, linkedin_scraper, monkeypatch, title):
        """Adjacent technical roles matching the candidate's CV pass when ENABLE_ADJACENT_ROLES is True."""
        monkeypatch.setattr(config, "ENABLE_ADJACENT_ROLES", True)
        assert linkedin_scraper.is_qa_title(title) is True

    @pytest.mark.parametrize(
        "title",
        [
            "Customer Support Specialist",
            "Sales Support Analyst",
            "Manufacturing Production Support Engineer",
            "Video Production Support Engineer",
            "Release Manager",
            "DevOps Engineer",
            "Compliance Testing Analyst",
            "Data Quality Rater",
            "Clinical Application Support Specialist",
            "Physical Security Officer",
            "Security Guard",
            "Network Security Architect",
            "Compliance Security Auditor",
        ],
    )
    def test_non_tech_or_unrelated_adjacent_titles_rejected(self, linkedin_scraper, monkeypatch, title):
        """Non-technical, manufacturing, compliance, and excluded management roles must stay rejected."""
        monkeypatch.setattr(config, "ENABLE_ADJACENT_ROLES", True)
        assert linkedin_scraper.is_qa_title(title) is False

    def test_adjacent_roles_can_be_disabled_by_flag(self, linkedin_scraper, monkeypatch):
        """Setting ENABLE_ADJACENT_ROLES = False restores strict QA/SDET-only filtering."""
        monkeypatch.setattr(config, "ENABLE_ADJACENT_ROLES", False)
        assert linkedin_scraper.is_qa_title("Application Support Engineer") is False
        assert linkedin_scraper.is_qa_title("UAT Analyst") is False
        assert linkedin_scraper.is_qa_title("QA Engineer") is True


class TestLinkedInRateLimitAndTuning:
    """Tests rate limit 429 backoff handling and configuration limit tuning."""

    @patch("time.sleep", return_value=None)
    @patch("urllib.request.urlopen")
    def test_rate_limit_sets_flag_and_retries(self, mock_urlopen, mock_sleep, linkedin_scraper):
        mock_resp_429 = urllib.error.HTTPError(
            url="http://test", code=429, msg="Too Many Requests", hdrs={}, fp=None
        )
        mock_resp_200 = MagicMock()
        mock_resp_200.status = 200
        mock_resp_200.read.return_value = b"<html>OK</html>"
        mock_resp_200.__enter__.return_value = mock_resp_200

        mock_urlopen.side_effect = [mock_resp_429, mock_resp_200]

        res = linkedin_scraper._make_request("http://test", max_retries=1)
        assert res == "<html>OK</html>"
        assert mock_sleep.called
        assert mock_urlopen.call_count == 2
        assert linkedin_scraper.last_hit_rate_limit is False

    @patch("time.sleep", return_value=None)
    @patch("urllib.request.urlopen")
    def test_exhausted_retries_returns_none_and_flags_rate_limit(self, mock_urlopen, mock_sleep, linkedin_scraper):
        mock_resp_429 = urllib.error.HTTPError(
            url="http://test", code=429, msg="Too Many Requests", hdrs={}, fp=None
        )
        mock_urlopen.side_effect = mock_resp_429

        res = linkedin_scraper._make_request("http://test", max_retries=1)
        assert res is None
        assert linkedin_scraper.last_hit_rate_limit is True

    @patch("linkedin_scraper.LinkedInJobScraper._make_request", return_value=None)
    def test_search_jobs_respects_default_limit(self, mock_make_req, linkedin_scraper):
        jobs = linkedin_scraper.search_jobs("SDET")
        assert jobs == []
        assert mock_make_req.called

    @patch("linkedin_scraper.time.sleep", return_value=None)
    @patch("linkedin_scraper.LinkedInJobScraper._make_request")
    def test_search_jobs_can_limit_a_query_to_one_page(self, mock_make_req, mock_sleep, linkedin_scraper):
        cards = []
        for job_id in range(100, 105):
            cards.append(
                f'<li><div class="base-card" data-entity-urn="urn:li:jobPosting:{job_id}">'
                '<h3 class="base-search-card__title">QA Engineer</h3>'
                '<h4 class="base-search-card__subtitle"><a>Example Ltd</a></h4>'
                '<span class="job-search-card__location">Ireland</span>'
                f'<a class="base-card__full-link" href="https://www.linkedin.com/jobs/view/{job_id}"></a>'
                '</div></li>'
            )
        mock_make_req.return_value = "<ul>" + "".join(cards) + "</ul>"

        jobs = linkedin_scraper.search_jobs("QA Engineer", limit=6, max_pages=1)

        assert len(jobs) == 5
        mock_make_req.assert_called_once()

    @patch("linkedin_scraper.time.sleep", return_value=None)
    @patch("linkedin_scraper.LinkedInJobScraper._make_request")
    def test_search_jobs_fetches_two_pages_and_keeps_page1_if_page2_rate_limits(
        self, mock_make_req, mock_sleep, linkedin_scraper
    ):
        def make_page(start_id: int) -> str:
            cards = [
                f'<li><div class="base-card" data-entity-urn="urn:li:jobPosting:{jid}">'
                '<h3 class="base-search-card__title">QA Engineer</h3>'
                '<h4 class="base-search-card__subtitle"><a>Example Ltd</a></h4>'
                '<span class="job-search-card__location">Europe</span>'
                f'<a class="base-card__full-link" href="https://www.linkedin.com/jobs/view/{jid}"></a>'
                '</div></li>'
                for jid in range(start_id, start_id + 10)
            ]
            return "<ul>" + "".join(cards) + "</ul>"

        mock_make_req.side_effect = [make_page(100), make_page(200)]
        jobs = linkedin_scraper.search_jobs("QA Engineer", limit=20, max_pages=2)
        assert len(jobs) == 20
        assert mock_make_req.call_count == 2
        mock_sleep.assert_called_once()

        mock_make_req.reset_mock()
        mock_sleep.reset_mock()
        mock_make_req.side_effect = [make_page(300), None]
        partial_jobs = linkedin_scraper.search_jobs("QA Engineer", limit=20, max_pages=2)
        assert [job["id"] for job in partial_jobs] == [str(j) for j in range(300, 310)]
        assert mock_make_req.call_count == 2


class TestPolishDomesticFiltering:
    """Tests filtering out Polish-domestic job titles and Polish language requirements."""

    @pytest.mark.parametrize(
        "title",
        [
            "Tester Manualny (k/m)",
            "Senior Tester Automatyzujący",
            "QA Engineer (osoba na stanowisku QA Engineera)",
            "Specjalista ds. Testów Penetracyjnych - Pentester MID (k/m)",
            "Senior QA Engineer (m/k)",
            "Inżynier Testów Oprogramowania",
        ],
    )
    def test_polish_domestic_titles_rejected(self, title):
        from config import is_polish_domestic_title
        assert is_polish_domestic_title(title) is True

    @pytest.mark.parametrize(
        "title",
        [
            "Senior QA Engineer",
            "SDET",
            "QA Automation Engineer (Java)",
            "Quality Assurance Analyst",
            "Test Automation Engineer",
            "Lead QA Specialist",
        ],
    )
    def test_international_titles_accepted(self, title):
        from config import is_polish_domestic_title
        assert is_polish_domestic_title(title) is False

    def test_nofluff_polish_language_tile_detection(self):
        from nofluff_scraper import has_polish_language_tile
        # Polish language tile formats
        assert has_polish_language_tile({"values": [{"value": "pl", "type": "jobLanguage"}]}) is True
        assert has_polish_language_tile({"values": [{"value": "pl"}]}) is True
        assert has_polish_language_tile({"values": [{"value": "Polish"}]}) is True
        # English only or tech tiles
        assert has_polish_language_tile({"values": [{"value": "en", "type": "jobLanguage"}]}) is False
        assert has_polish_language_tile({"values": [{"value": "Java"}, {"value": "Selenium"}]}) is False
        assert has_polish_language_tile({}) is False

    def test_justjoin_polish_language_requirement_detection(self):
        from justjoin_scraper import has_polish_language_requirement
        # Polish language requirement formats
        assert has_polish_language_requirement([{"code": "pl", "level": "B2"}]) is True
        assert has_polish_language_requirement([{"code": "en", "level": "C1"}, {"code": "pl", "level": "B2"}]) is True
        # English only
        assert has_polish_language_requirement([{"code": "en", "level": "C1"}]) is False
        assert has_polish_language_requirement([]) is False
        assert has_polish_language_requirement(None) is False


class TestLanguageWhitelistFilter:
    """Tests the language whitelist filter that blocks non-English language requirements."""

    def test_justjoin_german_language_blocked(self):
        """JustJoin offers requiring German should be blocked."""
        from justjoin_scraper import has_non_allowed_language_requirement
        assert has_non_allowed_language_requirement(
            [{"code": "en", "level": "B2"}, {"code": "de", "level": "B2"}],
            allowed_codes=["en", "english"],
        ) is True

    def test_justjoin_french_language_blocked(self):
        """JustJoin offers requiring French should be blocked."""
        from justjoin_scraper import has_non_allowed_language_requirement
        assert has_non_allowed_language_requirement(
            [{"code": "fr", "level": "B2"}],
            allowed_codes=["en", "english"],
        ) is True

    def test_justjoin_english_only_allowed(self):
        """JustJoin offers requiring only English should pass."""
        from justjoin_scraper import has_non_allowed_language_requirement
        assert has_non_allowed_language_requirement(
            [{"code": "en", "level": "C1"}],
            allowed_codes=["en", "english"],
        ) is False

    def test_justjoin_no_languages_allowed(self):
        """JustJoin offers with no language requirements should pass."""
        from justjoin_scraper import has_non_allowed_language_requirement
        assert has_non_allowed_language_requirement([], allowed_codes=["en", "english"]) is False
        assert has_non_allowed_language_requirement(None, allowed_codes=["en", "english"]) is False

    def test_justjoin_polish_blocked_by_whitelist(self):
        """Polish should also be caught by the whitelist filter (not just the legacy blacklist)."""
        from justjoin_scraper import has_non_allowed_language_requirement
        assert has_non_allowed_language_requirement(
            [{"code": "pl", "level": "B2"}],
            allowed_codes=["en", "english"],
        ) is True

    def test_justjoin_spanish_and_english_blocked(self):
        """JustJoin offers requiring Spanish + English: Spanish should trigger block."""
        from justjoin_scraper import has_non_allowed_language_requirement
        assert has_non_allowed_language_requirement(
            [{"code": "en", "level": "B2"}, {"code": "es", "level": "B1"}],
            allowed_codes=["en", "english"],
        ) is True

    def test_nofluff_german_language_tile_blocked(self):
        """NoFluff offers requiring German via tiles should be blocked."""
        from nofluff_scraper import has_non_allowed_language_tile
        assert has_non_allowed_language_tile(
            {"values": [{"value": "de", "type": "jobLanguage"}]},
            allowed_codes=["en", "english"],
        ) is True

    def test_nofluff_english_tile_allowed(self):
        """NoFluff offers requiring only English via tiles should pass."""
        from nofluff_scraper import has_non_allowed_language_tile
        assert has_non_allowed_language_tile(
            {"values": [{"value": "en", "type": "jobLanguage"}]},
            allowed_codes=["en", "english"],
        ) is False

    def test_nofluff_no_language_tiles_allowed(self):
        """NoFluff offers with no language tiles should pass."""
        from nofluff_scraper import has_non_allowed_language_tile
        assert has_non_allowed_language_tile({}, allowed_codes=["en", "english"]) is False
        assert has_non_allowed_language_tile(
            {"values": [{"value": "Java"}, {"value": "Selenium"}]},
            allowed_codes=["en", "english"],
        ) is False

    def test_nofluff_french_language_tile_blocked(self):
        """NoFluff offers requiring French via tiles should be blocked."""
        from nofluff_scraper import has_non_allowed_language_tile
        assert has_non_allowed_language_tile(
            {"values": [{"value": "fr", "type": "jobLanguage"}]},
            allowed_codes=["en", "english"],
        ) is True

    @pytest.mark.parametrize(
        "text",
        [
            "Quality Assurance Rater - Spanish speakers in Spain",
            "German speakers required for evaluation project",
            "excellent communication skills in Spanish & English",
        ],
    )
    def test_text_language_requirement_blocks_plural_speakers_and_skills(self, text):
        assert config.has_non_allowed_language_requirement(text) is True

    def test_text_language_requirement_allows_english_communication_skills(self):
        assert config.has_non_allowed_language_requirement(
            "Senior SDET with excellent communication skills in English."
        ) is False


class TestGeoBlockedLocations:
    """Tests location blocking against US domestic, Latam, APAC, etc."""

    @pytest.mark.parametrize(
        "location",
        [
            "Remote US",
            "US Remote",
            "Remote, US",
            "Remote (US)",
            "Remote - US",
            "United States",
            "Remote - United States",
            "Remote, USA",
            "San Francisco, CA, US",
            "Austin, TX, US",
            "Remote - California",
            "Remote - Canada",
            "Remote Brazil",
            "India (Remote)",
            "Remote - Latam",
            "Remote - APAC",
            "Hong Kong",
            "Remote (Hong Kong)",
            "Asia",
            "Remote - Asia",
            "North America",
        ],
    )
    def test_incompatible_locations_blocked(self, linkedin_scraper, location):
        """Domestic US and other non-European remote locations must be blocked."""
        assert linkedin_scraper.is_location_blocked(location) is True

    @pytest.mark.parametrize(
        "location",
        [
            "Ireland",
            "Remote (Ireland)",
            "Dublin, Ireland",
            "Remote - Europe",
            "Remote - EMEA",
            "Home Based - EMEA",
            "Worldwide",
            "Anywhere",
            "Remote (UK & Ireland)",
            "Remote",
        ],
    )
    def test_compatible_locations_allowed(self, linkedin_scraper, location):
        """Ireland and broad Europe/EMEA/Worldwide locations must not be blocked."""
        assert linkedin_scraper.is_location_blocked(location) is False

    @pytest.mark.parametrize("location", ["UK", "Remote (UK)", "London, United Kingdom", "Northern Ireland"])
    def test_uk_only_locations_blocked_for_candidate_in_ireland(self, linkedin_scraper, location):
        assert linkedin_scraper.is_location_blocked(location) is True

    def test_linkedin_search_does_not_target_uk_only(self):
        assert "United Kingdom" not in config.TARGET_LOCATIONS


class TestDescriptionStopPatterns:
    """Tests detection of domestic US salary disclosures and regional restrictions in description."""

    @pytest.mark.parametrize(
        "text",
        [
            "USA base pay range (CA, WA, NY, NJ, CT) per year: $130,000 - $180,000",
            "base pay range (all other U.S. states) per year: $115,000 - $165,000",
            "This position is strictly for Latam candidates.",
            "Remote work is only permitted within the US.",
            "Candidates must be living in the US.",
            "Work authorization in the United States is required.",
            "Qualified candidates must be a U.S. Person, defined as a U.S. citizen or lawful permanent resident.",
            "This fully remote role is for UK candidates only.",
            "For positions based in San Francisco or Los Angeles: Affirm considers qualified applicants.",
            "Resident in Spain for the last 5 consecutive years.",
        ],
    )
    def test_incompatible_descriptions_blocked(self, linkedin_scraper, text):
        """Descriptions with domestic US salary grids or US/Latam residency rules must be blocked."""
        assert linkedin_scraper.is_description_blocked(text) is True

    @pytest.mark.parametrize(
        "text",
        [
            "We offer competitive salary for top SDETs across Europe.",
            "Remote role open to candidates in Ireland and the UK.",
            "Candidates worldwide considered. Flexible B2B contractor contract.",
            "Visa sponsorship is not available for this role. Candidates must have Stamp 4 or EU citizenship.",
            "Resident in Ireland for the last 5 years.",
        ],
    )
    def test_compatible_descriptions_allowed(self, linkedin_scraper, text):
        """European, Ireland, and global contractor descriptions must not be blocked."""
        assert linkedin_scraper.is_description_blocked(text) is False

    def test_country_only_locations_block_even_when_b2b_contract_is_remote(self, linkedin_scraper):
        """A B2B contract does not make a role eligible when its listed hiring countries exclude Ireland."""
        description = (
            "We are looking for a Middle QA Automation Engineer. B2B contract; "
            "Overlap: CET business hours; Locations: Poland, Portugal, Serbia, Croatia."
        )
        assert linkedin_scraper.is_description_blocked(description) is True
        assert linkedin_scraper.detect_workplace_type(
            title="Middle QA Automation Engineer",
            location="Poland",
            description=description,
        ) == "onsite"

    @pytest.mark.parametrize(
        "location_list",
        ["Ireland, Poland", "Europe, Portugal", "EU, Serbia", "Worldwide, Croatia"],
    )
    def test_locations_including_ireland_or_a_wider_region_are_allowed(self, linkedin_scraper, location_list):
        """Explicitly eligible Ireland, Europe, EU, or worldwide lists remain candidates for remote work."""
        assert linkedin_scraper.is_description_blocked(f"Locations: {location_list}.") is False

    @pytest.mark.parametrize(
        "text",
        [
            "Location: Remote",
            "Location: Fully Remote\nNegotiable salary",
            "Location: 100% remote. We are a distributed team.",
            "Location:\nRemote\nAbout us",
            "Job location: Fully remote Employment type: Full-time",
        ],
    )
    def test_bare_remote_location_label_is_not_a_country_restriction(self, linkedin_scraper, text):
        """A remote label that names no country must not hide the role."""
        assert linkedin_scraper.is_description_blocked(text) is False
        assert linkedin_scraper.detect_workplace_type("QA Engineer", "Remote", text) == "remote"

    @pytest.mark.parametrize(
        "text",
        [
            "Location: Remote Poland",
            "Location: Remote, US",
            "Location: Remote - Germany",
            "Location: Remote (UK)",
            "Location: Fully remote US. Apply now",
            "Location: Remote Poland Employment type: Full-time",
            "Location: Remote. Must be based in Poland",
            "Location: Berlin, Germany",
        ],
    )
    def test_remote_location_label_with_a_country_still_blocks(self, linkedin_scraper, text):
        """Naming an ineligible country after the remote label still blocks the role."""
        assert linkedin_scraper.is_description_blocked(text) is True

    @pytest.mark.parametrize(
        "text",
        [
            "Candidates must be based in the European Union.",
            "You must be located in the EEA.",
            "You must be based in an EU country.",
            "You must be based in EMEA.",
            "Candidates must be based in Cork, Ireland.",
            "This role is based in the Republic of Ireland.",
            "You must be based in the UK or Ireland.",
            "Must currently reside in Australia, Canada, Ireland or New Zealand.",
            "You must be based in the UK or EU.",
            "Location: Remote Responsibilities - Design and maintain automated tests",
            "Location: Remote Time Zone: 4 hours daily overlap",
            "Location: Remote - Full-time contract",
            "Location: This is a globally remote role. The role entails",
            "Location: This is a remote role, we have teams in all time zones.",
            "Location : This job ad is open to candidates in select countries who are comfortable in a fully remote "
            "setup. Countries we are considering consist of Argentina, Brazil, Canada, India, Ireland or Spain.",
            "We are looking for a Senior QA Engineer for full-time remote work. We build products. "
            "Our team includes people living in different countries.",
            "We are looking for a QA Engineer. Our headquarters is located in the San Francisco Bay Area.",
            "The offer is available from: Europe, European Union, EMEA This is a remote position",
            "The offer is available from: Europe, European Union, EMEA, Ireland We are hiring",
            "The offer is available from: Europe, European Union, EMEA, Germany, Ireland We are hiring",
            "The offer is available from: European Union, United Kingdom We are hiring",
            "The offer is available from: Europe, EMEA, Latin America We are hiring",
        ],
    )
    def test_eligible_places_and_company_facts_are_not_foreign_restrictions(self, linkedin_scraper, text):
        """Ireland, EU-wide scopes, bare remote labels and company locations must not hide a role."""
        assert linkedin_scraper.is_description_blocked(text) is False
        assert linkedin_scraper.detect_workplace_type("QA Engineer", "Europe", f"Fully remote. {text}") == "remote"

    @pytest.mark.parametrize(
        "text",
        [
            "You must be based in the UK.",
            "Candidates must be based in Northern Ireland.",
            "Are you a tester based in Central or Eastern Europe?",
            "You must be based in Germany and able to travel across Europe.",
            "You must be based in Poland and EU work rights are required.",
            "The position is open to candidates currently based in Poland",
            "We are looking for a Senior Application Tester – Selenium & Katalon based in Switzerland.",
            "We are looking for a Middle Test Engineer in Ukraine.",
            "This a Full Remote job, the offer is available from: Europe, European Union, EMEA, Germany Companion Group is",
            "The offer is available from: Europe, EMEA, United Kingdom We are hiring",
            "Full-time, full remote from Ukraine or Poland, Central European working hours.",
            "Location: This is a remote role in Germany.",
            "Location : This job is open to candidates in select countries in a fully remote setup. "
            "Countries we are considering consist of Argentina, Brazil, Poland or Spain.",
        ],
    )
    def test_foreign_only_restrictions_still_block(self, linkedin_scraper, text):
        assert linkedin_scraper.is_description_blocked(text) is True

    @pytest.mark.parametrize(
        "title,location,description,expected",
        [
            ("QA Tester", "European Economic Area", "A remote and flexible working schedule.", "remote"),
            ("Test Engineer (Remote)", "Home Based - Americas; Home based - EMEA",
             "Colleagues in 75+ countries and very few office-based roles.", "remote"),
            ("Data QA Engineer (Remote)", "Europe", "You will review hybrid AI-human projects.", "remote"),
            ("QA Engineer (Remote)", "Europe", "You will test hybrid cloud products.", "remote"),
            ("Lead Hybrid QA Engineer", "European Union",
             "A remote first company. You act as a Hybrid QA Lead with skills in both Manual and Automation.", "remote"),
            ("QA Engineer", "Europe", "Fully remote. You own quality not only in testing but also in delivery.", "remote"),
            ("QA Engineer", "Europe", "Fully remote from anywhere in Europe.", "remote"),
            ("Hybrid QA Engineer", "European Union", "Remote-friendly, manual testing.", "hybrid"),
            ("QA Engineer", "Ireland", "This is an office-based role in Dublin.", "onsite"),
            ("QA Engineer", "Europe", "Fully remote, only in Germany.", "onsite"),
        ],
    )
    def test_office_and_hybrid_words_outside_the_work_format(
        self, linkedin_scraper, title, location, description, expected
    ):
        assert linkedin_scraper.detect_workplace_type(title, location, description) == expected

    @pytest.mark.parametrize(
        "text,expected",
        [
            ("Nice to have: IoT experience. Degree in Engineering. German language skills. AWS", False),
            ("What makes you stand out Knowledge of console certification requirements German language skills for localisation testing", False),
            ("Fluent English (Lithuanian language is a plus)", False),
            ("Speaking German would be an advantage.", False),
            ("Fluent German is a must, English is a plus.", True),
            ("Playwright is nice to have. Fluent German.", True),
            ("Nice to have: Docker. Requirements: fluent German", True),
            ("Nice to have: Docker. German language is required", True),
            ("German is a plus. Native Polish speaker.", True),
            ("Proficient in Arabic and English. Nice to have ISTQB certification.", True),
        ],
    )
    def test_optional_language_is_not_a_requirement(self, text, expected):
        assert config.has_non_allowed_language_requirement(text) is expected

    @pytest.mark.parametrize(
        "text,expected",
        [
            # Contrader Italian Test Automation Engineer (LinkedIn 4504272032)
            (
                "Test Automation Engineer Sei un/a Test Automation Engineer pronto/a a nuove sfide? "
                "Allora continua a leggere, perché ti stiamo cercando per un'opportunità di carriera "
                "presso un'azienda partner. Le responsabilità Progettare, sviluppare e mantenere test "
                "automatici e relative test suite; Sviluppare e manutenere test suite e custom libraries "
                "in Python e Robot Framework; Ottima conoscenza della lingua italiana (almeno livello C1).",
                True,
            ),
            # German description with English title
            (
                "QA Automation Engineer Wir suchen eine erfahrene Persönlichkeit für die Entwicklung "
                "und Pflege unserer automatisierten Tests. Deine Aufgaben umfassen die Zusammenarbeit "
                "mit dem Team, gute Kenntnisse in Python und Erfahrung mit CI/CD sowie Anforderungen "
                "für das Profil und unser Angebot.",
                True,
            ),
            # French description with English title
            (
                "QA Engineer Nous recherchons un ingénieur pour rejoindre notre équipe et assurer "
                "la qualité des développements avec des outils modernes. Vous avez une expérience "
                "dans les tests automatisés, la connaissance de Python et une bonne maîtrise des "
                "missions pour ce poste.",
                True,
            ),
            # Normal English description
            (
                "Test Automation Engineer We are looking for an experienced QA engineer to join our "
                "remote team. You will work with Python, Playwright, and CI/CD pipelines to ensure "
                "product quality. Required skills include API testing, REST, Git, and strong "
                "communication ability.",
                False,
            ),
            # English description with a short foreign company tagline must pass
            (
                "Test Automation Engineer We are looking for an experienced QA engineer to join our "
                "remote team. You will work with Python, Playwright, and CI/CD pipelines to ensure "
                "product quality. Required skills include API testing, REST, Git, and strong "
                "communication ability. About us: Wir sind ein innovatives Unternehmen.",
                False,
            ),
            # Short title/blurb must not trigger heuristic
            ("Test Automation Engineer Python", False),
            # Ukrainian description must pass (Djinni/DOU)
            (
                "QA Automation Engineer Шукаємо досвідченого спеціаліста для автоматизації тестування "
                "веб-додатків на Python та Playwright. Повна віддалена робота, гнучкий графік, "
                "конкурентна компенсація, робота в міжнародній команді над цікавим продуктом.",
                False,
            ),
        ],
    )
    def test_non_english_description_detection(self, text, expected):
        assert config.has_non_allowed_language_requirement(text) is expected

    @pytest.mark.parametrize(
        "title,expected",
        [
            ("Lead Automation QC (Java)", True),
            ("QC Manual Tester", True),
            ("Junior QC Engineer", True),
            ("Software Engineer - Montreal, QC", False),
            ("QC Microbiology Lab Technician", False),
            ("QC Analyst", False),
        ],
    )
    def test_qc_titles_need_a_software_testing_word(self, linkedin_scraper, title, expected):
        assert linkedin_scraper.is_qa_title(title) is expected

    def test_quality_enablement_engineer_is_a_qa_title(self, linkedin_scraper):
        assert linkedin_scraper.is_qa_title("Quality Enablement Engineer") is True

    def test_ai_training_gigs_are_not_software_qa(self, linkedin_scraper):
        check = linkedin_scraper.is_non_software_quality_evaluation_role
        assert check("Audiobook QA Specialist - English", "")
        assert check("Electrical Engineering QA Reviewer", "")
        assert not check("QA Engineer", "Work with our QA reviewers on test plans.")

    @pytest.mark.parametrize(
        "title,expected",
        [
            ("Quality Engineering Lead", True),
            ("Technical Staff Member – Quality Engineering (Remote)", True),
            ("Test Automation Platform Engineer", True),
            ("Platform Engineer", False),
            ("Test Automation Engineer with German language", False),
            ("Regulatory Test Automation Lead", False),
        ],
    )
    def test_quality_engineering_and_test_platform_titles(self, linkedin_scraper, title, expected):
        assert linkedin_scraper.is_qa_title(title) is expected
        assert linkedin_scraper.is_qa_title("Sales Enablement Specialist") is False

    @pytest.mark.parametrize("text", [
        "Fully remote. Must work US Pacific hours, 9am-5pm PST.",
        "Must be able to work PST hours",
        "You will be required to work EST business hours",
        "Candidates must be available during US business hours.",
        "Working hours: 9 a.m. to 5 p.m. EST",
        "Working hours: 9:00-17:00 EST (UTC-5)",
        "You must overlap at least 6 hours with EST.",
        "6+ hours of overlap with US Eastern",
        "At least 5 hours overlap with Pacific Time is required",
    ])
    def test_us_working_day_is_blocked(self, linkedin_scraper, text):
        assert linkedin_scraper.is_description_blocked(text) is True

    @pytest.mark.parametrize("text", [
        "At least 4 hours of overlap with Eastern Time",
        "6 hours overlap with EST preferred",
        "Working hours: 9-18 CET or 9-17 EST",
        "Working hours: 9-17 Central European Time",
        "Must work US or EU hours; European hours are fine",
        "Working hours: 10-19 (Kyiv time). Contact us",
        "Join us! Shift: 8 hours. Contact us",
        "You will work with our US team. Flexible hours.",
        "Company est. 2010. Working hours: 40 per week. Offices in Eastern Europe",
    ])
    def test_workable_overlap_and_european_hours_pass(self, linkedin_scraper, text):
        assert linkedin_scraper.is_description_blocked(text) is False


class TestLinkedInRotationAndDetailGuards:
    """Tests interleaved rotation ordering and 429 / cap guards on detail fetches."""

    def test_rotation_interleaves_regions_across_keyword_groups(self):
        from main import build_linkedin_rotation_queries

        queries = build_linkedin_rotation_queries(
            ["Ireland", "Europe", "Worldwide"],
            ["kw1", "kw2"],
        )
        assert queries == [
            ("Ireland", "kw1"),
            ("Europe", "kw1"),
            ("Worldwide", "kw1"),
            ("Ireland", "kw2"),
            ("Europe", "kw2"),
            ("Worldwide", "kw2"),
        ]

    def test_configured_linkedin_rotation_favours_ireland_and_europe(self):
        from collections import Counter

        from main import build_linkedin_rotation_queries

        queries = build_linkedin_rotation_queries(
            config.LINKEDIN_REGION_SCHEDULE,
            config.SEARCH_KEYWORDS,
        )
        assert len(queries) == 12
        for half in (queries[:6], queries[6:]):
            assert Counter(loc for loc, _ in half) == {"Ireland": 3, "Europe": 2, "Worldwide": 1}
        assert set(config.LINKEDIN_REGION_SCHEDULE) == set(config.TARGET_LOCATIONS)
        # Every region still searches both keyword groups equally often.
        per_query = Counter(queries)
        for region, count in (("Ireland", 3), ("Europe", 2), ("Worldwide", 1)):
            assert [per_query[(region, kw)] for kw in config.SEARCH_KEYWORDS] == [count, count]
        assert config.LINKEDIN_TIME_FILTER == "r86400"
        assert config.LINKEDIN_SEARCH_LIMIT == 20
        assert config.LINKEDIN_MAX_PAGES == 2
        assert config.LINKEDIN_MAX_DETAIL_FETCHES == 8
        assert len(config.SEARCH_KEYWORDS) == 2
        assert any("SDET" in kw and "QA Automation" in kw for kw in config.SEARCH_KEYWORDS)
        assert any("QA Engineer" in kw and "Software Tester" in kw for kw in config.SEARCH_KEYWORDS)
        # The guest search ignores f_WT, so every query must ask for remote work in words.
        assert all(kw.endswith(f" AND {config.LINKEDIN_REMOTE_PHRASES}") for kw in config.SEARCH_KEYWORDS)
        for companies in (
            config.LEVER_COMPANIES,
            config.ASHBY_COMPANIES,
            config.WORKABLE_COMPANIES,
            config.SMARTRECRUITERS_COMPANIES,
        ):
            assert companies and len(set(companies)) == len(companies)

    def test_run_tracker_passes_configured_linkedin_window_and_pagination(self, tmp_path, monkeypatch):
        import main

        for flag in (
            "ENABLE_DJINNI",
            "ENABLE_DOU",
            "ENABLE_NOFLUFF",
            "ENABLE_JUSTJOIN",
            "ENABLE_ADZUNA",
            "ENABLE_ARBEITNOW",
            "ENABLE_GREENHOUSE",
            "ENABLE_LEVER",
            "ENABLE_ASHBY",
            "ENABLE_WORKABLE",
            "ENABLE_SMARTRECRUITERS",
            "ENABLE_REMOTIVE",
            "ENABLE_HIMALAYAS",
            "ENABLE_JOBICY",
            "ENABLE_REMOTEOK",
            "ENABLE_WORKREMOTELY_EU",
            "ENABLE_TECHJOBS_IE",
            "ENABLE_WORKING_NOMADS",
            "ENABLE_REPERIO",
            "ENABLE_REALTIME",
            "ENABLE_ARCHER",
            "ENABLE_LINKEDIN_KERRY_HYBRID",
            "ENABLE_DESCRIPTION_ARCHIVE",
        ):
            monkeypatch.setattr(config, flag, False)
        monkeypatch.setattr(config, "DATABASE_FILE", str(tmp_path / "jobs_seen.db"))

        mock_scraper = MagicMock()
        mock_scraper.search_jobs.return_value = []
        mock_scraper.last_hit_rate_limit = False

        with patch("main.LinkedInJobScraper", return_value=mock_scraper) as mock_cls:
            main.run_tracker(dry_run=True, test_mode=False)
            mock_cls.assert_called_once_with(
                location=config.TARGET_LOCATIONS[0],
                remote_only=config.REMOTE_ONLY,
                time_filter="r86400",
                sort_by=config.LINKEDIN_SORT_BY,
            )
            mock_scraper.search_jobs.assert_called_once_with(
                keyword=config.SEARCH_KEYWORDS[0],
                limit=20,
                max_pages=2,
            )

            mock_cls.reset_mock()
            mock_scraper.search_jobs.reset_mock()
            main.run_tracker(dry_run=True, test_mode=True)
            mock_scraper.search_jobs.assert_called_once_with(
                keyword=config.SEARCH_KEYWORDS[0],
                limit=1,
                max_pages=1,
            )

    @patch("main.time.sleep", return_value=None)
    def test_detail_429_halts_remaining_detail_fetches_but_keeps_local_filters(
        self, mock_sleep, memory_db, linkedin_scraper
    ):
        from main import process_linkedin_jobs

        jobs = [
            {
                "id": "101",
                "title": "QA Engineer",
                "company": "Alpha",
                "location": "Ireland",
                "url": "https://www.linkedin.com/jobs/view/101",
            },
            {
                "id": "102",
                "title": "SDET",
                "company": "Beta",
                "location": "Ireland",
                "url": "https://www.linkedin.com/jobs/view/102",
            },
            {
                "id": "103",
                "title": "Backend Software Engineer",
                "company": "Gamma",
                "location": "Ireland",
                "url": "https://www.linkedin.com/jobs/view/103",
            },
        ]

        def fail_with_429(job_id):
            linkedin_scraper.last_hit_rate_limit = True
            return ""

        notifier = MagicMock()
        with patch.object(linkedin_scraper, "get_job_description", side_effect=fail_with_429) as mock_desc:
            new_cnt, filtered_cnt = process_linkedin_jobs(
                jobs=jobs,
                location="Ireland",
                scraper=linkedin_scraper,
                db=memory_db,
                notifier=notifier,
                dry_run=False,
                max_detail_fetches=8,
            )

        assert mock_desc.call_count == 1
        assert new_cnt == 0
        assert filtered_cnt == 1
        assert memory_db.is_seen("101") is False
        assert memory_db.is_seen("102") is False
        assert memory_db.is_seen("103") is True
        notifier.send_job_alert.assert_not_called()

    @patch("main.time.sleep", return_value=None)
    def test_detail_fetch_cap_defers_excess_candidates_without_marking_seen(
        self, mock_sleep, memory_db, linkedin_scraper
    ):
        from main import process_linkedin_jobs

        jobs = [
            {
                "id": str(job_id),
                "title": "QA Automation Engineer",
                "company": f"Company {job_id}",
                "location": "Ireland",
                "url": f"https://www.linkedin.com/jobs/view/{job_id}",
            }
            for job_id in (201, 202, 203)
        ]

        notifier = MagicMock()
        notifier.send_job_alert.return_value = True
        with patch.object(
            linkedin_scraper,
            "get_job_description",
            return_value="Fully remote role across Ireland and Europe.",
        ) as mock_desc:
            new_cnt, filtered_cnt = process_linkedin_jobs(
                jobs=jobs,
                location="Ireland",
                scraper=linkedin_scraper,
                db=memory_db,
                notifier=notifier,
                dry_run=False,
                max_detail_fetches=2,
            )

        assert mock_desc.call_count == 2
        assert new_cnt == 2
        assert filtered_cnt == 0
        assert memory_db.is_seen("201") is True
        assert memory_db.is_seen("202") is True
        assert memory_db.is_seen("203") is False

    @patch("main.time.sleep", return_value=None)
    def test_failed_telegram_alert_leaves_linkedin_job_unseen(
        self, mock_sleep, memory_db, linkedin_scraper
    ):
        from main import process_linkedin_jobs

        jobs = [
            {
                "id": "301",
                "title": "Senior SDET",
                "company": "Delta",
                "location": "Ireland",
                "url": "https://www.linkedin.com/jobs/view/301",
            }
        ]
        notifier = MagicMock()
        notifier.send_job_alert.return_value = False
        with patch.object(
            linkedin_scraper,
            "get_job_description",
            return_value="100% remote in Ireland.",
        ):
            new_cnt, filtered_cnt = process_linkedin_jobs(
                jobs=jobs,
                location="Ireland",
                scraper=linkedin_scraper,
                db=memory_db,
                notifier=notifier,
                dry_run=False,
                max_detail_fetches=8,
            )

        assert new_cnt == 0
        assert filtered_cnt == 0
        assert memory_db.is_seen("301") is False

    @patch("main.time.sleep", return_value=None)
    def test_standard_jobs_keeps_failed_delivery_unseen_and_counts_only_sent(
        self, mock_sleep, memory_db
    ):
        from main import process_standard_jobs

        jobs = [
            {
                "id": "gh_1",
                "title": "Senior QA Engineer",
                "company": "Example Corp",
                "location": "Remote (Ireland)",
                "description": "Remote across Europe.",
                "url": "https://example.com/1",
                "workplace_type": "remote",
            },
            {
                "id": "gh_2",
                "title": "QA Engineer",
                "company": "Example Corp",
                "location": "Remote (Europe)",
                "description": "Fluent in German required.",
                "url": "https://example.com/2",
                "workplace_type": "remote",
            },
        ]
        notifier = MagicMock()
        notifier.send_job_alert.return_value = False

        new_cnt, filtered_cnt = process_standard_jobs(
            "Greenhouse", jobs, memory_db, notifier, dry_run=False
        )

        assert new_cnt == 0
        assert filtered_cnt == 1
        assert memory_db.is_seen("gh_1") is False
        assert memory_db.is_seen("gh_2") is True

    def test_standard_jobs_rejects_content_quality_evaluator_even_with_qa_title(
        self, memory_db
    ):
        from main import process_standard_jobs

        jobs = [{
            "id": "rem_crux_video_audio_qa",
            "title": "Crux - Video and Audio QA - English (US)",
            "company": "Welo Data",
            "location": "Remote (Anywhere in the World)",
            "description": (
                "We are hiring Quality Control (QC) evaluators for Search and Linguistic tasks. "
                "Work includes query annotation, text classification, and video, image, and audio reviews."
            ),
            "url": "https://example.com/jobs/welo-data-crux-video-and-audio-qa-english-us",
            "workplace_type": "remote",
        }]
        notifier = MagicMock()

        new_count, filtered_count = process_standard_jobs(
            "Remotive", jobs, memory_db, notifier, dry_run=False
        )

        assert new_count == 0
        assert filtered_count == 1
        notifier.send_job_alert.assert_not_called()
        assert memory_db.is_seen("rem_crux_video_audio_qa") is True

    def test_standard_jobs_rejects_medical_qa_reviewer_even_with_worldwide_scope(
        self, memory_db
    ):
        from main import process_standard_jobs

        jobs = [{
            "id": "rem_clover_medicare_rn",
            "title": "Registered Nurse (RN) Medicare Quality Assurance Reviewer",
            "company": "Clover Health",
            "location": "Remote (Anywhere in the World)",
            "description": (
                "Complete monthly MD Quality Assurance reviews for Medicare regulations. "
                "Requires Medicare Utilization Management and CMS guidelines experience."
            ),
            "url": "https://example.com/jobs/clover-health-registered-nurse-rn-medicare-quality-assurance-reviewer",
            "workplace_type": "remote",
        }]
        notifier = MagicMock()

        new_count, filtered_count = process_standard_jobs(
            "Remotive",
            jobs,
            memory_db,
            notifier,
            dry_run=False,
            require_confirmed_remote=True,
        )

        assert new_count == 0
        assert filtered_count == 1
        notifier.send_job_alert.assert_not_called()
        assert memory_db.is_seen("rem_clover_medicare_rn") is True

    def test_weworkremotely_is_permanently_removed(self):
        from telegram_notifier import _SOURCE_PRESENTATIONS

        repo_root = Path(__file__).resolve().parents[1]
        assert not hasattr(config, "ENABLE_WEWORKREMOTELY")
        assert not hasattr(config, "WEWORKREMOTELY_LIMIT")
        assert not (repo_root / "weworkremotely_scraper.py").exists()
        assert all("weworkremotely" not in token for token, _, _ in _SOURCE_PRESENTATIONS)

    def test_remote_feed_jobs_rejects_unconfirmed_remote_and_marks_dry_run_seen(
        self, memory_db
    ):
        from main import process_remote_feed_jobs

        jobs = [
            {
                "id": "jcy_1",
                "title": "SDET",
                "company": "Example Ltd",
                "location": "Ireland",
                "description": "Remote role.",
                "url": "https://example.com/1",
                "workplace_type": "unclear",
            },
            {
                "id": "jcy_2",
                "title": "QA Automation Engineer",
                "company": "Example Ltd",
                "location": "Remote (Europe)",
                "description": "Fully remote across Europe.",
                "url": "https://example.com/2",
                "workplace_type": "remote",
            },
        ]
        notifier = MagicMock()

        new_cnt, filtered_cnt = process_remote_feed_jobs(
            "Jobicy", jobs, memory_db, notifier, dry_run=True
        )

        assert new_cnt == 1
        assert filtered_cnt == 1
        assert memory_db.is_seen("jcy_1") is True
        assert memory_db.is_seen("jcy_2") is True
        notifier.send_job_alert.assert_not_called()

    @patch("main.time.sleep", return_value=None)
    def test_standard_jobs_suppresses_duplicate_reposts_but_allows_retries_and_distinct_roles(
        self, mock_sleep, memory_db
    ):
        from main import process_standard_jobs

        shared_desc = (
            "Work from anywhere in the EU fully remote. "
            "Lead AI-driven QA automation across eSIM platforms."
        )
        jobs = [
            {
                "id": "archer_1",
                "title": "QA Automation Lead",
                "company": "Archer Recruitment",
                "location": "Remote",
                "description": shared_desc,
                "url": "https://www.archer.ie/job/1",
                "workplace_type": "remote",
            },
            {
                "id": "archer_2",
                "title": "QA Automation Lead",
                "company": "Archer Recruitment",
                "location": "Remote",
                "description": shared_desc,
                "url": "https://www.archer.ie/job/2",
                "workplace_type": "remote",
            },
            {
                "id": "archer_3",
                "title": "QA Automation Lead",
                "company": "Archer Recruitment",
                "location": "Remote",
                "description": (
                    "Work from anywhere in Europe fully remote. "
                    "Build Python Playwright frameworks for a payments bank."
                ),
                "url": "https://www.archer.ie/job/3",
                "workplace_type": "remote",
            },
        ]
        notifier = MagicMock()
        notifier.send_job_alert.side_effect = [False, True, True]

        # Failed delivery on archer_1 leaves fingerprint unrecorded so archer_2 can still retry.
        new_cnt_1, filtered_cnt_1 = process_standard_jobs(
            "Archer", [jobs[0]], memory_db, notifier, dry_run=False
        )
        assert new_cnt_1 == 0
        assert filtered_cnt_1 == 0
        assert memory_db.is_seen("archer_1") is False

        # Once archer_1 delivers, identical repost archer_2 is suppressed and marked seen,
        # while distinct role archer_3 at the same company still delivers.
        new_cnt_2, filtered_cnt_2 = process_standard_jobs(
            "Archer", jobs, memory_db, notifier, dry_run=False
        )
        assert new_cnt_2 == 2
        assert filtered_cnt_2 == 1
        assert memory_db.is_seen("archer_1") is True
        assert memory_db.is_seen("archer_2") is True
        assert memory_db.is_seen("archer_3") is True
        assert notifier.send_job_alert.call_count == 3

    @patch("main.time.sleep", return_value=None)
    def test_linkedin_jobs_suppresses_duplicate_reposts_with_same_description(
        self, mock_sleep, memory_db, linkedin_scraper
    ):
        from main import process_linkedin_jobs

        jobs = [
            {
                "id": "401",
                "title": "Senior SDET",
                "company": "RepeatCorp",
                "location": "Ireland",
                "url": "https://www.linkedin.com/jobs/view/401",
            },
            {
                "id": "402",
                "title": "Senior SDET",
                "company": "RepeatCorp",
                "location": "Ireland",
                "url": "https://www.linkedin.com/jobs/view/402",
            },
        ]
        notifier = MagicMock()
        notifier.send_job_alert.return_value = True
        with patch.object(
            linkedin_scraper,
            "get_job_description",
            return_value="100% remote in Ireland building Python and Playwright automation suites.",
        ):
            new_cnt, filtered_cnt = process_linkedin_jobs(
                jobs=jobs,
                location="Ireland",
                scraper=linkedin_scraper,
                db=memory_db,
                notifier=notifier,
                dry_run=False,
                max_detail_fetches=8,
            )

        assert new_cnt == 1
        assert filtered_cnt == 1
        assert memory_db.is_seen("401") is True
        assert memory_db.is_seen("402") is True
        notifier.send_job_alert.assert_called_once()

    @patch("main.time.sleep", return_value=None)
    def test_linkedin_jobs_rejects_polish_titles_evaluators_and_foreign_languages(
        self, mock_sleep, memory_db, linkedin_scraper
    ):
        from main import process_linkedin_jobs

        jobs = [
            {
                "id": "501",
                "title": "Tester Manualny",
                "company": "EuroShop",
                "location": "Europe",
                "url": "https://www.linkedin.com/jobs/view/501",
            },
            {
                "id": "502",
                "title": "QA Engineer",
                "company": "DACH Corp",
                "location": "Europe",
                "url": "https://www.linkedin.com/jobs/view/502",
            },
            {
                "id": "503",
                "title": "QA Engineer",
                "company": "Content Eval",
                "location": "Europe",
                "url": "https://www.linkedin.com/jobs/view/503",
            },
        ]

        descriptions = {
            "502": "Fully remote across Europe. Fluency in German is required for this role.",
            "503": "Fully remote role for search quality evaluators doing query annotation and data labeling.",
        }
        notifier = MagicMock()
        with patch.object(
            linkedin_scraper,
            "get_job_description",
            side_effect=lambda job_id: descriptions[job_id],
        ) as mock_desc:
            new_cnt, filtered_cnt = process_linkedin_jobs(
                jobs=jobs,
                location="Europe",
                scraper=linkedin_scraper,
                db=memory_db,
                notifier=notifier,
                dry_run=False,
                max_detail_fetches=8,
            )

        # 501 rejected locally before detail fetch; 502 & 503 rejected after detail fetch
        assert mock_desc.call_count == 2
        assert new_cnt == 0
        assert filtered_cnt == 3
        assert memory_db.is_seen("501") is True
        assert memory_db.is_seen("502") is True
        assert memory_db.is_seen("503") is True
        notifier.send_job_alert.assert_not_called()

    @pytest.mark.parametrize(
        "location,expected",
        [
            ("Seffner, FL", True),
            ("Princeton, NJ", True),
            ("Quantico, VA", True),
            ("Atlanta, GA", True),
            ("Austin, TX", True),
            ("Cork, County Cork, Ireland", False),
            ("Dublin, IE", False),
            ("Berlin, DE", False),
        ],
    )
    def test_us_state_postal_codes_blocked_without_hitting_eu_codes(self, linkedin_scraper, location, expected):
        assert linkedin_scraper.is_location_blocked(location) is expected

    @pytest.mark.parametrize(
        "title,expected",
        [
            ("Kazakh Localization QA Tester / Proofreader", True),
            ("Uzbek Localization QA Engineer", True),
            ("English Localization QA Tester", False),
            ("Software Localization QA Engineer", False),
            ("UZBEK LOCALIZATION QA ENGINEER", True),
            ("Knowledge of UAT, usability, and localization testing", False),
            ("Website Localization Testing experience", False),
            ("UI localization testing", False),
            ("Senior QA Automation Engineer", False),
        ],
    )
    def test_non_english_localization_qa_blocked(self, title, expected):
        assert config.has_non_allowed_language_requirement(title) is expected

    @pytest.mark.parametrize(
        "title,description,expected",
        [
            (
                "Quality Control (Affiliate/Support)",
                "Контроль якості роботи Affiliate Managers і Support Managers. Аудит комунікацій із партнерами, SLA.",
                True,
            ),
            ("VIP Quality Specialist", "Listen to casino support calls.", True),
            ("Quality Assurance Specialist, Global Underwriting", "Review insurance underwriting files.", True),
            ("Quality Control Specialist", "Create test cases, log bug reports, and run regression testing.", False),
            ("Quality Control Specialist", "Ручне тестування веб-застосунку, тест-кейси та баг-репорти.", False),
            ("Quality Assurance Manager", "", False),
            ("IT Support Specialist", "Resolve helpdesk tickets and manage endpoints.", False),
            ("Technical Integration Specialist (EMEA)", "Guide enterprise customers through integrations.", False),
        ],
    )
    def test_quality_role_outside_software_helper(self, title, description, expected):
        assert config.is_quality_role_outside_software(title, description) is expected

    def test_process_standard_jobs_filters_non_software_quality_and_respects_flag(self, memory_db):
        from main import process_standard_jobs

        jobs = [
            {
                "id": "djinni_863527",
                "title": "Quality Control (Affiliate/Support)",
                "company": "Nutra Leads",
                "location": "Remote (Europe)",
                "url": "https://djinni.co/jobs/863527/",
                "description": "Контроль якості роботи Affiliate Managers і Support Managers. Аудит комунікацій, SLA.",
                "workplace_type": "remote",
            },
            {
                "id": "stub_1",
                "title": "Quality Assurance Manager",
                "company": "Example Corp",
                "location": "Remote (Ireland)",
                "url": "https://example.test/stub-1",
                "description": "Listed on WorkRemotely.eu; open the listing for requirements.",
                "workplace_type": "remote",
            },
        ]
        notifier = MagicMock()
        notifier.send_job_alert.return_value = True

        with patch("main.time.sleep"):
            assert process_standard_jobs("Djinni / QA", [jobs[0]], memory_db, notifier, dry_run=False) == (0, 1)
            assert process_standard_jobs(
                "WorkRemotely.eu",
                [jobs[1]],
                memory_db,
                notifier,
                dry_run=False,
                check_non_software_quality=False,
            ) == (1, 0)

    @patch("main.time.sleep", return_value=None)
    def test_process_linkedin_jobs_filters_non_software_quality_after_detail(
        self, mock_sleep, memory_db, linkedin_scraper
    ):
        from main import process_linkedin_jobs

        job = {
            "id": "601",
            "title": "Quality Control Specialist",
            "company": "SupportCorp",
            "location": "Ireland",
            "url": "https://www.linkedin.com/jobs/view/601",
        }
        notifier = MagicMock()
        with patch.object(
            linkedin_scraper,
            "get_job_description",
            return_value="Audit customer support calls and enforce SLA standards for partners.",
        ):
            assert process_linkedin_jobs(
                [job], "Ireland", linkedin_scraper, memory_db, notifier, dry_run=False
            ) == (0, 1)
        assert memory_db.is_seen("601") is True
        notifier.send_job_alert.assert_not_called()


