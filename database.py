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
from typing import Any, Dict, Optional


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


# Bumped when the delivery keys below change; older databases then get the new keys once.
_DELIVERY_KEYS_VERSION = 1
SHORT_TITLE_MATCH_DAYS = 30


def _norm_text(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip().lower()


def _norm_title(value: Any) -> str:
    """Normalize a title so dashes, brackets and commas do not hide a repeat ("+" and "#" keep C++ and C#)."""
    return " ".join(re.sub(r"[^\w+#]+", " ", _norm_text(value)).split())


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
    return _title_company_key(job, "tc:") if len(_norm_title(job.get("title", "")).split()) >= 3 else ""


def compute_short_title_fingerprint(job: Dict[str, Any]) -> str:
    """Key for one- and two-word titles such as "QA Principal".

    A company can have several roles with so short a title, so callers accept a match
    only from another source and within SHORT_TITLE_MATCH_DAYS.
    """
    return _title_company_key(job, "ts:") if len(_norm_title(job.get("title", "")).split()) < 3 else ""


def _title_company_key(job: Dict[str, Any], prefix: str) -> str:
    raw_company = str(job.get("company", "") or "")
    norm_title = _norm_title(job.get("title", ""))
    norm_company = normalize_company_name(raw_company)
    if not norm_title or norm_company in _GENERIC_COMPANIES or _is_agency_company(raw_company):
        return ""
    return prefix + hashlib.sha256(f"{norm_title}\n{norm_company}".encode("utf-8")).hexdigest()[:40]


def _source_prefix(job_id: Any) -> str:
    """Return the source part of a job ID ("lever_ab12" -> "lever"); LinkedIn IDs are bare numbers."""
    head, separator, _ = str(job_id or "").partition("_")
    return head if separator else "linkedin"


def compute_aggregator_title_fingerprint(job: Dict[str, Any]) -> str:
    """Fingerprint very specific titles so aggregator reposts (e.g. Jobgether on LinkedIn) match."""
    norm_title = _norm_title(job.get("title", ""))
    if len(norm_title.split()) < 5:
        return ""
    return "at:" + hashlib.sha256(norm_title.encode("utf-8")).hexdigest()[:40]


def _cross_source_keys(job: Dict[str, Any]) -> list[str]:
    keys = (
        compute_title_company_fingerprint(job),
        compute_short_title_fingerprint(job),
        compute_aggregator_title_fingerprint(job),
    )
    return [key for key in keys if key]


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
            health_columns = {row[1] for row in cursor.execute("PRAGMA table_info(source_health)")}
            for column, definition in (
                ("consecutive_error_runs", "INTEGER DEFAULT 0"),
                ("alert_kind", "TEXT DEFAULT ''"),
                ("first_run_at", "TEXT"),
            ):
                if column not in health_columns:
                    cursor.execute(f"ALTER TABLE source_health ADD COLUMN {column} {definition}")
            cursor.execute("UPDATE source_health SET first_run_at = last_run_at WHERE first_run_at IS NULL")
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS skip_digest (
                    job_id TEXT PRIMARY KEY,
                    title TEXT,
                    company TEXT,
                    url TEXT,
                    score INTEGER,
                    queued_at TEXT NOT NULL,
                    sent_at TEXT
                )
                """
            )
            if cursor.execute("PRAGMA user_version").fetchone()[0] < _DELIVERY_KEYS_VERSION:
                self._add_missing_delivery_keys(conn)
                cursor.execute(f"PRAGMA user_version = {_DELIVERY_KEYS_VERSION}")
            conn.commit()

    @staticmethod
    def _add_missing_delivery_keys(conn: sqlite3.Connection) -> None:
        """Compute the current cross-source keys for deliveries stored by older versions."""
        rows = conn.execute(
            "SELECT DISTINCT job_id, title, company, first_seen_at FROM delivered_fingerprints ORDER BY first_seen_at"
        ).fetchall()
        for job_id, title, company, first_seen_at in rows:
            job = {"id": job_id, "title": title, "company": company}
            JobDatabase._store_delivery_keys(conn, job, _cross_source_keys(job), first_seen_at)

    @staticmethod
    def _store_delivery_keys(conn: sqlite3.Connection, job: Dict[str, Any], keys: list[str], when: str) -> None:
        # A short-title key counts for a limited time, so it keeps the latest delivery; other keys keep the first.
        conn.executemany(
            """
            INSERT INTO delivered_fingerprints (fingerprint, job_id, title, company, first_seen_at)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(fingerprint) DO UPDATE SET
                job_id = excluded.job_id, first_seen_at = excluded.first_seen_at
            WHERE excluded.fingerprint LIKE 'ts:%' AND excluded.first_seen_at > delivered_fingerprints.first_seen_at
            """,
            [(key, job.get("id", ""), job.get("title", ""), job.get("company", ""), when) for key in keys],
        )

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

    def is_duplicate_delivered(self, job: Dict[str, Any], description: str = "") -> bool:
        """Return True if an equivalent alert was already delivered (exact or cross-source match)."""
        keys = self._delivered_fingerprints_for_check(job, description)
        placeholders = ",".join("?" for _ in keys)
        with self._session() as conn:
            row = conn.execute(
                f"SELECT 1 FROM delivered_fingerprints WHERE fingerprint IN ({placeholders}) LIMIT 1",
                tuple(keys),
            ).fetchone()
            if row is not None:
                return True
            short_key = compute_short_title_fingerprint(job)
            if not short_key:
                return False
            row = conn.execute(
                "SELECT job_id, first_seen_at FROM delivered_fingerprints WHERE fingerprint = ?", (short_key,)
            ).fetchone()
        oldest = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=SHORT_TITLE_MATCH_DAYS)
        return bool(
            row and _source_prefix(row[0]) != _source_prefix(job.get("id")) and (row[1] or "") >= oldest.isoformat()
        )

    def mark_delivered(self, job: Dict[str, Any], description: str = "") -> None:
        """Persist the content and cross-source fingerprints of a delivered job alert."""
        keys = [compute_job_fingerprint(job, description), *_cross_source_keys(job)]
        now = datetime.datetime.now(datetime.timezone.utc).isoformat()
        with self._session() as conn:
            self._store_delivery_keys(conn, job, keys, now)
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
                "SELECT last_ok_at, consecutive_zero_runs, consecutive_error_runs "
                "FROM source_health WHERE source = ?",
                (source_name,),
            ).fetchone()
            prev_last_ok_at = row[0] if row else None
            prev_zero_runs = int(row[1] or 0) if row else 0
            error_runs = (int(row[2] or 0) if row else 0) + 1 if err_text else 0

            stored_error = err_text
            if scanned_int > 0:  # Possibly with some job pages refused
                last_ok_at = now
                zero_runs = 0
            else:
                last_ok_at = prev_last_ok_at
                zero_runs = prev_zero_runs + (0 if err_text else 1)

            conn.execute(
                """
                INSERT INTO source_health (
                    source, last_run_at, last_ok_at, last_scanned, consecutive_zero_runs, last_error,
                    consecutive_error_runs, first_run_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(source) DO UPDATE SET
                    last_run_at = excluded.last_run_at,
                    last_ok_at = excluded.last_ok_at,
                    last_scanned = excluded.last_scanned,
                    consecutive_zero_runs = excluded.consecutive_zero_runs,
                    last_error = excluded.last_error,
                    consecutive_error_runs = excluded.consecutive_error_runs
                """,
                (source_name, now, last_ok_at, scanned_int, zero_runs, stored_error, error_runs, now),
            )
            conn.commit()

    def set_source_alert(self, source: str, kind: str) -> None:
        """Remember which problem was reported for a source ("" once it has recovered)."""
        with self._session() as conn:
            conn.execute("UPDATE source_health SET alert_kind = ? WHERE source = ?", (kind, source))
            conn.commit()

    def queue_skip_job(self, job: Dict[str, Any], score: Optional[int] = None) -> None:
        """Hold a low-match job for the daily digest."""
        now = datetime.datetime.now(datetime.timezone.utc).isoformat()
        with self._session() as conn:
            conn.execute(
                "INSERT OR IGNORE INTO skip_digest (job_id, title, company, url, score, queued_at) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (job["id"], job.get("title", ""), job.get("company", ""), job.get("url", ""), score, now),
            )
            conn.commit()

    def get_pending_skip_jobs(self) -> list[Dict[str, Any]]:
        with self._session() as conn:
            rows = conn.execute(
                "SELECT job_id, title, company, url, score FROM skip_digest "
                "WHERE sent_at IS NULL ORDER BY score DESC, queued_at"
            ).fetchall()
        return [dict(zip(("id", "title", "company", "url", "score"), row)) for row in rows]

    def last_skip_digest_at(self) -> str:
        """Return the ISO timestamp of the latest digest, or "" if none was sent."""
        with self._session() as conn:
            row = conn.execute("SELECT MAX(sent_at) FROM skip_digest").fetchone()
        return (row[0] if row else "") or ""

    def mark_skip_jobs_sent(self, job_ids: list[str]) -> None:
        now = datetime.datetime.now(datetime.timezone.utc).isoformat()
        with self._session() as conn:
            conn.executemany(
                "UPDATE skip_digest SET sent_at = ? WHERE job_id = ?", [(now, job_id) for job_id in job_ids]
            )
            conn.commit()

    def get_source_health(self) -> list[Dict[str, Any]]:
        """Return health rows ordered with errors and longest zero-run streaks first."""
        with self._session() as conn:
            rows = conn.execute(
                """
                SELECT source, last_run_at, last_ok_at, last_scanned, consecutive_zero_runs, last_error,
                       consecutive_error_runs, alert_kind, first_run_at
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
                "consecutive_error_runs": int(row[6] or 0),
                "alert_kind": row[7] or "",
                "first_run_at": row[8] or "",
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
                    INSERT INTO delivered_fingerprints (
                        fingerprint, job_id, title, company, first_seen_at
                    )
                    SELECT
                        fingerprint, job_id, title, company, first_seen_at
                    FROM source_db.delivered_fingerprints
                    WHERE 1
                    ON CONFLICT(fingerprint) DO UPDATE SET
                        job_id = excluded.job_id, first_seen_at = excluded.first_seen_at
                    WHERE excluded.fingerprint LIKE 'ts:%'
                        AND excluded.first_seen_at > delivered_fingerprints.first_seen_at
                    """
                )
                source_version = conn.execute("PRAGMA source_db.user_version").fetchone()[0]
                if source_version < _DELIVERY_KEYS_VERSION:
                    self._add_missing_delivery_keys(conn)
            if "skip_digest" in source_tables:
                # Rows are kept after sending so a merge cannot put a sent job back in the queue.
                conn.execute(
                    """
                    INSERT INTO skip_digest (job_id, title, company, url, score, queued_at, sent_at)
                    SELECT job_id, title, company, url, score, queued_at, sent_at
                    FROM source_db.skip_digest
                    WHERE 1
                    ON CONFLICT(job_id) DO UPDATE SET
                        sent_at = COALESCE(skip_digest.sent_at, excluded.sent_at)
                    """
                )
            if "source_health" in source_tables:
                source_columns = {
                    row[1] for row in conn.execute("PRAGMA source_db.table_info(source_health)")
                }
                error_runs_sql = "consecutive_error_runs" if "consecutive_error_runs" in source_columns else "0"
                alert_kind_sql = "alert_kind" if "alert_kind" in source_columns else "''"
                first_run_sql = "first_run_at" if "first_run_at" in source_columns else "last_run_at"
                conn.execute(
                    f"""
                    INSERT INTO source_health (
                        source, last_run_at, last_ok_at, last_scanned, consecutive_zero_runs, last_error,
                        consecutive_error_runs, alert_kind, first_run_at
                    )
                    SELECT
                        source, last_run_at, last_ok_at, last_scanned, consecutive_zero_runs, last_error,
                        {error_runs_sql}, {alert_kind_sql}, {first_run_sql}
                    FROM source_db.source_health
                    WHERE 1
                    ON CONFLICT(source) DO UPDATE SET
                        first_run_at = MIN(
                            COALESCE(source_health.first_run_at, excluded.first_run_at),
                            COALESCE(excluded.first_run_at, source_health.first_run_at)
                        ),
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
                            THEN excluded.last_error ELSE source_health.last_error END,
                        consecutive_error_runs = CASE
                            WHEN COALESCE(excluded.last_run_at, '') > COALESCE(source_health.last_run_at, '')
                            THEN excluded.consecutive_error_runs ELSE source_health.consecutive_error_runs END,
                        alert_kind = CASE
                            WHEN COALESCE(excluded.last_run_at, '') > COALESCE(source_health.last_run_at, '')
                            THEN excluded.alert_kind ELSE source_health.alert_kind END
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
