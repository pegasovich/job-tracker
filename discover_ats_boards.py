"""Manual CLI helper to discover verified QA/SDET ATS boards.

Supports both ``colophon-group/jobseek`` ``boards.csv`` and
``storesignalhq/ats-job-boards`` ``boards.csv``. Not called by main.py or
tracker_cron.yml and never modifies config.py. Prints or writes candidate slugs
that expose at least one eligible remote QA/SDET role.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import logging
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

import config
from ashby_scraper import AshbyJobScraper
from greenhouse_scraper import GreenhouseJobScraper
from lever_scraper import LeverJobScraper
from linkedin_scraper import LinkedInJobScraper
from personio_scraper import PersonioJobScraper
from recruitee_scraper import RecruiteeJobScraper
from scraper_utils import parallel_fetch_all
from smartrecruiters_scraper import SmartRecruitersJobScraper
from workable_scraper import WorkableJobScraper

logger = logging.getLogger(__name__)

DEFAULT_BOARDS_CSV_URL = (
    "https://raw.githubusercontent.com/colophon-group/jobseek/main/apps/crawler/data/boards.csv"
)
STORESIGNAL_BOARDS_CSV_URL = (
    "https://raw.githubusercontent.com/storesignalhq/ats-job-boards/main/boards.csv"
)
SUPPORTED_ATS = (
    "greenhouse",
    "lever",
    "ashby",
    "workable",
    "smartrecruiters",
    "recruitee",
    "personio",
)

_CONFIG_LIST_ATTRS = {
    "greenhouse": "GREENHOUSE_COMPANIES",
    "lever": "LEVER_COMPANIES",
    "ashby": "ASHBY_COMPANIES",
    "workable": "WORKABLE_COMPANIES",
    "smartrecruiters": "SMARTRECRUITERS_COMPANIES",
    "recruitee": "RECRUITEE_COMPANIES",
    "personio": "PERSONIO_COMPANIES",
}

_SCRAPER_CLASSES = {
    "greenhouse": GreenhouseJobScraper,
    "lever": LeverJobScraper,
    "ashby": AshbyJobScraper,
    "workable": WorkableJobScraper,
    "smartrecruiters": SmartRecruitersJobScraper,
    "recruitee": RecruiteeJobScraper,
    "personio": PersonioJobScraper,
}


def get_existing_company_slugs() -> Dict[str, Set[str]]:
    """Return lowercased company slugs already configured in config.py per ATS."""
    existing: Dict[str, Set[str]] = {}
    for ats, attr in _CONFIG_LIST_ATTRS.items():
        items = getattr(config, attr, []) or []
        existing[ats] = {str(slug).strip().lower() for slug in items if str(slug).strip()}
    return existing


def load_csv_text(input_path: Optional[str] = None, url: str = DEFAULT_BOARDS_CSV_URL, timeout: int = 20) -> str:
    """Load boards.csv content from a local file or remote URL."""
    if input_path:
        return Path(input_path).read_text(encoding="utf-8-sig")

    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "QA-SDET-Job-Tracker/1.0 (+https://github.com/pegasovich/job-tracker)",
            "Accept": "text/csv,text/plain,*/*",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8-sig", errors="replace")


def parse_board_candidates(
    csv_text: str,
    existing_by_ats: Optional[Dict[str, Set[str]]] = None,
    allowed_ats: Optional[Set[str]] = None,
    min_open_jobs: int = 0,
) -> List[Dict[str, str]]:
    """Extract new supported ATS board candidates from jobseek or storesignalhq CSV text."""
    existing = existing_by_ats if existing_by_ats is not None else get_existing_company_slugs()
    supported = {a.lower() for a in (allowed_ats or set(SUPPORTED_ATS))} & set(SUPPORTED_ATS)
    seen_pairs: Set[Tuple[str, str]] = set()
    candidates: List[Dict[str, str]] = []

    reader = csv.DictReader(io.StringIO(csv_text or ""))
    fieldnames = {name.strip() for name in (reader.fieldnames or []) if name}
    is_storesignal = {"ats", "slug"}.issubset(fieldnames)

    for row in reader:
        if is_storesignal:
            ats = str(row.get("ats") or "").strip().lower()
            if ats not in supported:
                continue
            token = str(row.get("slug") or "").strip()
            if not token:
                continue
            raw_open = str(row.get("open_jobs") or "").strip()
            open_jobs = int(raw_open) if raw_open.isdigit() else 0
            if min_open_jobs > 0 and open_jobs < min_open_jobs:
                continue
            key = (ats, token.lower())
            if key in seen_pairs or token.lower() in existing.get(ats, set()):
                continue
            seen_pairs.add(key)
            candidates.append(
                {
                    "ats": ats,
                    "token": token,
                    "company_slug": str(row.get("company_name") or token).strip() or token,
                    "board_url": str(row.get("board_url") or "").strip(),
                    "open_jobs": str(open_jobs) if raw_open.isdigit() else "",
                }
            )
            continue

        ats = str(row.get("monitor_type") or "").strip().lower()
        if ats not in supported:
            continue

        raw_cfg = str(row.get("monitor_config") or "").strip()
        if not raw_cfg:
            continue
        try:
            cfg = json.loads(raw_cfg)
        except (ValueError, TypeError):
            continue
        if not isinstance(cfg, dict):
            continue

        token = str(cfg.get("token") or cfg.get("slug") or "").strip()
        if not token:
            continue

        key = (ats, token.lower())
        if key in seen_pairs or token.lower() in existing.get(ats, set()):
            continue
        seen_pairs.add(key)

        candidates.append(
            {
                "ats": ats,
                "token": token,
                "company_slug": str(row.get("company_slug") or token).strip(),
                "board_url": str(row.get("board_url") or "").strip(),
            }
        )

    if is_storesignal:
        candidates.sort(
            key=lambda item: int(item["open_jobs"]) if item.get("open_jobs", "").isdigit() else -1,
            reverse=True,
        )

    return candidates


def _default_probe_candidate(ats: str, token: str) -> List[Dict[str, Any]]:
    """Query a single ATS board using the repository's existing scraper classes."""
    scraper_cls = _SCRAPER_CLASSES.get(ats)
    if scraper_cls is None:
        return []
    scraper = scraper_cls(companies=[token])
    return scraper.search_jobs(remote_only=True, limit_per_company=10, qa_only=True)


