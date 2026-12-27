"""Sync Jira cards (JA), jobs_seen.db, Telegram export, and local archive into vacancies.json + graph.json."""

from __future__ import annotations

import argparse
import html as html_lib
import json
import os
import re
import sqlite3
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
REPO_ROOT = ROOT.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import build_graph as graph_builder
import config
import gmail_jira_sync as jira_sync
from description_archive import (
    JobDescriptionArchive,
    canonicalize_job_url,
    compute_text_hash,
    extract_linkedin_job_id,
)
from linkedin_scraper import LinkedInJobScraper
from scraper_utils import USER_AGENTS, is_safe_http_url
from skill_taxonomy import (
    extract_requirements_rule_based,
    extract_requirements_with_gemini,
    infer_role_type,
    infer_source_type,
)

DEFAULT_VACANCIES_PATH = ROOT / "data" / "vacancies.json"
DEFAULT_GRAPH_PATH = ROOT / "data" / "graph.json"

_URL_RE = re.compile(r"https?://[^\s<>()\[\]\"']+")
_COMPANY_SUFFIXES = {
    "inc", "ltd", "llc", "gmbh", "corp", "corporation", "plc", "limited",
    "co", "group", "technologies", "technology", "software", "solutions",
    "labs", "studio", "poland", "ireland", "ukraine",
}
_TITLE_STOPWORDS = {
    "remote", "ireland", "europe", "worldwide", "anywhere", "eu", "emea",
    "uk", "poland", "contract", "b2b", "full", "time", "f", "m", "x",
    "and", "or", "with", "for", "in", "at", "the", "a", "an",
}
_NON_POSTING_URL_PATTERNS = (
    "/messaging/",
    "/in/",
    "/company/",
    "/my/inbox",
    "t.me/",
    "telegram.me/",
)
MIN_COMPANY_SIMILARITY = 0.7
LOW_REQUIREMENT_COUNT = 2
MIN_VACANCY_TEXT_CHARS = 300
MAX_VACANCY_TEXT_CHARS = 25_000  # Jira rejects comments over 32,767 characters.
VACANCY_PARAGRAPH_CHARS = 500
MAX_JIRA_FAILURES_IN_A_ROW = 3  # Each failed request already waits through its own retries.
# Telegram exports hold only a short summary of the posting.
_FULL_TEXT_ORIGINS = {"tracker", "fetched", "linkedin_fetch"}
_MESSAGE_CARD_LABELS = {"linkedin-message", "djinni-message"}
_NON_SOFTWARE_QUALITY_RE = re.compile(
    r"\b(?:pharma(?:ceutical)?|manufacturing|medical\s+device|biotech|gmp|cgmp|capa|aql|lot\s+release|supply\s+chain)\b",
    re.IGNORECASE,
)


class _PlainTextHTMLParser(HTMLParser):
    """Strip scripts/styles and extract readable text from fetched job pages."""

    def __init__(self) -> None:
        super().__init__()
        self._skip_depth = 0
        self._chunks: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() in {"script", "style", "noscript", "svg"}:
            self._skip_depth += 1
        elif tag.lower() in {"p", "br", "li", "h1", "h2", "h3", "h4", "div", "section"}:
            self._chunks.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() in {"script", "style", "noscript", "svg"} and self._skip_depth > 0:
            self._skip_depth -= 1

    def handle_data(self, data: str) -> None:
        if self._skip_depth == 0 and data.strip():
            self._chunks.append(data.strip() + " ")

    def get_text(self) -> str:
        raw = html_lib.unescape("".join(self._chunks))
        lines = [re.sub(r"[ \t]+", " ", line).strip() for line in raw.splitlines()]
        return "\n".join(line for line in lines if line)


def fetch_public_job_text(url: str, timeout: int = 12) -> str:
    """Politely fetch and strip text from a public non-LinkedIn job page."""
    if not is_safe_http_url(url):
        return ""
    host = (urlsplit(url).hostname or "").casefold()
    if "linkedin.com" in host:
        # LinkedIn guest/detail pages aggressively throttle; rely on tracker/Telegram archive.
        return ""
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENTS[0]})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if resp.status != 200:
                return ""
            ctype = (resp.headers.get("Content-Type") or "").casefold()
            if "html" not in ctype and "text" not in ctype:
                return ""
            raw = resp.read(512_000).decode("utf-8", errors="replace")
        parser = _PlainTextHTMLParser()
        parser.feed(raw)
        return parser.get_text()[:20000]
    except (urllib.error.URLError, TimeoutError, ValueError):
        return ""


def fetch_linkedin_job_text(url: str, scraper: LinkedInJobScraper) -> str:
    """Politely fetch LinkedIn Guest detail HTML and preserve list/heading newlines."""
    lid = extract_linkedin_job_id(url)
    if not lid:
        return ""
    detail_url = scraper.BASE_DETAIL_URL.format(lid)
    referer = f"https://www.linkedin.com/jobs/view/{lid}"
    html_content = scraper._make_request(detail_url, referer=referer)
    if not html_content:
        return ""
    desc_m = re.search(
        r'<div class="show-more-less-html__markup[^"]*">(.*?)</div>',
        html_content,
        re.DOTALL,
    )
    if not desc_m:
        return ""
    parser = _PlainTextHTMLParser()
    parser.feed(desc_m.group(1))
    return parser.get_text()[:20000]


