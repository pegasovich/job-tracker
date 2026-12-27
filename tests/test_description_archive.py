import json
from datetime import datetime, timedelta, timezone

import main as tracker_main
from description_archive import (
    MAX_FETCH_FAILURES,
    JobDescriptionArchive,
    canonicalize_job_url,
    extract_linkedin_job_id,
    parse_telegram_message,
)


def test_canonicalize_job_url_and_linkedin_id():
    assert canonicalize_job_url("https://jobs.dou.ua/companies/acme/vacancies/123/?utm_source=tg&fbclid=abc") == (
        "https://jobs.dou.ua/companies/acme/vacancies/123"
    )
    assert canonicalize_job_url("https://pegasovich.atlassian.net/browse/JA-1") == ""
    assert canonicalize_job_url("https://mail.google.com/mail/u/0/#inbox/123") == ""
    assert canonicalize_job_url("javascript:alert(1)") == ""
    assert extract_linkedin_job_id("https://www.linkedin.com/jobs/view/senior-sdet-at-acme-4492607808/") == "4492607808"


def test_archive_preserves_longer_description_and_imports_telegram_export(tmp_path):
    archive = JobDescriptionArchive(tmp_path / "job_descriptions.db")

    full_job = {
        "id": "linkedin_4492607808",
        "title": "Senior SDET",
        "company": "Acme",
        "location": "Ireland (Remote)",
        "url": "https://www.linkedin.com/jobs/view/senior-sdet-4492607808/?utm_medium=share",
        "source": "LinkedIn",
    }
    long_desc = "Requirements:\n- Python and Playwright\n- REST API testing and SQL\n" + ("Detail " * 40)
    assert archive.save_job(full_job, description=long_desc, snippet="Short snippet", archived_from="tracker")

    # Subsequent shorter snippet must not overwrite the full description
    assert archive.save_job(full_job, description="Short", snippet="Short snippet", archived_from="telegram_export")
    stored = archive.get_by_url("https://www.linkedin.com/jobs/view/4492607808")
    assert stored is not None
    assert stored["description"] == long_desc.strip()
    assert stored["archived_from"] == "tracker"

    export_payload = {
        "chats": {
            "list": [
                {
                    "name": "vac_search_ireland_bot",
                    "messages": [
                        {
                            "id": 1,
                            "type": "message",
                            "date": "2026-11-28T10:00:00",
                            "text": [
                                "🎯 QA Automation Engineer\n\n🌱 ",
                                {"type": "bold", "text": "Источник:"},
                                " Greenhouse (Direct ATS)\n🏢 ",
                                {"type": "bold", "text": "Компания:"},
                                " CloudCorp\n📍 ",
                                {"type": "bold", "text": "Локация:"},
                                " Remote Europe\n🏡 ",
                                {"type": "bold", "text": "Формат:"},
                                " Remote (Удалёнка)\n\n📝 ",
                                {"type": "bold", "text": "Выжимка:"},
                                "\nPlaywright, TypeScript, CI/CD\n\n🔗 ",
                                {
                                    "type": "text_link",
                                    "text": "Открыть вакансию на Greenhouse",
                                    "href": "https://job-boards.greenhouse.io/cloudcorp/jobs/999?utm_source=bot",
                                },
                            ],
                        },
                        {
                            "id": 2,
                            "type": "message",
                            "date": "2026-11-28T10:05:00",
                            "text": "Just a status message without URL",
                        },
                    ],
                }
            ]
        }
    }
    export_file = tmp_path / "result.json"
    export_file.write_text(json.dumps(export_payload, ensure_ascii=False), encoding="utf-8")

    stats = archive.import_telegram_export(export_file)
    assert stats == {"messages_scanned": 2, "saved": 1, "skipped": 1}

    imported = archive.get_by_url("https://job-boards.greenhouse.io/cloudcorp/jobs/999")
    assert imported is not None
    assert imported["company"] == "CloudCorp"
    assert imported["title"] == "QA Automation Engineer"
    assert imported["workplace_type"] == "remote"
    assert "Playwright" in imported["description"]


def test_parse_telegram_message_ignores_tme_only():
    assert parse_telegram_message({"type": "message", "text": "Check https://t.me/some_channel"}) is None


def test_deliver_job_alert_archives_only_on_success(memory_db, sample_job, tmp_path):
    archive = JobDescriptionArchive(tmp_path / "archive.db")

    class FailingNotifier:
        def send_job_alert(self, job, snippet="", workplace_type="remote"):
            return False

    class SucceedingNotifier:
        def send_job_alert(self, job, snippet="", workplace_type="remote"):
            return True

    assert (
        tracker_main._deliver_job_alert(
            "LinkedIn",
            sample_job,
            "Short snippet",
            "remote",
            memory_db,
            FailingNotifier(),
            dry_run=False,
            description="Full description with pytest and Playwright",
            archive=archive,
        )
        is False
    )
    assert archive.get_by_url(sample_job["url"]) is None

    assert (
        tracker_main._deliver_job_alert(
            "LinkedIn",
            sample_job,
            "Short snippet",
            "remote",
            memory_db,
            SucceedingNotifier(),
            dry_run=False,
            description="Full description with pytest and Playwright",
            archive=archive,
        )
        is True
    )
    stored = archive.get_by_url(sample_job["url"])
    assert stored is not None
    assert "Full description with pytest and Playwright" in stored["description"]


def test_failed_fetches_cool_down_for_a_day_and_stop_after_the_limit(tmp_path):
    archive = JobDescriptionArchive(tmp_path / "job_descriptions.db")
    url = "https://www.linkedin.com/jobs/view/sdet-4490000001"
    now = datetime(2026, 12, 27, 13, 0, tzinfo=timezone.utc)
    assert archive.can_retry_fetch(url, now)

    for attempt in range(MAX_FETCH_FAILURES):
        archive.record_fetch_failure(url + "/?utm_source=x", now + timedelta(days=attempt))
        assert not archive.can_retry_fetch(url, now + timedelta(days=attempt, hours=23))

    assert not archive.can_retry_fetch(url, now + timedelta(days=60))
    assert archive.can_retry_fetch("https://www.linkedin.com/jobs/view/sdet-4490000002", now)
