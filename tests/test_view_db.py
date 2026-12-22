import os
import sqlite3
import pytest
from pathlib import Path
import view_db


def test_view_db_stats(tmp_path, monkeypatch, capsys):
    db_file = tmp_path / "test_jobs.db"
    conn = sqlite3.connect(db_file)
    conn.execute(
        """
        CREATE TABLE seen_jobs (
            job_id TEXT PRIMARY KEY,
            title TEXT,
            company TEXT,
            location TEXT,
            url TEXT,
            posted_date TEXT,
            keyword TEXT,
            first_seen_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    conn.execute(
        """
        INSERT INTO seen_jobs (job_id, title, company, location, url, first_seen_at)
        VALUES ('test_1', 'Senior QA Engineer', 'Acme Corp', 'Remote Ireland', 'https://example.com/1', '2026-11-22T20:00:00')
        """
    )
    conn.commit()
    conn.close()

    monkeypatch.setattr(view_db, "get_db_path", lambda: db_file)

    view_db.show_stats_and_latest(limit=5)
    captured = capsys.readouterr().out
    assert "Всего вакансий в базе: 1" in captured
    assert "Senior QA Engineer @ Acme Corp" in captured

    # Test search
    view_db.show_stats_and_latest(limit=5, search_term="Acme")
    captured_search = capsys.readouterr().out
    assert "Результаты поиска по запросу: 'Acme'" in captured_search
    assert "Acme Corp" in captured_search


def test_view_db_exports(tmp_path, monkeypatch):
    db_file = tmp_path / "test_jobs.db"
    conn = sqlite3.connect(db_file)
    conn.execute(
        """
        CREATE TABLE seen_jobs (
            job_id TEXT PRIMARY KEY,
            title TEXT,
            company TEXT,
            location TEXT,
            url TEXT,
            posted_date TEXT,
            keyword TEXT,
            first_seen_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    conn.execute(
        """
        INSERT INTO seen_jobs (job_id, title, company, location, url, first_seen_at)
        VALUES ('test_1', 'SDET Lead', 'Beta Ltd', 'Remote UK', 'https://example.com/2', '2026-11-22T20:00:00')
        """
    )
    conn.commit()
    conn.close()

    monkeypatch.setattr(view_db, "get_db_path", lambda: db_file)

    csv_path = tmp_path / "output.csv"
    html_path = tmp_path / "output.html"

    view_db.export_csv(str(csv_path))
    assert csv_path.exists()
    assert "SDET Lead" in csv_path.read_text(encoding="utf-8-sig")

    view_db.export_html(str(html_path))
    assert html_path.exists()
    html_text = html_path.read_text(encoding="utf-8")
    assert "SDET Lead" in html_text
    assert 'rel="noopener noreferrer"' in html_text


def test_view_db_export_html_ignores_unsafe_url_schemes(tmp_path, monkeypatch):
    db_file = tmp_path / "test_unsafe.db"
    conn = sqlite3.connect(db_file)
    conn.execute(
        """
        CREATE TABLE seen_jobs (
            job_id TEXT PRIMARY KEY,
            title TEXT,
            company TEXT,
            location TEXT,
            url TEXT,
            posted_date TEXT,
            keyword TEXT,
            first_seen_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    conn.execute(
        """
        INSERT INTO seen_jobs (job_id, title, company, location, url, first_seen_at)
        VALUES ('bad_1', 'QA Engineer', 'Test Co', 'Ireland', 'javascript:alert(1)', '2026-11-22T20:00:00')
        """
    )
    conn.commit()
    conn.close()

    monkeypatch.setattr(view_db, "get_db_path", lambda: db_file)
    html_path = tmp_path / "unsafe.html"
    view_db.export_html(str(html_path))
    assert "javascript:alert(1)" not in html_path.read_text(encoding="utf-8")


def test_view_db_health_report(tmp_path, monkeypatch, capsys):
    db_file = tmp_path / "test_health.db"
    conn = sqlite3.connect(db_file)
    conn.execute(
        """
        CREATE TABLE source_health (
            source TEXT PRIMARY KEY,
            last_run_at TEXT,
            last_ok_at TEXT,
            last_scanned INTEGER,
            consecutive_zero_runs INTEGER DEFAULT 0,
            last_error TEXT DEFAULT ''
        )
        """
    )
    conn.execute(
        """
        INSERT INTO source_health (source, last_run_at, last_ok_at, last_scanned, consecutive_zero_runs, last_error)
        VALUES ('HealthySource', '2026-12-22T00:00:00+00:00', '2026-12-22T00:00:00+00:00', 10, 0, ''),
               ('ZeroSource', '2026-12-22T00:00:00+00:00', '2026-12-20T00:00:00+00:00', 0, 7, ''),
               ('ErrorSource', '2026-12-22T00:00:00+00:00', NULL, 0, 1, 'HTTP 503')
        """
    )
    conn.commit()
    conn.close()

    monkeypatch.setattr(view_db, "get_db_path", lambda: db_file)
    view_db.show_source_health()
    out = capsys.readouterr().out
    assert "СОСТОЯНИЕ ИСТОЧНИКОВ (3)" in out
    assert out.index("ErrorSource") < out.index("ZeroSource") < out.index("HealthySource")
    assert "HTTP 503" in out


def test_view_db_health_missing_table(tmp_path, monkeypatch, capsys):
    db_file = tmp_path / "no_health.db"
    conn = sqlite3.connect(db_file)
    conn.execute("CREATE TABLE seen_jobs (job_id TEXT PRIMARY KEY)")
    conn.commit()
    conn.close()

    monkeypatch.setattr(view_db, "get_db_path", lambda: db_file)
    view_db.show_source_health()
    assert "source_health" in capsys.readouterr().out
