from datetime import datetime, timezone
from unittest.mock import MagicMock

import pytest

import main
from database import JobDatabase
from telegram_notifier import TelegramNotifier

TODAY = datetime.now(timezone.utc)
EVENING = TODAY.replace(hour=18, minute=5)


@pytest.fixture
def notifier():
    mock = MagicMock()
    mock.send_job_alert.return_value = True
    mock.send_skip_digest.side_effect = lambda jobs: [job["id"] for job in jobs]
    return mock


def _deliver(db, notifier, job, verdict, monkeypatch):
    monkeypatch.setattr(
        main,
        "score_job",
        lambda *_a, **_k: {
            "score": 30, "verdict": verdict, "age_days": None, "matched": [], "missing": [], "flags": [],
        },
    )
    monkeypatch.setattr(main.time, "sleep", lambda _s: None)
    return main._deliver_job_alert("DOU", job, "", "remote", db, notifier, False)


def test_skip_job_is_queued_instead_of_sent(memory_db, notifier, sample_job, monkeypatch):
    assert _deliver(memory_db, notifier, sample_job, "Skip", monkeypatch)
    notifier.send_job_alert.assert_not_called()
    assert memory_db.is_seen(sample_job["id"])
    assert memory_db.is_duplicate_delivered(sample_job)
    assert [job["id"] for job in memory_db.get_pending_skip_jobs()] == [sample_job["id"]]


@pytest.mark.parametrize("verdict", ["Apply", "Consider"])
def test_better_matches_are_still_sent_at_once(memory_db, notifier, sample_job, monkeypatch, verdict):
    assert _deliver(memory_db, notifier, sample_job, verdict, monkeypatch)
    notifier.send_job_alert.assert_called_once()
    assert memory_db.get_pending_skip_jobs() == []


def test_digest_can_be_turned_off(memory_db, notifier, sample_job, monkeypatch):
    monkeypatch.setattr(main.config, "ENABLE_SKIP_DIGEST", False)
    assert _deliver(memory_db, notifier, sample_job, "Skip", monkeypatch)
    notifier.send_job_alert.assert_called_once()


def test_digest_is_sent_once_a_day_after_the_configured_hour(memory_db, notifier, sample_job):
    memory_db.queue_skip_job(sample_job, 30)
    assert main.send_due_skip_digest(memory_db, notifier, TODAY.replace(hour=17, minute=59)) == 0
    assert main.send_due_skip_digest(memory_db, notifier, EVENING) == 1

    memory_db.queue_skip_job({**sample_job, "id": "later"}, 20)
    assert main.send_due_skip_digest(memory_db, notifier, EVENING) == 0
    assert [job["id"] for job in memory_db.get_pending_skip_jobs()] == ["later"]


def test_undelivered_digest_stays_queued(memory_db, notifier, sample_job):
    memory_db.queue_skip_job(sample_job, 30)
    notifier.send_skip_digest.side_effect = lambda _jobs: []
    assert main.send_due_skip_digest(memory_db, notifier, EVENING) == 0
    assert len(memory_db.get_pending_skip_jobs()) == 1


def test_merge_does_not_requeue_sent_jobs(tmp_path, sample_job):
    runner = JobDatabase(str(tmp_path / "runner.db"))
    remote = JobDatabase(str(tmp_path / "remote.db"))
    for db in (runner, remote):
        db.queue_skip_job(sample_job, 30)
    runner.mark_skip_jobs_sent([sample_job["id"]])
    remote.merge_from(str(runner.db_path))
    assert remote.get_pending_skip_jobs() == []


def test_digest_splits_long_lists_and_escapes_html(monkeypatch):
    notifier = TelegramNotifier("fake", "1")
    sent = []

    def fake_send(text, **_kwargs):
        sent.append(text)
        return len(sent) < 3

    monkeypatch.setattr(notifier, "send_message", fake_send)
    jobs = [
        {
            "id": str(i),
            "title": "QA <Lead> " + "x" * 80,
            "company": "A&B",
            "url": f"https://example.com/{i}",
            "score": 40,
        }
        for i in range(80)
    ]
    delivered = notifier.send_skip_digest(jobs)
    assert len(sent) == 3
    assert all(len(text) <= 4096 for text in sent)
    assert "QA &lt;Lead&gt;" in sent[0] and "A&amp;B" in sent[0]
    # The third message failed, so its jobs are not reported as delivered.
    assert delivered == [str(i) for i in range(len(delivered))]
    assert 0 < len(delivered) < 80