def _extract_cached_or_fresh(
    *,
    archive: JobDescriptionArchive,
    url: str,
    title: str,
    company: str,
    text: str,
    extractor_mode: str,
    gemini_api_key: str,
) -> tuple[list[dict[str, Any]], str]:
    content_hash = compute_text_hash(f"{title}\n{text}")
    cached = archive.get_cached_extraction(url, content_hash, extractor_mode)
    if cached is not None:
        requirements, cached_role_type = cached
        return requirements, cached_role_type or infer_role_type(title)
    if extractor_mode == "gemini":
        requirements = extract_requirements_with_gemini(title, company, text, api_key=gemini_api_key)
    else:
        requirements = extract_requirements_rule_based(text, title=title)
    role_type = infer_role_type(title)
    archive.save_cached_extraction(url, content_hash, extractor_mode, requirements, role_type)
    return requirements, role_type


def _clean_company_tokens(company: str) -> list[str]:
    norm = jira_sync.normalize(company)
    tokens = [tok for tok in norm.split() if tok and tok not in _COMPANY_SUFFIXES]
    return tokens or norm.split()


def _clean_title_tokens(title: str) -> set[str]:
    norm = jira_sync.normalize(title)
    return {tok for tok in norm.split() if len(tok) > 1 and tok not in _TITLE_STOPWORDS}


def parse_jira_summary(summary: str) -> tuple[str, str]:
    """Extract (company, role) from a Jira card summary like 'Company — Role (date)'."""
    text = str(summary or "").strip()
    # Strip trailing metadata annotations generated by gmail_jira_sync
    text = re.sub(r"\s*\((?:LinkedIn|Djinni):[^)]*\)\s*$", "", text, flags=re.IGNORECASE).strip()
    text = re.sub(
        r"\s*\(\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{4}\)\s*$",
        "",
        text,
        flags=re.IGNORECASE,
    ).strip()

    for sep in (r"\s+[—–]\s+", r"\s+-\s+", r"\s+\|\s+", r":\s+"):
        parts = re.split(sep, text, maxsplit=1)
        if len(parts) == 2 and parts[0].strip() and parts[1].strip():
            return parts[0].strip(), parts[1].strip()
    return text, ""


def extract_public_urls_from_jira_issue(issue: dict[str, Any]) -> list[str]:
    """Extract canonical public job URLs from a Jira issue's description and comments."""
    fields = issue.get("fields", {}) or {}
    text_parts = [jira_sync.adf_to_text(fields.get("description", {}))]
    comments = (fields.get("comment") or {}).get("comments", []) or []
    for comment in comments:
        # Links inside a posting we copied do not prove that the card belongs to it.
        if not jira_sync.is_vacancy_text_comment(comment):
            text_parts.append(jira_sync.adf_to_text(comment.get("body", {})))
    blob = "\n".join(text_parts)

    urls: list[str] = []
    seen: set[str] = set()
    for raw in _URL_RE.findall(blob):
        cleaned = raw.rstrip(".,;:)")
        canon = canonicalize_job_url(cleaned)
        if not canon:
            continue
        low = canon.casefold()
        if any(bad in low for bad in _NON_POSTING_URL_PATTERNS):
            continue
        if canon not in seen:
            seen.add(canon)
            urls.append(canon)
    return urls


def is_message_only_jira_card(issue: dict[str, Any], public_urls: list[str]) -> bool:
    """Return True when a Jira card represents a recruiter message without a job posting URL."""
    if public_urls:
        return False
    fields = issue.get("fields", {}) or {}
    labels = {str(lbl).casefold() for lbl in (fields.get("labels") or [])}
    if labels & _MESSAGE_CARD_LABELS:
        return True
    summary = str(fields.get("summary", ""))
    return bool(re.search(r"\((?:LinkedIn|Djinni):", summary, re.IGNORECASE))


def is_qa_candidate_card(company: str, role: str, matched_job: dict[str, Any] | None = None) -> bool:
    """Check whether a Jira card (or its matched posting) represents a software QA/SDET role."""
    title = (matched_job or {}).get("title") or role
    if not title:
        return False
    desc = (matched_job or {}).get("description", "")
    if _NON_SOFTWARE_QUALITY_RE.search(title) and "software" not in title.casefold():
        return False
    if LinkedInJobScraper.is_non_software_quality_evaluation_role(title, desc):
        return False
    if LinkedInJobScraper.is_qa_title(title):
        return True
    # Allow explicit QA/SDET terms in Jira role summary if matched_job title was slightly variant
    return bool(role and LinkedInJobScraper.is_qa_title(role))


def load_seen_jobs_index(
    seen_db_path: str | Path,
    archive: JobDescriptionArchive | None = None,
) -> dict[str, dict[str, Any]]:
    """Combine jobs_seen.db and local description archive into a URL-keyed lookup dict."""
    records_by_url: dict[str, dict[str, Any]] = {}

    if Path(seen_db_path).exists():
        conn = sqlite3.connect(str(seen_db_path))
        conn.row_factory = sqlite3.Row
        try:
            tables = {
                row[0]
                for row in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
            }
            delivered_ids: set[str] = set()
            if "delivered_fingerprints" in tables:
                delivered_ids = {
                    str(row[0])
                    for row in conn.execute("SELECT job_id FROM delivered_fingerprints WHERE job_id != ''")
                }
            if "seen_jobs" in tables:
                for row in conn.execute("SELECT * FROM seen_jobs"):
                    canon = canonicalize_job_url(row["url"] or "")
                    if not canon:
                        continue
                    rec = records_by_url.setdefault(
                        canon,
                        {
                            "canonical_url": canon,
                            "job_id": row["job_id"] or "",
                            "linkedin_id": extract_linkedin_job_id(canon),
                            "title": row["title"] or "",
                            "company": row["company"] or "",
                            "location": row["location"] or "",
                            "posted_date": row["posted_date"] or "",
                            "source": "",
                            "workplace_type": "",
                            "description": "",
                            "snippet": "",
                            "delivered": False,
                        },
                    )
                    if row["job_id"] in delivered_ids:
                        rec["delivered"] = True
        finally:
            conn.close()

    if archive is not None:
        for row in archive.list_all():
            canon = row["canonical_url"]
            if canon.startswith("job_id:"):
                continue
            existing = records_by_url.get(canon)
            if existing is None:
                records_by_url[canon] = {
                    "canonical_url": canon,
                    "job_id": row.get("job_id", ""),
                    "linkedin_id": row.get("linkedin_id", "") or extract_linkedin_job_id(canon),
                    "title": row.get("title", ""),
                    "company": row.get("company", ""),
                    "location": row.get("location", ""),
                    "posted_date": row.get("posted_date", ""),
                    "source": row.get("source", ""),
                    "workplace_type": row.get("workplace_type", ""),
                    "description": row.get("description", ""),
                    "snippet": row.get("snippet", ""),
                    "delivered": True,
                }
            else:
                for field in ("job_id", "linkedin_id", "title", "company", "location", "posted_date", "source", "workplace_type"):
                    if not existing.get(field) and row.get(field):
                        existing[field] = row[field]
                if len(row.get("description", "")) > len(existing.get("description", "")):
                    existing["description"] = row["description"]
                if len(row.get("snippet", "")) > len(existing.get("snippet", "")):
                    existing["snippet"] = row["snippet"]
                existing["delivered"] = True

    return records_by_url


