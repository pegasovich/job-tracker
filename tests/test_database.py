import contextlib
import datetime
import sqlite3

import pytest

from database import JobDatabase


class TestJobDatabase:
    """Tests for SQLite database operations and deduplication."""

    def test_init_creates_table(self, memory_db):
        """Verifies that the seen_jobs table is properly initialized."""
        with memory_db._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='seen_jobs'"
            )
            assert cursor.fetchone() is not None

    def test_is_seen_returns_false_for_unknown_job(self, memory_db):
        """Unseen job ID should return False."""
        assert memory_db.is_seen("non_existent_id") is False
        assert memory_db.count_seen() == 0

    def test_add_job_marks_as_seen(self, memory_db, sample_job):
        """Adding a job should mark it as seen and increment counter."""
        memory_db.add_job(sample_job)

        assert memory_db.is_seen(sample_job["id"]) is True
        assert memory_db.count_seen() == 1

    def test_deduplication_ignores_duplicate_inserts(self, memory_db, sample_job):
        """Inserting the same job ID multiple times must not crash and count must stay 1."""
        memory_db.add_job(sample_job)
        # Attempt to insert identical job again
        memory_db.add_job(sample_job)

        assert memory_db.count_seen() == 1
        assert memory_db.is_seen(sample_job["id"]) is True

    def test_multiple_unique_jobs(self, memory_db, sample_job):
        """Adding multiple distinct jobs increments total count properly."""
        job2 = sample_job.copy()
        job2["id"] = "linkedin_789012"
        job2["title"] = "QA Lead"

        memory_db.add_job(sample_job)
        memory_db.add_job(job2)

        assert memory_db.count_seen() == 2
        assert memory_db.is_seen("linkedin_123456") is True
        assert memory_db.is_seen("linkedin_789012") is True

    def test_merge_from_adds_new_records_and_ignores_duplicates(self, tmp_path, sample_job):
        """merge_from should safely merge records from another db file without duplicates."""
        from database import JobDatabase

        db1_path = str(tmp_path / "db1.db")
        db2_path = str(tmp_path / "db2.db")

        db1 = JobDatabase(db1_path)
        db2 = JobDatabase(db2_path)

        db1.add_job(sample_job)  # id: linkedin_123456

        job2 = sample_job.copy()
        job2["id"] = "linkedin_999999"
        job2["title"] = "SDET II"
        db2.add_job(sample_job)  # duplicate of db1
        db2.add_job(job2)        # new unique job

        added = db1.merge_from(db2_path)
        assert added == 1
        assert db1.count_seen() == 2
        assert db1.is_seen("linkedin_123456") is True
        assert db1.is_seen("linkedin_999999") is True

    def test_merge_from_non_existent_file(self, tmp_path):
        """merge_from should return 0 if source database file does not exist."""
        from database import JobDatabase

        db_path = str(tmp_path / "db.db")
        db = JobDatabase(db_path)
        added = db.merge_from(str(tmp_path / "does_not_exist.db"))
        assert added == 0

    def test_rotation_cursor_persists_and_wraps(self, tmp_path):
        from database import JobDatabase

        db_path = str(tmp_path / "rotation.db")
        db = JobDatabase(db_path)

        assert db.claim_next_rotation_index("linkedin_search", 3) == 0
        assert db.claim_next_rotation_index("linkedin_search", 3) == 1

        reopened = JobDatabase(db_path)
        assert reopened.claim_next_rotation_index("linkedin_search", 3) == 2
        assert reopened.claim_next_rotation_index("linkedin_search", 3) == 0

    def test_rotation_cursor_is_merged_from_cloud_database(self, tmp_path):
        from database import JobDatabase

        target = JobDatabase(str(tmp_path / "target.db"))
        source = JobDatabase(str(tmp_path / "source.db"))
        assert target.claim_next_rotation_index("linkedin_search", 4) == 0
        assert source.claim_next_rotation_index("linkedin_search", 4) == 0
        assert source.claim_next_rotation_index("linkedin_search", 4) == 1
        with target._get_connection() as conn:
            conn.execute(
                "UPDATE rotation_state SET updated_at = ? WHERE state_key = ?",
                ("2026-11-24T10:00:00+00:00", "linkedin_search"),
            )
        with source._get_connection() as conn:
            conn.execute(
                "UPDATE rotation_state SET updated_at = ? WHERE state_key = ?",
                ("2026-11-24T11:00:00+00:00", "linkedin_search"),
            )

        assert target.merge_from(source.db_path) == 0
        assert target.claim_next_rotation_index("linkedin_search", 4) == 2

    def test_rotation_cursor_requires_at_least_one_item(self, memory_db):
        with pytest.raises(ValueError, match="item_count"):
            memory_db.claim_next_rotation_index("linkedin_search", 0)

    def test_delivered_fingerprint_deduplicates_reposts_and_merges(self, tmp_path):
        from database import JobDatabase

        db1 = JobDatabase(str(tmp_path / "db1.db"))
        db2 = JobDatabase(str(tmp_path / "db2.db"))

        job_one = {
            "id": "archer_loxo-306179-qa-automation-lead-1795004714",
            "title": "QA Automation Lead",
            "company": "Archer Recruitment",
            "location": "Remote",
            "description": "Work from anywhere in the EU fully remote leading AI-driven QA automation.",
        }
        job_repost = {
            "id": "archer_loxo-217517-qa-automation-lead-1794910913",
            "title": "QA Automation Lead",
            "company": "Archer Recruitment",
            "location": "Remote",
            "description": "Work from anywhere in the EU fully remote leading AI-driven QA automation.",
        }
        job_distinct = {
            "id": "archer_loxo-999999-qa-automation-lead-1799999999",
            "title": "QA Automation Lead",
            "company": "Archer Recruitment",
            "location": "Remote",
            "description": "Lead PlayWright and Java automation for a Dublin FinTech payments platform.",
        }

        assert db1.is_duplicate_delivered(job_one) is False
        db1.mark_delivered(job_one)

        assert db1.is_duplicate_delivered(job_repost) is True
        assert db1.is_duplicate_delivered(job_distinct) is False

        db2.merge_from(db1.db_path)
        assert db2.is_duplicate_delivered(job_repost) is True
        assert db2.is_duplicate_delivered(job_distinct) is False

    def test_cross_source_title_company_and_aggregator_dedupe(self, memory_db):
        original = {
            "id": "dou_382650",
            "title": "Junior Java SDET",
            "company": "Akvelon Ukraine",
            "location": "Remote",
            "description": "DOU posting text mentioning Java, Selenium, REST API, and CI/CD pipelines.",
        }
        cross_post = {
            "id": "djinni_862656",
            "title": "Junior Java SDET",
            "company": "Akvelon",
            "location": "Remote (Europe)",
            "description": "Djinni posting with completely different wording and formatting.",
        }
        memory_db.mark_delivered(original)
        assert memory_db.is_duplicate_delivered(cross_post) is True

        # Specific 5+ word title posted by a direct employer should also catch aggregator reposts.
        welo = {
            "id": "jobgether_6b241c8429a150d7357ab8be",
            "title": "Kazakh Localization QA Tester / Proofreader",
            "company": "Welo Global",
            "location": "Remote",
            "description": "",
        }
        linkedin_agg = {
            "id": "4502463195",
            "title": "Kazakh Localization QA Tester / Proofreader",
            "company": "Jobgether",
            "location": "Ireland",
            "description": "Full LinkedIn copy of the same role with lots of extra boilerplate text.",
        }
        memory_db.mark_delivered(welo)
        assert memory_db.is_duplicate_delivered(linkedin_agg) is True

    def test_punctuation_does_not_hide_a_repeat(self, memory_db):
        role = {"id": "ashby_1", "title": "Technical Support Engineer – EMEA", "company": "ClickHouse"}
        memory_db.mark_delivered(role)
        same = {"id": "freehire_2", "title": "Technical Support Engineer - EMEA", "company": "ClickHouse"}
        other = {"id": "freehire_3", "title": "Technical Support Engineer - APAC", "company": "ClickHouse"}
        assert memory_db.is_duplicate_delivered(same) is True
        assert memory_db.is_duplicate_delivered(other) is False
        memory_db.mark_delivered({"id": "dou_1", "title": "QA Engineer (C++)", "company": "Acme"})
        assert not memory_db.is_duplicate_delivered({"id": "djinni_1", "title": "QA Engineer (C#)", "company": "Acme"})

    def test_short_title_repeats_only_across_sources_and_for_a_month(self, memory_db):
        def job(job_id, company="CoinsPaid", description=""):
            return {"id": job_id, "title": "QA Principal", "company": company, "description": description or job_id * 20}

        memory_db.mark_delivered(job("lever_1"))
        assert memory_db.is_duplicate_delivered(job("himalayas_1")) is True
        assert memory_db.is_duplicate_delivered(job("4502463195")) is True
        assert memory_db.is_duplicate_delivered(job("lever_2")) is False  # A second opening on the same board
        assert memory_db.is_duplicate_delivered(job("himalayas_1", company="Other")) is False

        old = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=31)).isoformat()
        with memory_db._session() as conn:
            conn.execute("UPDATE delivered_fingerprints SET first_seen_at = ?", (old,))
            conn.commit()
        assert memory_db.is_duplicate_delivered(job("himalayas_1")) is False
        memory_db.mark_delivered(job("lever_2"))  # A newer delivery starts a new month.
        assert memory_db.is_duplicate_delivered(job("himalayas_1")) is True

    def test_old_deliveries_get_the_new_keys_on_open_and_on_merge(self, tmp_path):
        path = str(tmp_path / "old.db")
        JobDatabase(path)
        recent = datetime.datetime.now(datetime.timezone.utc).isoformat()
        with contextlib.closing(sqlite3.connect(path)) as conn:
            conn.executemany(
                "INSERT INTO delivered_fingerprints VALUES (?, ?, ?, ?, ?)",
                [
                    ("hash1", "dou_1", "QA Engineer – Cikumas", "Cikumas", "2026-12-01T00:00:00+00:00"),
                    ("hash2", "lever_1", "QA Principal", "CoinsPaid", recent),
                ],
            )
            conn.execute("PRAGMA user_version = 0")
            conn.commit()

        merged = JobDatabase(str(tmp_path / "new.db"))
        merged.merge_from(path)
        for db in (merged, JobDatabase(path)):
            assert db.is_duplicate_delivered({"id": "djinni_9", "title": "QA Engineer - Cikumas", "company": "Cikumas"})
            assert db.is_duplicate_delivered({"id": "himalayas_9", "title": "QA Principal", "company": "Coinspaid"})
        with contextlib.closing(sqlite3.connect(path)) as conn:
            assert conn.execute("PRAGMA user_version").fetchone()[0] == 1
            dates = dict(conn.execute("SELECT job_id, MIN(first_seen_at) FROM delivered_fingerprints GROUP BY job_id"))
        assert dates == {"dou_1": "2026-12-01T00:00:00+00:00", "lever_1": recent}


