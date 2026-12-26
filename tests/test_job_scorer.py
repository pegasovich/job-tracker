"""Unit tests for rule-based 0-100 job scoring and Telegram alert rendering."""

import datetime
from unittest.mock import patch

from job_scorer import CANDIDATE_SKILL_IDS, _split_core_and_optional, score_job
from telegram_notifier import TelegramNotifier


def test_score_job_ranks_strong_qa_match_higher_than_adjacent_mismatch():
    strong_job = {
        "title": "Senior QA Automation Engineer (SDET)",
        "workplace_type": "remote",
        "salary": "EUR 80,000 - 95,000",
        "employment_type": "B2B Contract",
        "description": (
            "We need Python, Playwright, pytest, REST API testing, SQL, PostgreSQL, "
            "CI/CD with GitHub Actions and Agile Scrum experience."
        ),
    }
    weak_job = {
        "title": "Technical Support Specialist",
        "workplace_type": "hybrid",
        "description": (
            "Required stack: Java, Kotlin, Swift, Kubernetes, Terraform, AWS, GCP, "
            "Apache Kafka, Salesforce."
        ),
    }

    strong = score_job(strong_job)
    weak = score_job(weak_job)

    assert 0 <= strong["score"] <= 100
    assert 0 <= weak["score"] <= 100
    assert strong["score"] > weak["score"]
    assert strong["score"] >= 80
    assert "Python" in strong["matched"]
    assert "B2B/contract" in strong["flags"]
    assert "salary stated" in strong["flags"]
    assert "hybrid" in weak["flags"]
    assert len(strong["matched"]) <= 5
    assert len(weak["missing"]) <= 4


def test_score_job_handles_empty_description_gracefully():
    result = score_job({"title": "QA Engineer", "workplace_type": "remote"})
    assert 0 <= result["score"] <= 100
    assert result["matched"] == []
    assert result["missing"] == []
    assert "no description" in result["flags"]


def test_candidate_skill_ids_do_not_include_unsupported_tools():
    for unsupported in ("java", "javascript", "typescript", "kubernetes", "terraform", "aws", "gcp", "cypress"):
        assert unsupported not in CANDIDATE_SKILL_IDS


REMOTE_QA = {"title": "Senior QA Automation Engineer", "workplace_type": "remote"}


def test_nice_to_have_gaps_cost_less_than_required_gaps():
    required = "Requirements: Python, Playwright, SQL, REST API."
    gaps = "Kubernetes, Docker, Cypress, AWS, Kafka, Jenkins, Appium."
    optional = score_job(REMOTE_QA, f"{required} Nice to have: {gaps}")
    mandatory = score_job(REMOTE_QA, f"{required} {gaps}")

    assert optional["verdict"] == "Apply"
    assert optional["score"] >= mandatory["score"] + 15
    assert "Docker" in optional["missing"] or "Cypress" in optional["missing"]


def test_optional_sections_are_found_in_flattened_descriptions():
    core, optional = _split_core_and_optional(
        "What you'll do Build Playwright tests Nice to have Kafka Docker What we offer Java courses"
    )
    assert "Playwright" in core and "Java" in core
    assert "Kafka" in optional and "Docker" in optional

    core, optional = _split_core_and_optional(
        "Strong API testing. Experience with Python Knowledge of Docker and Kafka is a plus. SQL required."
    )
    assert "Python" in core and "SQL" in core and "API testing" in core
    assert "Docker" in optional and "Kafka" in optional


def test_requiring_only_other_languages_lowers_the_verdict():
    java = score_job(REMOTE_QA, "Requirements: Java, Selenium. Nice to have: Python, SQL, Postman, REST API, Linux.")
    assert "stack: Java" in java["flags"]
    assert java["verdict"] == "Consider"
    assert java["missing"][0] == "Java"

    either = score_job(REMOTE_QA, "Requirements: Java or Python, Selenium, SQL, Postman, REST API.")
    assert not any(flag.startswith("stack:") for flag in either["flags"])


def test_other_stack_alone_does_not_hide_a_job_in_the_skip_digest():
    text = "Requirements: TypeScript, Playwright, API testing, CI/CD, test strategy. Nice to have: Docker."
    result = score_job(REMOTE_QA, text)
    assert "stack: TypeScript" in result["flags"]
    assert result["verdict"] == "Consider"


def test_csharp_is_recognized_as_a_candidate_language():
    result = score_job(REMOTE_QA, "Requirements: C# or Java, Selenium, SQL.")
    assert "C#" in result["matched"]
    assert not any(flag.startswith("stack:") for flag in result["flags"])


def test_a_single_matched_skill_is_not_a_perfect_fit():
    single = score_job(REMOTE_QA, "We need someone to test our mobile app. Jira.")
    broad = score_job(REMOTE_QA, "Python, Playwright, SQL, REST API, CI/CD, Git.")
    assert single["score"] <= 80
    assert broad["score"] >= single["score"] + 10
    assert broad["verdict"] == "Apply"


def test_confirmed_basics_count_and_soft_skills_are_neutral():
    stack = "Requirements: Python, Playwright, SQL, REST API."
    basics = (
        " Git, bug tracking, exploratory testing, integration testing, test documentation, test strategy."
        " Communication skills, ownership, cross-functional collaboration."
    )
    assert score_job(REMOTE_QA, stack + basics)["missing"] == []
    assert score_job(REMOTE_QA, stack + basics)["score"] >= score_job(REMOTE_QA, stack)["score"]