def _contains_token_run(tokens: list[str], run: list[str]) -> bool:
    """Return True when `run` appears in `tokens` as consecutive whole words."""
    size = len(run)
    return bool(size) and any(tokens[i:i + size] == run for i in range(len(tokens) - size + 1))


def _company_similarity(jira_company: str, job_company: str) -> float:
    a_tokens = _clean_company_tokens(jira_company)
    b_tokens = _clean_company_tokens(job_company)
    if not a_tokens or not b_tokens:
        return 0.0
    # Joined comparison also accepts spacing variants such as "Core Will Soft" / "CoreWillSoft".
    if "".join(a_tokens) == "".join(b_tokens):
        return 1.0
    # Whole words only: "ICE" must not match "Services", nor "iO" match "Vision".
    if _contains_token_run(a_tokens, b_tokens) or _contains_token_run(b_tokens, a_tokens):
        return 0.85
    overlap = len(set(a_tokens) & set(b_tokens))
    if not overlap:
        return 0.0
    return overlap / max(len(set(a_tokens)), len(set(b_tokens)))


def _title_similarity(jira_role: str, job_title: str) -> float:
    a = _clean_title_tokens(jira_role)
    b = _clean_title_tokens(job_title)
    if not a or not b:
        return 0.0
    if a == b:
        return 1.0
    overlap = len(a & b)
    if not overlap:
        return 0.0
    return overlap / len(a | b)


def match_jira_issue_to_record(
    issue: dict[str, Any],
    records_by_url: dict[str, dict[str, Any]],
    by_linkedin_id: dict[str, list[dict[str, Any]]],
) -> tuple[dict[str, Any] | None, list[str]]:
    """Match a Jira issue to a known vacancy record and return (matched_record, public_urls)."""
    public_urls = extract_public_urls_from_jira_issue(issue)
    for url in public_urls:
        if url in records_by_url:
            return records_by_url[url], public_urls
        lid = extract_linkedin_job_id(url)
        if lid and lid in by_linkedin_id:
            candidates = sorted(
                by_linkedin_id[lid],
                key=lambda r: (bool(r.get("description")), bool(r.get("delivered"))),
                reverse=True,
            )
            return candidates[0], public_urls

    summary = str((issue.get("fields") or {}).get("summary", ""))
    company, role = parse_jira_summary(summary)
    if not company:
        return None, public_urls

    scored: list[tuple[float, dict[str, Any]]] = []
    for rec in records_by_url.values():
        comp_score = _company_similarity(company, rec.get("company", ""))
        if comp_score < MIN_COMPANY_SIMILARITY:
            continue
        role_score = _title_similarity(role, rec.get("title", "")) if role else 0.35
        # If only part of the company name matches, the role must be close too:
        # the one-word name "Hire" is not enough to pick a job at "Hire'in Solutions".
        if comp_score < 1.0 and role_score < 2 / 3:
            continue
        if role and role_score < 0.4:
            continue
        bonus = 0.05 * bool(rec.get("delivered")) + 0.08 * bool(rec.get("description") or rec.get("snippet"))
        scored.append((comp_score * 2.0 + role_score * 2.5 + bonus, rec))

    if not scored:
        return None, public_urls
    scored.sort(key=lambda item: item[0], reverse=True)
    return scored[0][1], public_urls


def _source_public_urls(source: dict[str, Any]) -> set[str]:
    raw_urls = [source.get("url", "")]
    for link in source.get("sourceLinks", []) or []:
        raw_urls.append(link.get("url", "") if isinstance(link, dict) else str(link))
    return {canon for canon in (canonicalize_job_url(url) for url in raw_urls) if canon}


def _card_links_to_source(issue: dict[str, Any], source: dict[str, Any]) -> bool:
    source_urls = _source_public_urls(source)
    source_linkedin_ids = {lid for lid in map(extract_linkedin_job_id, source_urls) if lid}
    return any(
        url in source_urls or extract_linkedin_job_id(url) in source_linkedin_ids
        for url in extract_public_urls_from_jira_issue(issue)
    )


