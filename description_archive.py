"""Local archive of full job descriptions outside the Git-persisted seen_jobs DB.

Stores job descriptions captured during tracker runs and imported from Telegram
Desktop exports (result.json) so expired job URLs still retain requirement text
for knowledge-base graph generation without bloating jobs_seen.db in Git.
"""

from __future__ import annotations

import contextlib
import hashlib
import json
import re
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from scraper_utils import is_safe_http_url

TRACKING_PARAMS = {"fbclid", "gclid", "mc_cid", "mc_eid"}
FETCH_RETRY_INTERVAL = timedelta(hours=24)
MAX_FETCH_FAILURES = 5
_DISALLOWED_PUBLIC_HOSTS = ("mail.google.com", ".google.com", ".atlassian.net")
_LINKEDIN_ID_RE = re.compile(r"linkedin\.com/jobs/view/(?:[^/?#]*-)?(\d+)", re.IGNORECASE)
_URL_RE = re.compile(r"https?://[^\s<>()\[\]\"']+")


def canonicalize_job_url(url: str) -> str:
    """Normalize a public http(s) job URL by removing tracking query params."""
    raw = str(url or "").strip()
    if not is_safe_http_url(raw):
        return ""
    parts = urlsplit(raw)
    host = (parts.hostname or "").casefold()
    if host == "mail.google.com" or any(host.endswith(suffix) for suffix in _DISALLOWED_PUBLIC_HOSTS):
        return ""
    query = [
        (key, val)
        for key, val in parse_qsl(parts.query, keep_blank_values=True)
        if not key.casefold().startswith("utm_") and key.casefold() not in TRACKING_PARAMS
    ]
    path = parts.path.rstrip("/") or "/"
    return urlunsplit((parts.scheme.casefold(), parts.netloc.casefold(), path, urlencode(query), ""))


def extract_linkedin_job_id(url: str) -> str:
    """Extract numeric LinkedIn job ID from a LinkedIn job URL when present."""
    match = _LINKEDIN_ID_RE.search(str(url or ""))
    return match.group(1) if match else ""


def _clean_text(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()


def _clean_multiline(value: Any) -> str:
    text = str(value or "").replace("\r\n", "\n").replace("\r", "\n")
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.split("\n")]
    # Collapse runs of >2 blank lines
    out: list[str] = []
    blanks = 0
    for line in lines:
        if not line:
            blanks += 1
            if blanks <= 1:
                out.append("")
        else:
            blanks = 0
            out.append(line)
    return "\n".join(out).strip()


def _normalize_match_token(value: str) -> str:
    return re.sub(r"[^a-z0-9а-яіїєґ]+", " ", (value or "").casefold()).strip()


def compute_text_hash(text: str) -> str:
    """Return SHA256 digest of normalized text for extraction caching."""
    normalized = _clean_multiline(text)
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def _flatten_telegram_text(text_field: Any) -> tuple[str, list[str]]:
    """Flatten Telegram Desktop message text entities into plain text and extracted URLs."""
    if isinstance(text_field, str):
        urls = [u.rstrip(".,;:)") for u in _URL_RE.findall(text_field)]
        return text_field, urls
    if not isinstance(text_field, list):
        return "", []

    parts: list[str] = []
    urls: list[str] = []
    for item in text_field:
        if isinstance(item, str):
            parts.append(item)
            urls.extend(u.rstrip(".,;:)") for u in _URL_RE.findall(item))
        elif isinstance(item, dict):
            chunk = str(item.get("text", ""))
            parts.append(chunk)
            href = str(item.get("href", "")).strip()
            if href:
                urls.append(href)
            elif item.get("type") == "link" and chunk:
                urls.append(chunk.strip())
            else:
                urls.extend(u.rstrip(".,;:)") for u in _URL_RE.findall(chunk))
    return "".join(parts), urls


