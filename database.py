"""
SQLite Database manager for tracking seen LinkedIn jobs.
"""

import contextlib
import hashlib
import re
import sqlite3
import datetime
import os
from contextlib import contextmanager
from typing import Dict, Any


_COMPANY_SUFFIX_RE = re.compile(
    r"\b(?:inc|llc|ltd|limited|plc|gmbh|corp|corporation|co|group|holdings|"
    r"ukraine|ireland|poland|germany|france|spain|portugal|uk|usa|us|eu|emea|remote|global)\b\.?",
    re.IGNORECASE,
)
_AGENCY_COMPANY_RE = re.compile(
    r"\b(?:recruitment|recruiting|staffing|human\s+capital|talent|headhunt\w*|"
    r"employment|agency|search\s+partners|executive\s+search)\b",
    re.IGNORECASE,
)
_AGGREGATOR_COMPANIES = {"jobgether", "proxify", "bairesdev", "crossover", "toptal"}
_GENERIC_COMPANIES = {"", "unknown", "unknown company", "confidential", "stealth"}


def _norm_text(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip().lower()


def normalize_company_name(company: Any) -> str:
    """Normalize a company name by removing punctuation and trailing legal/country suffixes."""
    text = _norm_text(company)
    text = re.sub(r"[,.;:()\[\]]+", " ", text)
    text = _COMPANY_SUFFIX_RE.sub(" ", text)
    return re.sub(r"\s+", " ", text).strip()


def _is_agency_company(company: Any) -> bool:
    return bool(_AGENCY_COMPANY_RE.search(str(company or "")))


def compute_job_fingerprint(job: Dict[str, Any], description: str = "") -> str:
    """Compute a deterministic content hash to prevent duplicate repost/cross-source alerts."""
    title = _norm_text(job.get("title", ""))
    company = _norm_text(job.get("company", ""))
    desc_text = _norm_text(description or job.get("description", ""))
    if len(desc_text) >= 60:
        payload = f"{title}\n{company}\n{desc_text}"
    else:
        location = _norm_text(job.get("location", ""))
        payload = f"{title}\n{company}\n{location}\n{desc_text}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def compute_title_company_fingerprint(job: Dict[str, Any]) -> str:
    """Secondary cross-source fingerprint for specific direct-employer roles.

    Returns an empty string for agencies, generic titles, or missing/unknown companies
    so distinct agency roles with identical generic titles are never suppressed.
    """
    raw_company = str(job.get("company", "") or "")
    if _is_agency_company(raw_company):
        return ""
    norm_title = _norm_text(job.get("title", ""))
    norm_company = normalize_company_name(raw_company)
    if not norm_title or norm_company in _GENERIC_COMPANIES:
        return ""
    if len(norm_title.split()) < 3:
        return ""
    return "tc:" + hashlib.sha256(f"{norm_title}\n{norm_company}".encode("utf-8")).hexdigest()[:40]


def compute_aggregator_title_fingerprint(job: Dict[str, Any]) -> str:
    """Fingerprint very specific titles so aggregator reposts (e.g. Jobgether on LinkedIn) match."""
    norm_title = _norm_text(job.get("title", ""))
    if len(norm_title.split()) < 5:
        return ""
    return "at:" + hashlib.sha256(norm_title.encode("utf-8")).hexdigest()[:40]


class JobDatabase:
    def __init__(self, db_path: str = "jobs_seen.db"):
        self.db_path = db_path
        self._init_db()

    def _get_connection(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    @contextmanager
    def _session(self):
        """Open a SQLite connection, commit/rollback transaction, and always close."""
        with contextlib.closing(self._get_connection()) as conn:
            with conn:
                yield conn

    def _init_db(self):
        with self._session() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS seen_jobs (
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
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS source_sync_state (
                    source TEXT PRIMARY KEY,
                    last_attempt_at TEXT NOT NULL
                )
                """
            )
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS rotation_state (
                    state_key TEXT PRIMARY KEY,
                    next_index INTEGER NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS delivered_fingerprints (
                    fingerprint TEXT PRIMARY KEY,
                    job_id TEXT,
                    title TEXT,
                    company TEXT,
                    first_seen_at TEXT
                )
                """
            )
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS source_health (
                    source TEXT PRIMARY KEY,
                    last_run_at TEXT,
                    last_ok_at TEXT,
                    last_scanned INTEGER,
                    consecutive_zero_runs INTEGER DEFAULT 0,
                    last_error TEXT DEFAULT ''
                )
                """
            )
            conn.commit()

    def claim_next_rotation_index(self, state_key: str, item_count: int) -> int:
        """Atomically return and advance a persisted round-robin cursor."""
        if item_count <= 0:
            raise ValueError("item_count must be greater than zero")

        now = datetime.datetime.now(datetime.timezone.utc).isoformat()
        with self._session() as conn:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute(
                "SELECT next_index FROM rotation_state WHERE state_key = ?", (state_key,)
            ).fetchone()
            current_index = int(row[0]) % item_count if row else 0
            next_index = (current_index + 1) % item_count
            conn.execute(
                "INSERT INTO rotation_state(state_key, next_index, updated_at) VALUES (?, ?, ?) "
                "ON CONFLICT(state_key) DO UPDATE SET "
                "next_index = excluded.next_index, updated_at = excluded.updated_at",
                (state_key, next_index, now),
            )
            conn.commit()
        return current_index

    def claim_source_poll(self, source: str, min_interval_seconds: int = 3600) -> bool:
        """Atomically rate-limit a source across local and GitHub Actions runs."""
        now = datetime.datetime.now(datetime.timezone.utc)
        with self._session() as conn:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute(
                "SELECT last_attempt_at FROM source_sync_state WHERE source = ?", (source,)
            ).fetchone()
            if row:
                try:
                    last_attempt = datetime.datetime.fromisoformat(row[0])
                    if (now - last_attempt).total_seconds() < min_interval_seconds:
                        conn.rollback()
                        return False
                except (TypeError, ValueError):
                    pass
            conn.execute(
                "INSERT INTO source_sync_state(source, last_attempt_at) VALUES (?, ?) "
                "ON CONFLICT(source) DO UPDATE SET last_attempt_at = excluded.last_attempt_at",
                (source, now.isoformat()),
            )
            conn.commit()
        return True

    def is_seen(self, job_id: str) -> bool:
        with self._session() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT 1 FROM seen_jobs WHERE job_id = ?", (job_id,))
            return cursor.fetchone() is not None

    def _delivered_fingerprints_for_check(self, job: Dict[str, Any], description: str = "") -> list[str]:
        keys = [compute_job_fingerprint(job, description)]
        tc_key = compute_title_company_fingerprint(job)
        if tc_key:
            keys.append(tc_key)
        norm_company = normalize_company_name(job.get("company", ""))
        if norm_company in _AGGREGATOR_COMPANIES or str(job.get("id", "")).startswith("jobgether_"):
            at_key = compute_aggregator_title_fingerprint(job)
            if at_key:
                keys.append(at_key)
        return keys

    def _delivered_fingerprints_for_store(self, job: Dict[str, Any], description: str = "") -> list[str]:
        keys = [compute_job_fingerprint(job, description)]
        tc_key = compute_title_company_fingerprint(job)
        if tc_key:
            keys.append(tc_key)
        at_key = compute_aggregator_title_fingerprint(job)
        if at_key:
            keys.append(at_key)
        return keys

    def is_duplicate_delivered(self, job: Dict[str, Any], description: str = "") -> bool:
        """Return True if an equivalent alert was already delivered (exact or cross-source match)."""
        keys = self._delivered_fingerprints_for_check(job, description)
        placeholders = ",".join("?" for _ in keys)
        with self._session() as conn:
            row = conn.execute(
                f"SELECT 1 FROM delivered_fingerprints WHERE fingerprint IN ({placeholders}) LIMIT 1",
                tuple(keys),
            ).fetchone()
            return row is not None

    def mark_delivered(self, job: Dict[str, Any], description: str = "") -> None:
        """Persist the content and cross-source fingerprints of a delivered job alert."""
        keys = self._delivered_fingerprints_for_store(job, description)
        now = datetime.datetime.now(datetime.timezone.utc).isoformat()
        with self._session() as conn:
            conn.executemany(
                """
                INSERT OR IGNORE INTO delivered_fingerprints (
                    fingerprint, job_id, title, company, first_seen_at
                ) VALUES (?, ?, ?, ?, ?)
                """,
                [
                    (
                        fp,
                        job.get("id", ""),
                        job.get("title", ""),
                        job.get("company", ""),
                        now,
                    )
                    for fp in keys
                ],
            )
            conn.commit()

    def add_job(self, job: Dict[str, Any]):
        with self._session() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT OR IGNORE INTO seen_jobs (
                    job_id, title, company, location, url, posted_date, keyword, first_seen_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    job["id"],
                    job.get("title", ""),
                    job.get("company", ""),
                    job.get("location", ""),
                    job.get("url", ""),
                    job.get("posted_date", ""),
                    job.get("keyword", ""),
                    datetime.datetime.now(datetime.timezone.utc).isoformat(),
                ),
            )
            conn.commit()

    def record_source_health(self, source: str, scanned: int, error: str = "") -> None:
        """Record the outcome of a source poll for silent-failure monitoring."""
        source_name = str(source or "").strip()
        if not source_name:
            return
        now = datetime.datetime.now(datetime.timezone.utc).isoformat()
        scanned_int = max(0, int(scanned or 0))
        err_text = str(error or "").strip()[:300]

        with self._session() as conn:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute(
                "SELECT last_ok_at, consecutive_zero_runs FROM source_health WHERE source = ?",
                (source_name,),
            ).fetchone()
            prev_last_ok_at = row[0] if row else None
            prev_zero_runs = int(row[1] or 0) if row else 0

            if err_text:
                last_ok_at = prev_last_ok_at
                zero_runs = prev_zero_runs
                stored_error = err_text
            elif scanned_int > 0:
                last_ok_at = now
                zero_runs = 0
                stored_error = ""
            else:
                last_ok_at = prev_last_ok_at
                zero_runs = prev_zero_runs + 1
                stored_error = ""

            conn.execute(
                """
                INSERT INTO source_health (
                    source, last_run_at, last_ok_at, last_scanned, consecutive_zero_runs, last_error
                ) VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(source) DO UPDATE SET
                    last_run_at = excluded.last_run_at,
                    last_ok_at = excluded.last_ok_at,
                    last_scanned = excluded.last_scanned,
                    consecutive_zero_runs = excluded.consecutive_zero_runs,
                    last_error = excluded.last_error
                """,
                (source_name, now, last_ok_at, scanned_int, zero_runs, stored_error),
            )
            conn.commit()

    def get_source_health(self) -> list[Dict[str, Any]]:
        """Return health rows ordered with errors and longest zero-run streaks first."""
        with self._session() as conn:
            rows = conn.execute(
                """
                SELECT source, last_run_at, last_ok_at, last_scanned, consecutive_zero_runs, last_error
                FROM source_health
                ORDER BY
                    CASE WHEN COALESCE(last_error, '') != '' THEN 0 ELSE 1 END,
                    consecutive_zero_runs DESC,
                    source ASC
                """
            ).fetchall()
        return [
            {
                "source": row[0],
                "last_run_at": row[1],
                "last_ok_at": row[2],
                "last_scanned": int(row[3] or 0),
                "consecutive_zero_runs": int(row[4] or 0),
                "last_error": row[5] or "",
            }
            for row in rows
        ]

    def count_seen(self) -> int:
        with self._session() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM seen_jobs")
            row = cursor.fetchone()
            return row[0] if row else 0

    def merge_from(self, source_db_path: str) -> int:
        """
        Merge seen jobs from another SQLite database file into this database.
        Uses INSERT OR IGNORE to safely deduplicate records.
        Returns the count of newly inserted records.
        """
        if not os.path.exists(source_db_path):
            return 0

        with self._session() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM seen_jobs")
            count_before = cursor.fetchone()[0]

            conn.execute("ATTACH DATABASE ? AS source_db", (source_db_path,))
            conn.execute(
                """
                INSERT OR IGNORE INTO seen_jobs (
                    job_id, title, company, location, url, posted_date, keyword, first_seen_at
                )
                SELECT
                    job_id, title, company, location, url, posted_date, keyword, first_seen_at
                FROM source_db.seen_jobs
                """
            )
            source_tables = {
                row[0] for row in conn.execute(
                    "SELECT name FROM source_db.sqlite_master WHERE type = 'table'"
                )
            }
            if "source_sync_state" in source_tables:
                conn.execute(
                    """
                    INSERT INTO source_sync_state(source, last_attempt_at)
                    SELECT source, last_attempt_at FROM source_db.source_sync_state
                    WHERE 1
                    ON CONFLICT(source) DO UPDATE SET last_attempt_at =
                        CASE WHEN excluded.last_attempt_at > source_sync_state.last_attempt_at
                        THEN excluded.last_attempt_at ELSE source_sync_state.last_attempt_at END
                    """
                )
            if "rotation_state" in source_tables:
                conn.execute(
                    """
                    INSERT INTO rotation_state(state_key, next_index, updated_at)
                    SELECT state_key, next_index, updated_at FROM source_db.rotation_state
                    WHERE 1
                    ON CONFLICT(state_key) DO UPDATE SET
                        next_index = CASE
                            WHEN excluded.updated_at > rotation_state.updated_at
                            THEN excluded.next_index ELSE rotation_state.next_index END,
                        updated_at = CASE
                            WHEN excluded.updated_at > rotation_state.updated_at
                            THEN excluded.updated_at ELSE rotation_state.updated_at END
                    """
                )
            if "delivered_fingerprints" in source_tables:
                conn.execute(
                    """
                    INSERT OR IGNORE INTO delivered_fingerprints (
                        fingerprint, job_id, title, company, first_seen_at
                    )
                    SELECT
                        fingerprint, job_id, title, company, first_seen_at
                    FROM source_db.delivered_fingerprints
                    """
                )
            if "source_health" in source_tables:
                conn.execute(
                    """
                    INSERT INTO source_health (
                        source, last_run_at, last_ok_at, last_scanned, consecutive_zero_runs, last_error
                    )
                    SELECT
                        source, last_run_at, last_ok_at, last_scanned, consecutive_zero_runs, last_error
                    FROM source_db.source_health
                    WHERE 1
                    ON CONFLICT(source) DO UPDATE SET
                        last_run_at = CASE
                            WHEN COALESCE(excluded.last_run_at, '') > COALESCE(source_health.last_run_at, '')
                            THEN excluded.last_run_at ELSE source_health.last_run_at END,
                        last_ok_at = CASE
                            WHEN COALESCE(excluded.last_run_at, '') > COALESCE(source_health.last_run_at, '')
                            THEN excluded.last_ok_at ELSE source_health.last_ok_at END,
                        last_scanned = CASE
                            WHEN COALESCE(excluded.last_run_at, '') > COALESCE(source_health.last_run_at, '')
                            THEN excluded.last_scanned ELSE source_health.last_scanned END,
                        consecutive_zero_runs = CASE
                            WHEN COALESCE(excluded.last_run_at, '') > COALESCE(source_health.last_run_at, '')
                            THEN excluded.consecutive_zero_runs ELSE source_health.consecutive_zero_runs END,
                        last_error = CASE
                            WHEN COALESCE(excluded.last_run_at, '') > COALESCE(source_health.last_run_at, '')
                            THEN excluded.last_error ELSE source_health.last_error END
                    """
                )
            conn.commit()
            try:
                conn.execute("DETACH DATABASE source_db")
            except Exception:
                pass

            cursor.execute("SELECT COUNT(*) FROM seen_jobs")
            count_after = cursor.fetchone()[0]
            return count_after - count_before