def _card_contradicts_source(issue: dict[str, Any], source: dict[str, Any]) -> bool:
    """Return True when a Jira card names another employer and does not link to this vacancy."""
    if _card_links_to_source(issue, source):
        return False

    summary = str((issue.get("fields") or {}).get("summary", ""))
    card_company, card_role = parse_jira_summary(summary)
    source_company = str(source.get("company", ""))
    if not card_company or not card_role or not source_company:
        return False
    if _company_similarity(card_company, source_company) >= MIN_COMPANY_SIMILARITY:
        return False
    # Summaries are not always "Company — Role", so look for the employer anywhere in the text.
    return not _contains_token_run(
        jira_sync.normalize(summary).split(), _clean_company_tokens(source_company)
    )


def prune_mismatched_sources(
    sources: list[dict[str, Any]], issues: list[dict[str, Any]]
) -> tuple[list[dict[str, Any]], list[str]]:
    """Drop vacancies that an earlier sync attached to another employer's Jira card.

    Only low-evidence entries are touched. Curated vacancies, entries without Jira refs and
    refs to cards that Jira did not return always stay.
    """
    issues_by_key = {str(issue.get("key", "")).strip(): issue for issue in issues}
    kept: list[dict[str, Any]] = []
    removed: list[str] = []
    for source in sources:
        refs = [ref for ref in (source.get("jiraRefs") or []) if isinstance(ref, dict) and ref.get("key")]
        if not refs or len(source.get("requirements") or []) > LOW_REQUIREMENT_COUNT:
            kept.append(source)
            continue
        valid_refs = [
            ref for ref in refs
            if ref["key"] not in issues_by_key or not _card_contradicts_source(issues_by_key[ref["key"]], source)
        ]
        if not valid_refs:
            removed.append(str(source.get("company", "")))
            continue
        if len(valid_refs) < len(refs):
            source = dict(source)
            source["jiraRefs"] = valid_refs
            source["jiraKey"] = valid_refs[0]["key"]
            source["jiraUrl"] = valid_refs[0].get("url", "")
        kept.append(source)
    return kept, removed


def _split_vacancy_text(text: str) -> list[str]:
    """Split a posting into readable paragraphs; some scrapers store it as one long line."""
    paragraphs: list[str] = []
    for line in text.splitlines():
        current = ""
        for sentence in re.split(r"(?<=[.!?;])\s+", line.strip()):
            if current and len(current) + len(sentence) > VACANCY_PARAGRAPH_CHARS:
                paragraphs.append(current)
                current = sentence
            else:
                current = f"{current} {sentence}".strip()
        if current:
            paragraphs.append(current)
    return paragraphs


def build_vacancy_comment(source: dict[str, Any], text: str, linked_by_url: bool) -> dict[str, Any]:
    node = jira_sync.text_node
    url = source["url"]
    rows = [
        [node(jira_sync.VACANCY_TEXT_MARKER)],
        [node(f"{source.get('title', '')} — {source.get('company', '')}")],
        [node(url, url)],
    ]
    if not linked_by_url:
        rows.append([node("Matched by company and job title, not by a link in this card. Check that it is the same job.")])
    rows.extend([node(paragraph)] for paragraph in _split_vacancy_text(text[:MAX_VACANCY_TEXT_CHARS]))
    if len(text) > MAX_VACANCY_TEXT_CHARS:
        rows.append([node("[The text is cut here because of the Jira comment limit.]")])
    return jira_sync.make_adf(rows)


def _has_vacancy_comment(comments: list[dict[str, Any]], url: str) -> bool:
    return any(
        jira_sync.is_vacancy_text_comment(comment) and url in jira_sync.adf_to_text(comment["body"]).split()
        for comment in comments
    )


def post_vacancy_texts(
    *,
    base: str,
    auth: dict[str, str],
    issues: list[dict[str, Any]],
    sources: list[dict[str, Any]],
    archive: JobDescriptionArchive,
    limit: int,
) -> tuple[int, int]:
    """Copy archived postings into their Jira cards once and return (posted, failed)."""
    issues_by_key = {str(issue.get("key", "")).strip(): issue for issue in issues}
    posted = failed = failures_in_a_row = 0
    for source in sources:
        archived = archive.get_by_url(source["url"]) or {}
        text = str(archived.get("description") or "")
        if archived.get("archived_from") not in _FULL_TEXT_ORIGINS or len(text) < MIN_VACANCY_TEXT_CHARS:
            continue
        for ref in source.get("jiraRefs") or []:
            issue = issues_by_key.get(ref.get("key", ""))
            if issue is None:
                continue
            known_comments = ((issue.get("fields") or {}).get("comment") or {}).get("comments", []) or []
            if _has_vacancy_comment(known_comments, source["url"]):
                continue
            if posted + failed >= limit or failures_in_a_row >= MAX_JIRA_FAILURES_IN_A_ROW:
                return posted, failed
            try:
                # Search results can lag behind or omit comments, so ask the card itself before writing.
                if _has_vacancy_comment(jira_sync.get_issue_comments(base, auth, issue["key"]), source["url"]):
                    continue
                body = build_vacancy_comment(source, text, _card_links_to_source(issue, source))
                jira_sync.jira_json(
                    base, auth, f"issue/{urllib.parse.quote(issue['key'])}/comment", method="POST", body={"body": body}
                )
                posted += 1
                failures_in_a_row = 0
            except (jira_sync.SafeRequestError, OSError):
                failed += 1
                failures_in_a_row += 1
    return posted, failed


def _make_source_id(company: str, jira_keys: list[str], url: str) -> str:
    comp_slug = re.sub(r"[^a-z0-9]+", "-", company.casefold()).strip("-") or "company"
    lid = extract_linkedin_job_id(url)
    if lid:
        return f"{comp_slug}-{lid}"
    if jira_keys:
        key_slug = jira_keys[0].casefold().replace("-", "")
        return f"{comp_slug}-{key_slug}"
    url_hash = compute_text_hash(url)[:8]
    return f"{comp_slug}-{url_hash}"