def parse_telegram_message(msg: dict[str, Any]) -> dict[str, Any] | None:
    """Parse a Telegram Desktop JSON message into a job archive payload if it holds a job URL."""
    if msg.get("type") not in (None, "message"):
        return None
    plain, raw_urls = _flatten_telegram_text(msg.get("text", ""))
    plain = _clean_multiline(plain)
    if not plain:
        return None

    candidate_urls: list[str] = []
    seen_urls: set[str] = set()
    for raw in raw_urls:
        canon = canonicalize_job_url(raw)
        if not canon:
            continue
        host = (urlsplit(canon).hostname or "").casefold()
        if host in {"t.me", "telegram.me"}:
            continue
        if canon not in seen_urls:
            seen_urls.add(canon)
            candidate_urls.append(canon)
    if not candidate_urls:
        return None

    title = ""
    company = ""
    location = ""
    source = ""
    workplace_type = ""
    snippet = ""

    # Parse structured alerts sent by TelegramNotifier
    lines = plain.split("\n")
    in_snippet = False
    snippet_lines: list[str] = []
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("🎯 "):
            title = stripped[2:].strip()
            in_snippet = False
        elif stripped.startswith("📝 Выжимка:"):
            in_snippet = True
            rest = stripped[len("📝 Выжимка:"):].strip()
            if rest:
                snippet_lines.append(rest)
        elif in_snippet:
            if stripped.startswith("🔗 "):
                in_snippet = False
            else:
                snippet_lines.append(stripped)
        elif "Источник:" in stripped:
            source = stripped.split("Источник:", 1)[1].strip()
        elif "Компания:" in stripped:
            company = stripped.split("Компания:", 1)[1].strip()
        elif "Локация:" in stripped:
            location = stripped.split("Локация:", 1)[1].strip()
        elif "Формат:" in stripped:
            fmt = stripped.split("Формат:", 1)[1].strip().casefold()
            if "remote" in fmt or "удалён" in fmt or "удален" in fmt:
                workplace_type = "remote"
            elif "hybrid" in fmt or "гибрид" in fmt:
                workplace_type = "hybrid"

    snippet = "\n".join(snippet_lines).strip()
    if not title and lines:
        # Fallback: first non-URL line
        for line in lines:
            if line and not line.startswith("http"):
                title = line[:160]
                break

    description = snippet if snippet else plain
    primary_url = candidate_urls[0]
    linkedin_id = extract_linkedin_job_id(primary_url)
    return {
        "job_id": f"linkedin_{linkedin_id}" if linkedin_id else "",
        "source": source,
        "title": title,
        "company": company,
        "location": location,
        "url": primary_url,
        "extra_urls": candidate_urls[1:],
        "posted_date": str(msg.get("date", ""))[:10],
        "workplace_type": workplace_type,
        "description": description,
        "snippet": snippet,
    }