def _is_eligible_probe_job(job: Dict[str, Any]) -> bool:
    """Return True when a probed job passes the tracker's QA, geo, remote, and language gates."""
    title = str(job.get("title") or "").strip()
    location = str(job.get("location") or "").strip()
    description = str(job.get("description") or "").strip()
    workplace_type = str(job.get("workplace_type") or "").strip().lower()
    if not title or not LinkedInJobScraper.is_qa_title(title):
        return False
    if workplace_type and workplace_type != "remote":
        return False
    if LinkedInJobScraper.is_non_software_healthcare_role(title, description):
        return False
    if LinkedInJobScraper.is_non_software_quality_evaluation_role(title, description):
        return False
    if getattr(config, "EXCLUDE_POLISH_DOMESTIC_ROLES", True) and config.is_polish_domestic_title(title):
        return False
    if location and LinkedInJobScraper.is_location_blocked(location):
        return False
    if description and LinkedInJobScraper.is_description_blocked(description):
        return False
    if config.has_non_allowed_language_requirement(f"{title} {description}"):
        return False
    return True


def probe_candidates(
    candidates: List[Dict[str, str]],
    probe_limit: int = 30,
    probe_fn: Optional[Callable[[str, str], List[Dict[str, Any]]]] = None,
    workers: int = 1,
) -> List[Dict[str, Any]]:
    """Probe up to probe_limit candidates and return those with eligible QA/SDET jobs."""
    if probe_limit <= 0 or not candidates:
        return []

    runner = probe_fn or _default_probe_candidate
    batch = candidates[:probe_limit]

    def _run_one(candidate: Dict[str, str]) -> Optional[List[Dict[str, Any]]]:
        try:
            return runner(candidate["ats"], candidate["token"]) or []
        except Exception as exc:
            logger.warning("Probe failed for %s/%s: %s", candidate["ats"], candidate["token"], exc)
            return None

    if workers > 1:
        results = parallel_fetch_all(batch, _run_one, max_workers=min(workers, 16))
    else:
        results = [(candidate, _run_one(candidate)) for candidate in batch]

    verified: List[Dict[str, Any]] = []
    for candidate, jobs in results:
        if not jobs:
            continue
        eligible_jobs = [job for job in jobs if _is_eligible_probe_job(job)]
        if eligible_jobs:
            verified.append(
                {
                    **candidate,
                    "qa_jobs_found": len(eligible_jobs),
                    "sample_titles": [str(j.get("title") or "").strip() for j in eligible_jobs[:3]],
                    "sample_locations": [str(j.get("location") or "").strip() for j in eligible_jobs[:3]],
                }
            )

    return verified