def test_partial_us_overlap_is_flagged():
    assert "US hours" in score_job(REMOTE_QA, "Python. 3-4 hours overlap with EST.")["flags"]
    assert "US hours" not in score_job(REMOTE_QA, "Python. Flexible hours. Contact us. CET overlap.")["flags"]


def test_send_job_alert_renders_and_escapes_match_score():
    notifier = TelegramNotifier("token", "chat_id")
    job = {
        "title": "QA Engineer",
        "company": "Acme",
        "location": "Remote (EU)",
        "url": "https://example.com/job/1",
        "source": "EuroJobs",
        "match_score": 82,
        "match_matched": ["Python", "pytest", "<script>"],
        "match_missing": ["Kubernetes"],
        "match_flags": ["B2B/contract"],
    }

    with patch.object(notifier, "send_message", return_value=True) as mock_send:
        assert notifier.send_job_alert(job, snippet="Great role", workplace_type="remote") is True

    text = mock_send.call_args[0][0]
    assert "📊 <b>Совпадение:</b> 82/100" in text
    assert "Python, pytest, &lt;script&gt;" in text
    assert "<script>" not in text
    assert "пробелы: Kubernetes" in text
    assert "B2B/contract" in text


def test_send_job_alert_omits_score_line_when_absent():
    notifier = TelegramNotifier("token", "chat_id")
    job = {
        "title": "QA Engineer",
        "company": "Acme",
        "location": "Remote (EU)",
        "url": "https://example.com/job/2",
        "source": "EuroJobs",
    }

    with patch.object(notifier, "send_message", return_value=True) as mock_send:
        assert notifier.send_job_alert(job, snippet="Great role", workplace_type="remote") is True

    text = mock_send.call_args[0][0]
    assert "Совпадение:" not in text
    assert "Дата:" not in text


def test_score_job_verdicts_and_freshness_reality_penalties():
    today = datetime.date(2026, 12, 22)
    base_job = {
        "title": "Senior QA Automation Engineer (SDET)",
        "workplace_type": "remote",
        "salary": "EUR 85,000",
        "description": "Python, Playwright, pytest, REST API, SQL, PostgreSQL, GitHub Actions, Agile Scrum.",
    }

    fresh = score_job({**base_job, "posted_date": "2026-12-20"}, today=today)
    assert fresh["age_days"] == 2
    assert "fresh" in fresh["flags"]
    assert fresh["verdict"] == "Apply"
    assert fresh["score"] >= 70

    penalized = score_job(
        {
            **base_job,
            "posted_date": "2026-11-07",  # 45 days old
            "fake_freshness": True,
            "repost_count": 5,
            "reality_class": "likely-evergreen",
        },
        today=today,
    )
    assert penalized["age_days"] == 45
    assert "old (45d)" in penalized["flags"]
    assert "fake freshness" in penalized["flags"]
    assert "repost x5" in penalized["flags"]
    assert "evergreen" in penalized["flags"]
    assert penalized["score"] == fresh["score"] - 30
    assert penalized["verdict"] == "Apply" or penalized["verdict"] == "Consider"

    # Boundary checks on Consider vs Skip
    stale_only = score_job(
        {
            "title": "QA Engineer",
            "workplace_type": "remote",
            "reality_class": "stale",
            "description": "Manual testing and regression testing role with clear test cases.",
        },
        today=today,
    )
    assert "stale" in stale_only["flags"]
    assert stale_only["verdict"] == "Apply"

    weak = score_job(
        {
            "title": "Technical Support Specialist",
            "workplace_type": "hybrid",
            "posted_date": "2026-10-01",
            "fake_freshness": True,
            "description": "Java, Kotlin, Swift, Kubernetes, Terraform, AWS, GCP, Kafka, Salesforce.",
        },
        today=today,
    )
    assert weak["score"] < 45
    assert weak["verdict"] == "Skip"


def test_send_job_alert_renders_date_age_and_verdict_badges():
    notifier = TelegramNotifier("token", "chat_id")
    job = {
        "title": "QA Automation Engineer",
        "company": "Acme",
        "location": "Remote (IE)",
        "url": "https://example.com/job/3",
        "source": "FreeHire",
        "posted_date": "2026-12-20",
        "match_age_days": 2,
        "match_score": 88,
        "match_verdict": "Apply",
        "match_matched": ["Python", "pytest"],
    }

    with patch.object(notifier, "send_message", return_value=True) as mock_send:
        assert notifier.send_job_alert(job, snippet="Great role", workplace_type="remote") is True

    text = mock_send.call_args[0][0]
    assert "📅 <b>Дата:</b> 2026-12-20 (2 дн. назад)" in text
    assert "📊 <b>Совпадение:</b> 88/100 · 🟢 Apply (Python, pytest)" in text


def test_business_domains_do_not_change_the_score():
    base = "Requirements: Python, Playwright, SQL, Docker, Kubernetes."
    domains = " We build e-commerce, gaming, healthcare and B2B SaaS products with payment processing and GDPR compliance."
    plain = score_job({"title": "QA Engineer", "description": base})
    with_domains = score_job({"title": "QA Engineer", "description": base + domains})
    assert with_domains["score"] == plain["score"]
    assert with_domains["missing"] == plain["missing"]
