"""Unit tests for rule-based 0-100 job scoring and Telegram alert rendering."""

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