def _resolve_source_urls(source: str, custom_url: str) -> List[str]:
    """Return the list of boards.csv URLs to download for the selected source preset."""
    if custom_url:
        return [custom_url]
    preset = (source or "jobseek").strip().lower()
    if preset == "storesignalhq":
        return [STORESIGNAL_BOARDS_CSV_URL]
    if preset == "all":
        return [DEFAULT_BOARDS_CSV_URL, STORESIGNAL_BOARDS_CSV_URL]
    return [DEFAULT_BOARDS_CSV_URL]


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Discover verified remote QA/SDET ATS boards from jobseek/storesignalhq CSVs (read-only)."
    )
    parser.add_argument("--input", type=str, default="", help="Local path to boards.csv (skips HTTP download)")
    parser.add_argument(
        "--source",
        choices=("jobseek", "storesignalhq", "all"),
        default="jobseek",
        help="Remote boards.csv preset when --url and --input are omitted",
    )
    parser.add_argument("--url", type=str, default="", help="Explicit remote boards.csv URL override")
    parser.add_argument("--probe-limit", type=int, default=30, help="Maximum number of new boards to probe")
    parser.add_argument(
        "--min-open-jobs",
        type=int,
        default=0,
        help="Skip storesignalhq boards with fewer than N open jobs",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=1,
        help="Concurrent board probes (capped at 16; default: 1)",
    )
    parser.add_argument(
        "--ats",
        type=str,
        default=",".join(SUPPORTED_ATS),
        help="Comma-separated ATS list to inspect (default: all 7 supported ATS)",
    )
    parser.add_argument("--output", type=str, default="", help="Optional JSON file path to save verified candidates")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

    allowed_ats = {part.strip().lower() for part in args.ats.split(",") if part.strip()}
    existing = get_existing_company_slugs()
    candidates: List[Dict[str, str]] = []
    seen_pairs: Set[Tuple[str, str]] = set()

    if args.input:
        try:
            csv_text = load_csv_text(input_path=args.input)
        except (OSError, urllib.error.URLError, TimeoutError) as exc:
            logger.error("Failed to load boards.csv: %s", exc)
            return 1
        candidates = parse_board_candidates(
            csv_text,
            existing_by_ats=existing,
            allowed_ats=allowed_ats,
            min_open_jobs=args.min_open_jobs,
        )
    else:
        for url in _resolve_source_urls(args.source, args.url):
            try:
                csv_text = load_csv_text(url=url)
            except (OSError, urllib.error.URLError, TimeoutError) as exc:
                logger.error("Failed to load boards.csv from %s: %s", url, exc)
                return 1
            for item in parse_board_candidates(
                csv_text,
                existing_by_ats=existing,
                allowed_ats=allowed_ats,
                min_open_jobs=args.min_open_jobs,
            ):
                key = (item["ats"], item["token"].lower())
                if key not in seen_pairs:
                    seen_pairs.add(key)
                    candidates.append(item)

    logger.info("Found %d new candidate board(s); probing up to %d.", len(candidates), args.probe_limit)
    verified = probe_candidates(candidates, probe_limit=args.probe_limit, workers=max(1, args.workers))

    if args.output:
        Path(args.output).write_text(json.dumps(verified, indent=2, ensure_ascii=False), encoding="utf-8")
        logger.info("Wrote %d verified board(s) to %s", len(verified), args.output)
    else:
        print(json.dumps(verified, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