class JobDescriptionArchive:
    """SQLite archive storing full vacancy texts locally outside jobs_seen.db."""

    def __init__(self, db_path: str | Path):
        self.db_path = str(db_path)
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    @contextmanager
    def _session(self):
        with contextlib.closing(sqlite3.connect(self.db_path)) as conn:
            conn.row_factory = sqlite3.Row
            with conn:
                yield conn

    def _init_db(self) -> None:
        with self._session() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS archived_jobs (
                    canonical_url TEXT PRIMARY KEY,
                    job_id TEXT DEFAULT '',
                    linkedin_id TEXT DEFAULT '',
                    source TEXT DEFAULT '',
                    title TEXT DEFAULT '',
                    company TEXT DEFAULT '',
                    location TEXT DEFAULT '',
                    raw_url TEXT DEFAULT '',
                    posted_date TEXT DEFAULT '',
                    workplace_type TEXT DEFAULT '',
                    description TEXT DEFAULT '',
                    snippet TEXT DEFAULT '',
                    archived_from TEXT DEFAULT '',
                    archived_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_archived_jobs_linkedin_id ON archived_jobs(linkedin_id)"
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_archived_jobs_job_id ON archived_jobs(job_id)"
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS extracted_cache (
                    cache_key TEXT PRIMARY KEY,
                    canonical_url TEXT NOT NULL,
                    content_hash TEXT NOT NULL,
                    extractor_mode TEXT NOT NULL,
                    requirements_json TEXT NOT NULL,
                    role_type TEXT DEFAULT '',
                    updated_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS fetch_failures (
                    canonical_url TEXT PRIMARY KEY,
                    failures INTEGER NOT NULL,
                    last_failed_at TEXT NOT NULL
                )
                """
            )

    def save_job(
        self,
        job: dict[str, Any],
        description: str = "",
        snippet: str = "",
        archived_from: str = "tracker",
    ) -> bool:
        """Upsert a job's text and metadata, preserving longer existing descriptions."""
        raw_url = str(job.get("url", "") or "").strip()
        canon_url = canonicalize_job_url(raw_url)
        job_id = str(job.get("id", "") or job.get("job_id", "") or "").strip()
        if not canon_url:
            if not job_id:
                return False
            canon_url = f"job_id:{job_id}"

        desc_clean = _clean_multiline(description or job.get("description", ""))
        snip_clean = _clean_multiline(snippet or job.get("snippet", ""))
        if not desc_clean and not snip_clean:
            return False

        linkedin_id = extract_linkedin_job_id(canon_url)
        if not linkedin_id and job_id.startswith("linkedin_"):
            tail = job_id.split("_", 1)[1]
            if tail.isdigit():
                linkedin_id = tail

        now = datetime.now(timezone.utc).isoformat()
        with self._session() as conn:
            existing = conn.execute(
                "SELECT * FROM archived_jobs WHERE canonical_url = ?",
                (canon_url,),
            ).fetchone()
            if existing is not None:
                best_desc = existing["description"] or ""
                if len(desc_clean) > len(best_desc):
                    best_desc = desc_clean
                best_snip = existing["snippet"] or ""
                if len(snip_clean) > len(best_snip):
                    best_snip = snip_clean
                conn.execute(
                    """
                    UPDATE archived_jobs SET
                        job_id = COALESCE(NULLIF(?, ''), job_id),
                        linkedin_id = COALESCE(NULLIF(?, ''), linkedin_id),
                        source = COALESCE(NULLIF(?, ''), source),
                        title = COALESCE(NULLIF(?, ''), title),
                        company = COALESCE(NULLIF(?, ''), company),
                        location = COALESCE(NULLIF(?, ''), location),
                        raw_url = COALESCE(NULLIF(?, ''), raw_url),
                        posted_date = COALESCE(NULLIF(?, ''), posted_date),
                        workplace_type = COALESCE(NULLIF(?, ''), workplace_type),
                        description = ?,
                        snippet = ?,
                        archived_from = CASE
                            WHEN LENGTH(?) > LENGTH(description) THEN ?
                            ELSE archived_from
                        END,
                        archived_at = ?
                    WHERE canonical_url = ?
                    """,
                    (
                        job_id,
                        linkedin_id,
                        _clean_text(job.get("source", "")),
                        _clean_text(job.get("title", "")),
                        _clean_text(job.get("company", "")),
                        _clean_text(job.get("location", "")),
                        raw_url,
                        _clean_text(job.get("posted_date", "")),
                        _clean_text(job.get("workplace_type", "")),
                        best_desc,
                        best_snip,
                        desc_clean,
                        archived_from,
                        now,
                        canon_url,
                    ),
                )
            else:
                conn.execute(
                    """
                    INSERT INTO archived_jobs (
                        canonical_url, job_id, linkedin_id, source, title, company,
                        location, raw_url, posted_date, workplace_type,
                        description, snippet, archived_from, archived_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        canon_url,
                        job_id,
                        linkedin_id,
                        _clean_text(job.get("source", "")),
                        _clean_text(job.get("title", "")),
                        _clean_text(job.get("company", "")),
                        _clean_text(job.get("location", "")),
                        raw_url,
                        _clean_text(job.get("posted_date", "")),
                        _clean_text(job.get("workplace_type", "")),
                        desc_clean,
                        snip_clean,
                        archived_from,
                        now,
                    ),
                )
        return True

    def import_telegram_export(self, export_path: str | Path) -> dict[str, int]:
        """Parse Telegram Desktop JSON export (result.json) and cache parsed job alerts."""
        path = Path(export_path)
        payload = json.loads(path.read_text(encoding="utf-8"))
        messages: list[dict[str, Any]] = []
        if isinstance(payload.get("messages"), list):
            messages.extend(payload["messages"])
        elif isinstance(payload.get("chats", {}).get("list"), list):
            for chat in payload["chats"]["list"]:
                if isinstance(chat, dict) and isinstance(chat.get("messages"), list):
                    messages.extend(chat["messages"])

        saved = 0
        skipped = 0
        for msg in messages:
            if not isinstance(msg, dict):
                skipped += 1
                continue
            parsed = parse_telegram_message(msg)
            if not parsed:
                skipped += 1
                continue
            if self.save_job(
                parsed,
                description=parsed.get("description", ""),
                snippet=parsed.get("snippet", ""),
                archived_from="telegram_export",
            ):
                saved += 1
            else:
                skipped += 1
        return {"messages_scanned": len(messages), "saved": saved, "skipped": skipped}

    def get_by_url(self, url: str) -> dict[str, Any] | None:
        canon = canonicalize_job_url(url)
        if not canon:
            return None
        with self._session() as conn:
            row = conn.execute(
                "SELECT * FROM archived_jobs WHERE canonical_url = ?", (canon,)
            ).fetchone()
            if row is not None:
                return dict(row)
            lid = extract_linkedin_job_id(canon)
            if lid:
                row = conn.execute(
                    "SELECT * FROM archived_jobs WHERE linkedin_id = ? ORDER BY LENGTH(description) DESC LIMIT 1",
                    (lid,),
                ).fetchone()
                if row is not None:
                    return dict(row)
        return None

    def can_retry_fetch(self, url: str, now: datetime | None = None) -> bool:
        """Return False while a failed page is cooling down or after it failed too many times."""
        canon = canonicalize_job_url(url)
        with self._session() as conn:
            row = conn.execute(
                "SELECT failures, last_failed_at FROM fetch_failures WHERE canonical_url = ?", (canon,)
            ).fetchone()
        if row is None:
            return True
        if row["failures"] >= MAX_FETCH_FAILURES:
            return False
        elapsed = (now or datetime.now(timezone.utc)) - datetime.fromisoformat(row["last_failed_at"])
        return elapsed >= FETCH_RETRY_INTERVAL

    def record_fetch_failure(self, url: str, now: datetime | None = None) -> None:
        """Remember that a vacancy page returned no text, so closed postings are not polled forever."""
        canon = canonicalize_job_url(url)
        if not canon:
            return
        failed_at = (now or datetime.now(timezone.utc)).isoformat()
        with self._session() as conn:
            conn.execute(
                """
                INSERT INTO fetch_failures (canonical_url, failures, last_failed_at) VALUES (?, 1, ?)
                ON CONFLICT(canonical_url) DO UPDATE SET
                    failures = failures + 1,
                    last_failed_at = excluded.last_failed_at
                """,
                (canon, failed_at),
            )

    def list_all(self) -> list[dict[str, Any]]:
        with self._session() as conn:
            rows = conn.execute(
                "SELECT * FROM archived_jobs ORDER BY archived_at DESC"
            ).fetchall()
            return [dict(row) for row in rows]

    def get_cached_extraction(
        self, canonical_url: str, content_hash: str, extractor_mode: str
    ) -> tuple[list[dict[str, Any]], str] | None:
        cache_key = f"{canonical_url}|{content_hash}|{extractor_mode}"
        with self._session() as conn:
            row = conn.execute(
                "SELECT requirements_json, role_type FROM extracted_cache WHERE cache_key = ?",
                (cache_key,),
            ).fetchone()
            if row is None:
                return None
            return json.loads(row["requirements_json"]), row["role_type"]

    def save_cached_extraction(
        self,
        canonical_url: str,
        content_hash: str,
        extractor_mode: str,
        requirements: list[dict[str, Any]],
        role_type: str = "",
    ) -> None:
        cache_key = f"{canonical_url}|{content_hash}|{extractor_mode}"
        now = datetime.now(timezone.utc).isoformat()
        with self._session() as conn:
            conn.execute(
                """
                INSERT INTO extracted_cache (
                    cache_key, canonical_url, content_hash, extractor_mode,
                    requirements_json, role_type, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(cache_key) DO UPDATE SET
                    requirements_json = excluded.requirements_json,
                    role_type = excluded.role_type,
                    updated_at = excluded.updated_at
                """,
                (
                    cache_key,
                    canonical_url,
                    content_hash,
                    extractor_mode,
                    json.dumps(requirements, ensure_ascii=False),
                    role_type,
                    now,
                ),
            )
