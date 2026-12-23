import logging
import sqlite3
from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock

import pytest

from database import JobDatabase
from source_monitor import SourceErrorCapture, report_source_problems, source_error


@pytest.fixture
def capture():
    handler = SourceErrorCapture()
    logging.getLogger().addHandler(handler)
    yield handler
    logging.getLogger().removeHandler(handler)


@pytest.fixture
def notifier():
    mock = MagicMock()
    mock.send_message.return_value = True
    return mock


def test_capture_keeps_source_failures_only_and_strips_url_params(capture):
    log = logging.getLogger("demo_scraper")
    log.error("request failed (https://example.com/api?q=abc): HTTP 503")
    log.warning("Unexpected status 500 for demo")
    log.warning("Skipping unsafe job URL")
    logging.getLogger("telegram_notifier").error("Telegram is down")

    assert capture.drain() == [
        "request failed (https://example.com/api): HTTP 503",
        "Unexpected status 500 for demo",
    ]
    assert capture.drain() == []


def test_real_scraper_failure_is_captured(capture, monkeypatch):
    import remotive_scraper

    def fail(*_args, **_kwargs):
        raise OSError("HTTP Error 503")

    monkeypatch.setattr(remotive_scraper.urllib.request, "urlopen", fail)
    jobs = remotive_scraper.RemotiveJobScraper().search_jobs()
    assert "503" in source_error(len(jobs), capture.drain())


def test_source_error_ignores_partial_failures():
    assert source_error(0, []) == ""
    assert source_error(4, ["HTTP 503"]) == ""
    assert source_error(0, ["HTTP 503"], min_failures=11) == ""
    assert source_error(0, ["HTTP 503"] * 11, min_failures=11) == "HTTP 503"


def test_alerts_once_after_three_errors_then_once_on_recovery(memory_db, notifier):
    for _ in range(2):
        memory_db.record_source_health("DOU", 0, error="HTTP <503>")
        assert report_source_problems(memory_db, notifier, ["DOU"]) == 0

    memory_db.record_source_health("DOU", 0, error="HTTP <503>")
    assert report_source_problems(memory_db, notifier, ["DOU"]) == 1
    assert "HTTP &lt;503&gt;" in notifier.send_message.call_args.args[0]

    memory_db.record_source_health("DOU", 0, error="HTTP <503>")
    assert report_source_problems(memory_db, notifier, ["DOU"]) == 0

    # The request works again even though nothing matched.
    memory_db.record_source_health("DOU", 0)
    assert report_source_problems(memory_db, notifier, ["DOU"]) == 1
    assert "снова работает" in notifier.send_message.call_args.args[0]
    assert report_source_problems(memory_db, notifier, ["DOU"]) == 0


def test_failed_alert_is_retried(memory_db, notifier):
    for _ in range(3):
        memory_db.record_source_health("DOU", 0, error="HTTP 503")
    notifier.send_message.return_value = False
    assert report_source_problems(memory_db, notifier, ["DOU"]) == 0
    notifier.send_message.return_value = True
    assert report_source_problems(memory_db, notifier, ["DOU"]) == 1


def test_silent_source_is_reported_only_if_it_used_to_work(memory_db, notifier):
    memory_db.record_source_health("Reperio", 5)
    memory_db.record_source_health("Reperio", 0)
    memory_db.record_source_health("Lever", 0)
    assert report_source_problems(memory_db, notifier, ["Reperio", "Lever"]) == 0

    old = (datetime.now(timezone.utc) - timedelta(days=8)).isoformat()
    with memory_db._session() as conn:
        conn.execute("UPDATE source_health SET last_ok_at = ? WHERE source = 'Reperio'", (old,))
        conn.commit()
    assert report_source_problems(memory_db, notifier, ["Lever"]) == 0
    assert report_source_problems(memory_db, notifier, ["Reperio", "Lever"]) == 1
    assert "Lever" not in notifier.send_message.call_args.args[0]
    assert report_source_problems(memory_db, notifier, ["Reperio"]) == 0


def test_health_columns_are_added_to_an_existing_database(tmp_path):
    path = tmp_path / "old.db"
    conn = sqlite3.connect(path)
    conn.execute(
        "CREATE TABLE source_health (source TEXT PRIMARY KEY, last_run_at TEXT, last_ok_at TEXT, "
        "last_scanned INTEGER, consecutive_zero_runs INTEGER DEFAULT 0, last_error TEXT DEFAULT '')"
    )
    conn.execute(
        "CREATE TABLE seen_jobs (job_id TEXT PRIMARY KEY, title TEXT, company TEXT, "
        "location TEXT, url TEXT, posted_date TEXT, keyword TEXT, first_seen_at TEXT)"
    )
    conn.execute("INSERT INTO source_health VALUES ('DOU', '2099-01-01', NULL, 0, 4, '')")
    conn.commit()
    conn.close()

    # A database that has not been upgraded yet can still be merged.
    target = JobDatabase(str(tmp_path / "target.db"))
    target.merge_from(str(path))
    assert target.get_source_health()[0]["consecutive_error_runs"] == 0

    row = JobDatabase(str(path)).get_source_health()[0]
    assert (row["consecutive_zero_runs"], row["consecutive_error_runs"], row["alert_kind"]) == (4, 0, "")


def test_merge_carries_alert_state(tmp_path):
    source = JobDatabase(str(tmp_path / "source.db"))
    target = JobDatabase(str(tmp_path / "target.db"))
    target.record_source_health("DOU", 3)
    source.record_source_health("DOU", 0, error="HTTP 503")
    source.set_source_alert("DOU", "error")
    with target._session() as conn:
        conn.execute("UPDATE source_health SET last_run_at = '2026-01-01T00:00:00+00:00'")
        conn.commit()
    target.merge_from(str(source.db_path))
    row = target.get_source_health()[0]
    assert (row["consecutive_error_runs"], row["alert_kind"]) == (1, "error")