class TestSourceHealth:
    def test_record_source_health_tracks_zero_streaks_resets_and_errors(self, memory_db):
        memory_db.record_source_health("EuroJobs", scanned=12)
        rows = memory_db.get_source_health()
        assert len(rows) == 1
        first_ok = rows[0]["last_ok_at"]
        assert first_ok is not None
        assert rows[0]["consecutive_zero_runs"] == 0
        assert rows[0]["last_error"] == ""

        # Zero runs increment consecutive_zero_runs without clearing last_ok_at
        memory_db.record_source_health("EuroJobs", scanned=0)
        memory_db.record_source_health("EuroJobs", scanned=0)
        row = memory_db.get_source_health()[0]
        assert row["consecutive_zero_runs"] == 2
        assert row["last_ok_at"] == first_ok

        # Errors preserve last_ok_at and truncate message to 300 chars
        long_err = "E" * 400
        memory_db.record_source_health("EuroJobs", scanned=0, error=long_err)
        row = memory_db.get_source_health()[0]
        assert row["last_ok_at"] == first_ok
        assert row["consecutive_zero_runs"] == 2
        assert len(row["last_error"]) == 300

        # Non-zero healthy run resets counter and clears error
        memory_db.record_source_health("EuroJobs", scanned=5)
        row = memory_db.get_source_health()[0]
        assert row["consecutive_zero_runs"] == 0
        assert row["last_error"] == ""
        assert row["last_scanned"] == 5

    def test_merge_from_keeps_newer_source_health_and_handles_legacy_db(self, tmp_path):
        from database import JobDatabase

        target = JobDatabase(str(tmp_path / "target.db"))
        source = JobDatabase(str(tmp_path / "source.db"))
        legacy = tmp_path / "legacy.db"

        # Legacy DB without source_health table
        import sqlite3
        conn = sqlite3.connect(legacy)
        conn.execute(
            "CREATE TABLE seen_jobs (job_id TEXT PRIMARY KEY, title TEXT, company TEXT, "
            "location TEXT, url TEXT, posted_date TEXT, keyword TEXT, first_seen_at TEXT)"
        )
        conn.commit()
        conn.close()
        target.merge_from(str(legacy))

        # Newer row in source should overwrite older row in target
        target.record_source_health("FreeHire", scanned=10)
        with target._session() as conn:
            conn.execute(
                "UPDATE source_health SET last_run_at = '2026-01-01T00:00:00+00:00' WHERE source = 'FreeHire'"
            )
            conn.commit()
        source.record_source_health("FreeHire", scanned=0)
        source.record_source_health("BrokenSource", scanned=0, error="HTTP 503")

        target.merge_from(str(source.db_path))
        rows = target.get_source_health()
        assert rows[0]["source"] == "BrokenSource"
        assert rows[0]["last_error"] == "HTTP 503"
        freehire = next(r for r in rows if r["source"] == "FreeHire")
        assert freehire["consecutive_zero_runs"] == 1
        assert freehire["last_scanned"] == 0
