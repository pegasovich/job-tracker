"""Unit tests for rule-based 0-100 job scoring and Telegram alert rendering."""

import datetime
from unittest.mock import patch

from job_scorer import CANDIDATE_SKILL_IDS, score_job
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
