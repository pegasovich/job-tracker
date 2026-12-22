"""Manual CLI helper to discover verified QA/SDET ATS boards from jobseek/boards.csv.

Not called by main.py or tracker_cron.yml and never modifies config.py.
Prints or writes candidate slugs that expose at least one eligible QA/SDET role.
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
from smartrecruiters_scraper import SmartRecruitersJobScraper
from workable_scraper import WorkableJobScraper

logger = logging.getLogger(__name__)

DEFAULT_BOARDS_CSV_URL = (
    "https://raw.githubusercontent.com/colophon-group/jobseek/main/apps/crawler/data/boards.csv"
)
SUPPORTED_ATS = ("greenhouse", "lever", "ashby", "workable", "smartrecruiters")

_CONFIG_LIST_ATTRS = {
    "greenhouse": "GREENHOUSE_COMPANIES",
    "lever": "LEVER_COMPANIES",
    "ashby": "ASHBY_COMPANIES",
    "workable": "WORKABLE_COMPANIES",
    "smartrecruiters": "SMARTRECRUITERS_COMPANIES",
}

_SCRAPER_CLASSES = {
    "greenhouse": GreenhouseJobScraper,
    "lever": LeverJobScraper,
    "ashby": AshbyJobScraper,
    "workable": WorkableJobScraper,
    "smartrecruiters": SmartRecruitersJobScraper,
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
) -> List[Dict[str, str]]:
    """Extract new supported ATS board candidates from jobseek boards.csv text."""
    existing = existing_by_ats if existing_by_ats is not None else get_existing_company_slugs()
    supported = {a.lower() for a in (allowed_ats or set(SUPPORTED_ATS))} & set(SUPPORTED_ATS)
    seen_pairs: Set[Tuple[str, str]] = set()
    candidates: List[Dict[str, str]] = []

    reader = csv.DictReader(io.StringIO(csv_text or ""))
    for row in reader:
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

    return candidates


def _default_probe_candidate(ats: str, token: str) -> List[Dict[str, Any]]:
    """Query a single ATS board using the repository's existing scraper classes."""
    scraper_cls = _SCRAPER_CLASSES.get(ats)
    if scraper_cls is None:
        return []
    scraper = scraper_cls(companies=[token])
    return scraper.search_jobs(remote_only=True, limit_per_company=10, qa_only=True)


def probe_candidates(
    candidates: List[Dict[str, str]],
    probe_limit: int = 30,
    probe_fn: Optional[Callable[[str, str], List[Dict[str, Any]]]] = None,
) -> List[Dict[str, Any]]:
    """Probe up to probe_limit candidates and return those with eligible QA/SDET jobs."""
    if probe_limit <= 0 or not candidates:
        return []

    runner = probe_fn or _default_probe_candidate
    verified: List[Dict[str, Any]] = []

    for candidate in candidates[:probe_limit]:
        ats = candidate["ats"]
        token = candidate["token"]
        try:
            jobs = runner(ats, token) or []
        except Exception as exc:
            logger.warning("Probe failed for %s/%s: %s", ats, token, exc)
            continue

        eligible_jobs = []
        for job in jobs:
            title = str(job.get("title") or "").strip()
            location = str(job.get("location") or "").strip()
            if not title or not LinkedInJobScraper.is_qa_title(title):
                continue
            if location and LinkedInJobScraper.is_location_blocked(location):
                continue
            eligible_jobs.append(job)

        if eligible_jobs:
            verified.append(
                {
                    **candidate,
                    "qa_jobs_found": len(eligible_jobs),
                    "sample_titles": [str(j.get("title") or "").strip() for j in eligible_jobs[:3]],
                }
            )

    return verified


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Discover verified remote QA/SDET ATS boards from jobseek/boards.csv (read-only)."
    )
    parser.add_argument("--input", type=str, default="", help="Local path to boards.csv (skips HTTP download)")
    parser.add_argument("--url", type=str, default=DEFAULT_BOARDS_CSV_URL, help="Remote boards.csv URL")
    parser.add_argument("--probe-limit", type=int, default=30, help="Maximum number of new boards to probe")
    parser.add_argument(
        "--ats",
        type=str,
        default=",".join(SUPPORTED_ATS),
        help="Comma-separated ATS list to inspect (default: all 5 supported ATS)",
    )
    parser.add_argument("--output", type=str, default="", help="Optional JSON file path to save verified candidates")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

    allowed_ats = {part.strip().lower() for part in args.ats.split(",") if part.strip()}
    try:
        csv_text = load_csv_text(input_path=args.input or None, url=args.url)
    except (OSError, urllib.error.URLError, TimeoutError) as exc:
        logger.error("Failed to load boards.csv: %s", exc)
        return 1

    candidates = parse_board_candidates(csv_text, allowed_ats=allowed_ats)
    logger.info("Found %d new candidate board(s); probing up to %d.", len(candidates), args.probe_limit)
    verified = probe_candidates(candidates, probe_limit=args.probe_limit)

    if args.output:
        Path(args.output).write_text(json.dumps(verified, indent=2, ensure_ascii=False), encoding="utf-8")
        logger.info("Wrote %d verified board(s) to %s", len(verified), args.output)
    else:
        print(json.dumps(verified, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