def sync_vacancies(
    *,
    project_key: str = jira_sync.DEFAULT_PROJECT_KEY,
    jira_base_url: str = jira_sync.DEFAULT_JIRA_BASE_URL,
    jira_issues: list[dict[str, Any]] | None = None,
    jira_json_path: Path | None = None,
    save_jira_cache: Path | None = None,
    seen_db_path: Path = Path(config.DATABASE_FILE),
    archive_path: Path = Path(config.JOB_ARCHIVE_FILE),
    telegram_exports: list[Path] | None = None,
    output_vacancies: Path = DEFAULT_VACANCIES_PATH,
    output_graph: Path = DEFAULT_GRAPH_PATH,
    build: bool = True,
    overwrite: bool = False,
    fetch_missing: bool = False,
    fetch_linkedin: bool = False,
    max_linkedin_fetches: int = 8,
    backfill_only: bool = False,
    use_gemini: bool = False,
    gemini_api_key: str = "",
    include_non_qa: bool = False,
    include_messages: bool = False,
    post_descriptions: bool = False,
    max_description_comments: int = 20,
) -> dict[str, Any]:
    """Run the end-to-end Jira + Telegram/DB -> vacancies.json -> graph.json sync."""
    archive = JobDescriptionArchive(archive_path)

    telegram_stats = {"messages_scanned": 0, "saved": 0, "skipped": 0}
    for export_path in telegram_exports or []:
        stats = archive.import_telegram_export(export_path)
        for key in telegram_stats:
            telegram_stats[key] += stats[key]

    issues: list[dict[str, Any]]
    jira_credentials: tuple[str, dict[str, str]] | None = None
    if backfill_only:
        issues = []
    elif jira_issues is not None:
        issues = jira_issues
    elif jira_json_path is not None:
        raw_jira = json.loads(jira_json_path.read_text(encoding="utf-8"))
        issues = raw_jira.get("issues", raw_jira) if isinstance(raw_jira, dict) else list(raw_jira)
    else:
        base, auth = jira_sync.jira_client()
        jira_credentials = (base, auth)
        jira_base_url = base
        issues = jira_sync.fetch_jira_issues(base, auth, project_key)

    if save_jira_cache is not None and not backfill_only:
        save_jira_cache.parent.mkdir(parents=True, exist_ok=True)
        save_jira_cache.write_text(json.dumps({"issues": issues}, ensure_ascii=False, indent=2), encoding="utf-8")

    records_by_url = load_seen_jobs_index(seen_db_path, archive=archive)
    by_linkedin_id: dict[str, list[dict[str, Any]]] = {}
    for rec in records_by_url.values():
        lid = rec.get("linkedin_id")
        if lid:
            by_linkedin_id.setdefault(lid, []).append(rec)

    grouped_by_url: dict[str, dict[str, Any]] = {}
    qa_candidate_keys: set[str] = set()
    stats_counts = {
        "jira_total": len(issues),
        "skipped_messages": 0,
        "skipped_non_qa": 0,
        "qa_candidates": 0,
        "matched_jira_cards": 0,
        "unmatched_jira_cards": 0,
        "fetched_missing_pages": 0,
        "fetched_linkedin_pages": 0,
        "failed_fetches": 0,
        "removed_mismatched_vacancies": 0,
        "description_comments_posted": 0,
        "description_comments_failed": 0,
        "vacancies_with_text": 0,
        "vacancies_without_text": 0,
    }

    for issue in issues:
        issue_key = str(issue.get("key", "")).strip()
        summary = str((issue.get("fields") or {}).get("summary", "")).strip()
        company_guess, role_guess = parse_jira_summary(summary)
        public_urls = extract_public_urls_from_jira_issue(issue)

        if not include_messages and is_message_only_jira_card(issue, public_urls):
            stats_counts["skipped_messages"] += 1
            continue

        matched_rec, found_urls = match_jira_issue_to_record(issue, records_by_url, by_linkedin_id)

        if not include_non_qa and not is_qa_candidate_card(company_guess, role_guess, matched_rec):
            stats_counts["skipped_non_qa"] += 1
            continue

        stats_counts["qa_candidates"] += 1
        if issue_key:
            qa_candidate_keys.add(issue_key)
        primary_url = ""
        if matched_rec is not None:
            primary_url = matched_rec["canonical_url"]
        elif found_urls:
            primary_url = found_urls[0]

        if not primary_url:
            stats_counts["unmatched_jira_cards"] += 1
            continue

        stats_counts["matched_jira_cards"] += 1
        entry = grouped_by_url.setdefault(
            primary_url,
            {
                "url": primary_url,
                "extra_urls": set(),
                "jira_keys": [],
                "company": (matched_rec or {}).get("company") or company_guess or "Unknown",
                "title": (matched_rec or {}).get("title") or role_guess or summary or "QA Engineer",
                "location": (matched_rec or {}).get("location") or "Remote",
                "source": (matched_rec or {}).get("source") or "",
                "description": (matched_rec or {}).get("description") or "",
                "snippet": (matched_rec or {}).get("snippet") or "",
            },
        )
        for u in found_urls:
            if u != primary_url:
                entry["extra_urls"].add(u)
        if issue_key and issue_key not in entry["jira_keys"]:
            entry["jira_keys"].append(issue_key)

    extractor_mode = "gemini" if (use_gemini and gemini_api_key) else "rule_based"
    synced_entries: list[tuple[dict[str, Any], bool]] = []
    li_scraper = LinkedInJobScraper() if (fetch_missing and fetch_linkedin) else None
    li_fetches = 0
    li_rate_limited = False

    def _fetch_text_for_url(url: str, title: str, company: str, location: str, source_hint: str) -> str:
        nonlocal li_fetches, li_rate_limited
        if not archive.can_retry_fetch(url):
            return ""
        host = (urlsplit(url).hostname or "").casefold()
        if "linkedin.com" in host:
            if not (fetch_linkedin and li_scraper is not None) or li_rate_limited or li_fetches >= max_linkedin_fetches:
                return ""
            if li_fetches > 0:
                time.sleep(2.0)
            li_fetches += 1
            text_li = fetch_linkedin_job_text(url, li_scraper)
            if getattr(li_scraper, "last_hit_rate_limit", False):
                # Throttling says nothing about this posting, so do not count it as a failed attempt.
                li_rate_limited = True
                return ""
            if text_li:
                stats_counts["fetched_linkedin_pages"] += 1
                archive.save_job(
                    {"url": url, "title": title, "company": company, "location": location, "source": "LinkedIn"},
                    description=text_li,
                    archived_from="linkedin_fetch",
                )
            else:
                stats_counts["failed_fetches"] += 1
                archive.record_fetch_failure(url)
            return text_li

        fetched = fetch_public_job_text(url)
        if fetched:
            stats_counts["fetched_missing_pages"] += 1
            archive.save_job(
                {
                    "url": url,
                    "title": title,
                    "company": company,
                    "location": location,
                    "source": infer_source_type(url, source_hint),
                },
                description=fetched,
                archived_from="fetched",
            )
        else:
            stats_counts["failed_fetches"] += 1
            archive.record_fetch_failure(url)
        return fetched

    old_graph_payload: dict[str, Any] | None = None
    if output_graph.exists():
        try:
            parsed_graph = json.loads(output_graph.read_text(encoding="utf-8"))
            if isinstance(parsed_graph, dict) and isinstance(parsed_graph.get("sources"), list):
                old_graph_payload = parsed_graph
        except (OSError, json.JSONDecodeError):
            old_graph_payload = None

    existing_sources: list[dict[str, Any]] = []
    if not overwrite:
        if output_vacancies.exists():
            try:
                old_payload = json.loads(output_vacancies.read_text(encoding="utf-8"))
                if isinstance(old_payload.get("sources"), list):
                    existing_sources = old_payload["sources"]
            except (OSError, json.JSONDecodeError):
                existing_sources = []
        elif old_graph_payload is not None:
            existing_sources = old_graph_payload["sources"]

    # Must run before any page is fetched: text loaded for a wrong vacancy would hide the mismatch.
    existing_sources, removed_companies = prune_mismatched_sources(existing_sources, issues)
    stats_counts["removed_mismatched_vacancies"] = len(removed_companies)

    known_requirement_counts = {
        url: len(src.get("requirements") or [])
        for src in existing_sources
        for url in _source_public_urls(src)
    }

    # Fetches are capped, so vacancies without requirements go first.
    for primary_url, entry in sorted(
        grouped_by_url.items(), key=lambda item: known_requirement_counts.get(item[0], 0)
    ):
        text = entry["description"] or entry["snippet"]
        if not text and fetch_missing:
            text = _fetch_text_for_url(primary_url, entry["title"], entry["company"], entry["location"], entry["source"])

        has_text = bool(text.strip())
        if has_text:
            stats_counts["vacancies_with_text"] += 1
        else:
            stats_counts["vacancies_without_text"] += 1

        requirements, role_type = _extract_cached_or_fresh(
            archive=archive,
            url=primary_url,
            title=entry["title"],
            company=entry["company"],
            text=text,
            extractor_mode=extractor_mode,
            gemini_api_key=gemini_api_key,
        )

        jira_keys = sorted(entry["jira_keys"])
        jira_refs = [
            {"key": key, "url": f"{jira_base_url.rstrip('/')}/browse/{key}"}
            for key in jira_keys
        ]
        source_type = infer_source_type(primary_url, entry["source"])
        source_links = [{"url": primary_url, "label": source_type}]
        for extra in sorted(entry["extra_urls"]):
            source_links.append({"url": extra, "label": infer_source_type(extra)})

        synced_entries.append((
            {
                "id": _make_source_id(entry["company"], jira_keys, primary_url),
                "jiraKey": jira_keys[0] if jira_keys else "",
                "jiraUrl": jira_refs[0]["url"] if jira_refs else "",
                "jiraRefs": jira_refs,
                "company": entry["company"],
                "title": entry["title"],
                "url": primary_url,
                "sourceLinks": source_links,
                "dedupeKey": "",
                "location": entry["location"],
                "roleType": role_type,
                "sourceType": source_type,
                "requirements": requirements,
            },
            has_text,
        ))

    merged_by_url: dict[str, dict[str, Any]] = {}
    alias_to_primary: dict[str, str] = {}
    for src in existing_sources:
        canon = graph_builder.canonical_url(src.get("url", ""))
        if not canon:
            continue
        merged_by_url[canon] = dict(src)
        alias_to_primary[canon] = canon
        for link in src.get("sourceLinks", []) or []:
            link_url = graph_builder.canonical_url(link.get("url", "") if isinstance(link, dict) else str(link))
            if link_url:
                alias_to_primary.setdefault(link_url, canon)

    for src, has_text in synced_entries:
        canon = src["url"]
        target_key = alias_to_primary.get(canon, canon)
        prev = merged_by_url.get(target_key)
        if prev is not None:
            merged_src = dict(src)
            merged_src["id"] = prev.get("id") or src["id"]
            merged_src["url"] = prev.get("url") or src["url"]

            links_by_url: dict[str, dict[str, str]] = {}
            for item in (*(prev.get("sourceLinks") or []), *(src.get("sourceLinks") or [])):
                if isinstance(item, dict) and item.get("url"):
                    l_canon = graph_builder.canonical_url(item["url"])
                    if l_canon:
                        links_by_url.setdefault(l_canon, {"url": l_canon, "label": item.get("label", "vacancy")})
            merged_src["sourceLinks"] = list(links_by_url.values())

            refs_by_key: dict[str, dict[str, str]] = {}
            for item in (*(prev.get("jiraRefs") or []), *(src.get("jiraRefs") or [])):
                if not isinstance(item, dict):
                    continue
                k = item.get("key") or item.get("url")
                if k:
                    existing_ref = refs_by_key.get(k, {"key": item.get("key", ""), "url": ""})
                    if item.get("url"):
                        existing_ref["url"] = item["url"]
                    refs_by_key[k] = existing_ref
            merged_src["jiraRefs"] = sorted(refs_by_key.values(), key=lambda x: x["key"].casefold())
            merged_src["jiraKey"] = next((r["key"] for r in merged_src["jiraRefs"] if r["key"]), "")
            merged_src["jiraUrl"] = next((r["url"] for r in merged_src["jiraRefs"] if r["url"]), "")

            if prev.get("dedupeKey") and not merged_src.get("dedupeKey"):
                merged_src["dedupeKey"] = prev["dedupeKey"]
            prev_reqs = prev.get("requirements") or []
            if prev_reqs and (not has_text or len(merged_src["requirements"]) < len(prev_reqs)):
                merged_src["requirements"] = prev_reqs
            elif prev_reqs:
                # Reviewed entries name skills the rules do not know, such as Murex. Keep them.
                new_ids = {req["id"] for req in merged_src["requirements"]}
                merged_src["requirements"] = merged_src["requirements"] + [
                    req for req in prev_reqs if req["id"] not in new_ids
                ]
            if prev.get("roleType") and (merged_src.get("roleType") == "QA Engineer" or not has_text):
                merged_src["roleType"] = prev["roleType"]
            if prev.get("location") and (merged_src.get("location") == "Remote" or not has_text):
                merged_src["location"] = prev["location"]
            if prev.get("sourceType"):
                merged_src["sourceType"] = prev["sourceType"]

            merged_by_url[target_key] = merged_src
            for l_url in links_by_url:
                alias_to_primary[l_url] = target_key
        else:
            merged_by_url[canon] = src
            alias_to_primary[canon] = canon
            for item in src.get("sourceLinks", []):
                alias_to_primary.setdefault(item["url"], canon)

    # Backfill existing low-requirement sources (e.g. from archive, Telegram export, or --fetch-missing/--fetch-linkedin)
    if fetch_missing or telegram_exports or backfill_only:
        for target_url, src_item in list(merged_by_url.items()):
            existing_reqs = src_item.get("requirements") or []
            if len(existing_reqs) > LOW_REQUIREMENT_COUNT:
                continue
            archived_row = archive.get_by_url(target_url)
            text_candidate = ""
            if archived_row is not None:
                text_candidate = archived_row.get("description") or archived_row.get("snippet") or ""
            if not text_candidate and fetch_missing:
                text_candidate = _fetch_text_for_url(
                    target_url,
                    src_item.get("title", ""),
                    src_item.get("company", ""),
                    src_item.get("location", ""),
                    src_item.get("sourceType", ""),
                )
            if not text_candidate.strip():
                continue
            new_reqs, _ = _extract_cached_or_fresh(
                archive=archive,
                url=target_url,
                title=src_item.get("title", ""),
                company=src_item.get("company", ""),
                text=text_candidate,
                extractor_mode=extractor_mode,
                gemini_api_key=gemini_api_key,
            )
            if len(new_reqs) > len(existing_reqs):
                src_item["requirements"] = new_reqs

    covered_keys: set[str] = set()
    low_req_keys: set[str] = set()
    with_reqs_count = 0
    for src_item in merged_by_url.values():
        reqs = src_item.get("requirements") or []
        if reqs:
            with_reqs_count += 1
        item_keys: set[str] = set()
        if src_item.get("jiraKey"):
            item_keys.add(str(src_item["jiraKey"]).strip())
        for ref in src_item.get("jiraRefs") or []:
            if isinstance(ref, dict) and ref.get("key"):
                item_keys.add(str(ref["key"]).strip())
        covered_keys.update(item_keys)
        if len(reqs) <= LOW_REQUIREMENT_COUNT:
            low_req_keys.update(item_keys)

    covered_qa_keys = qa_candidate_keys & covered_keys
    missing_qa_keys = sorted(qa_candidate_keys - covered_keys)

    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    if backfill_only and old_graph_payload is not None and old_graph_payload.get("meta", {}).get("coverageNote"):
        coverage_note = str(old_graph_payload["meta"]["coverageNote"])
    else:
        coverage_note = (
            f"Auto-sync on {today}: reviewed {stats_counts['jira_total']} cards in Jira project {project_key}; "
            f"QA candidates: {stats_counts['qa_candidates']}; covered in graph: {len(covered_qa_keys)} of {stats_counts['qa_candidates']} "
            f"QA cards ({len(merged_by_url)} unique vacancies and {len(covered_keys)} Jira cards total; "
            f"with requirements: {with_reqs_count}; unlinked: {len(missing_qa_keys)})."
        )

    vacancies_payload = {
        "meta": {
            "generatedAt": today,
            "coverageNote": coverage_note,
        },
        "sources": list(merged_by_url.values()),
    }
    output_vacancies.parent.mkdir(parents=True, exist_ok=True)
    output_vacancies.write_text(
        json.dumps(vacancies_payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    graph = None
    graph_changed = False
    if build:
        graph = graph_builder.build_graph(vacancies_payload)
        if (
            old_graph_payload is not None
            and old_graph_payload.get("sources") == graph["sources"]
            and old_graph_payload.get("skills") == graph["skills"]
        ):
            graph["meta"] = old_graph_payload.get("meta", graph["meta"])
        else:
            graph_changed = True
            output_graph.parent.mkdir(parents=True, exist_ok=True)
            output_graph.write_text(
                json.dumps(graph, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )

    # Last step, so that a Jira problem cannot stop the graph from being saved.
    if post_descriptions and jira_credentials is not None:
        posted, failed = post_vacancy_texts(
            base=jira_credentials[0],
            auth=jira_credentials[1],
            issues=issues,
            sources=list(merged_by_url.values()),
            archive=archive,
            limit=max_description_comments,
        )
        stats_counts["description_comments_posted"] = posted
        stats_counts["description_comments_failed"] = failed

    return {
        "telegram": telegram_stats,
        "stats": stats_counts,
        "vacancies_count": len(vacancies_payload["sources"]),
        "skills_count": len(graph["skills"]) if graph else 0,
        "extractor_mode": extractor_mode,
        "graph_changed": graph_changed,
        "removed_companies": removed_companies,
        "covered_jira_keys_count": len(covered_keys),
        "covered_qa_keys_count": len(covered_qa_keys),
        "missing_qa_keys": missing_qa_keys,
        "low_req_keys": sorted(low_req_keys),
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Sync Jira JA cards with jobs_seen.db / Telegram export and build QA Skills Atlas."
    )
    parser.add_argument("--project", default=os.environ.get("JIRA_PROJECT_KEY", jira_sync.DEFAULT_PROJECT_KEY))
    parser.add_argument("--jira-json", type=Path, default=None, help="Optional offline Jira issues JSON file")
    parser.add_argument("--save-jira-cache", type=Path, default=None, help="Optional local cache path for Jira JSON")
    parser.add_argument("--db", type=Path, default=Path(config.DATABASE_FILE), help="Path to jobs_seen.db")
    parser.add_argument("--archive", type=Path, default=Path(config.JOB_ARCHIVE_FILE), help="Path to local job_descriptions.db")
    parser.add_argument("--telegram-export", type=Path, action="append", default=[], help="Telegram Desktop result.json export (repeatable)")
    parser.add_argument("--output-vacancies", type=Path, default=DEFAULT_VACANCIES_PATH)
    parser.add_argument("--output-graph", type=Path, default=DEFAULT_GRAPH_PATH)
    parser.add_argument("--no-build", action="store_true", help="Only write vacancies.json without rebuilding graph.json")
    parser.add_argument("--overwrite", action="store_true", help="Rebuild vacancies.json from scratch instead of merging")
    parser.add_argument("--fetch-missing", action="store_true", help="Politely fetch non-LinkedIn public URLs missing archived text")
    parser.add_argument("--fetch-linkedin", action="store_true", help="Also fetch active LinkedIn postings politely when --fetch-missing is set (capped)")
    parser.add_argument("--max-linkedin-fetches", type=int, default=8, help="Max LinkedIn detail requests per run")
    parser.add_argument("--backfill-graph", action="store_true", help="Enrich existing graph.json entries with <=2 requirements without calling Jira")
    parser.add_argument("--report-missing", action="store_true", help="Print unmatched or low-requirement JA-* keys")
    parser.add_argument("--use-gemini", action="store_true", help="Use GEMINI_API_KEY for canonical prompt extraction")
    parser.add_argument("--include-non-qa", action="store_true", help="Include non-software-QA Jira cards")
    parser.add_argument("--include-messages", action="store_true", help="Include linkedin-message/djinni-message cards")
    parser.add_argument("--post-descriptions", action="store_true", help="Copy full vacancy texts into the linked Jira cards as comments")
    parser.add_argument("--max-description-comments", type=int, default=20, help="Max vacancy text comments per run")
    args = parser.parse_args()

    result = sync_vacancies(
        project_key=args.project,
        jira_json_path=args.jira_json,
        save_jira_cache=args.save_jira_cache,
        seen_db_path=args.db,
        archive_path=args.archive,
        telegram_exports=args.telegram_export,
        output_vacancies=args.output_vacancies,
        output_graph=args.output_graph,
        build=not args.no_build,
        overwrite=args.overwrite,
        fetch_missing=args.fetch_missing,
        fetch_linkedin=args.fetch_linkedin,
        max_linkedin_fetches=args.max_linkedin_fetches,
        backfill_only=args.backfill_graph,
        use_gemini=args.use_gemini,
        gemini_api_key=os.environ.get("GEMINI_API_KEY", "").strip(),
        include_non_qa=args.include_non_qa,
        include_messages=args.include_messages,
        post_descriptions=args.post_descriptions,
        max_description_comments=args.max_description_comments,
    )
    print(
        f"Synced {result['vacancies_count']} vacancies "
        f"(mode={result['extractor_mode']}, skills={result['skills_count']}, "
        f"covered_jira={result['covered_jira_keys_count']})."
    )
    stats = result["stats"]
    print(
        f"Descriptions fetched: {stats['fetched_linkedin_pages']} from LinkedIn, "
        f"{stats['fetched_missing_pages']} from other sites; failed: {stats['failed_fetches']}. "
        f"Removed mismatched vacancies: {', '.join(result['removed_companies']) or 'none'}."
    )
    if args.post_descriptions:
        print(
            f"Vacancy texts added to Jira cards: {stats['description_comments_posted']}; "
            f"failed: {stats['description_comments_failed']}."
        )
    if args.report_missing:
        print(f"Unmatched QA Jira keys ({len(result['missing_qa_keys'])}): {', '.join(result['missing_qa_keys']) or 'none'}")
        print(f"Low-requirement Jira keys ({len(result['low_req_keys'])}): {', '.join(result['low_req_keys']) or 'none'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
