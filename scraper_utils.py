"""Shared security, HTTP, and parsing helpers for external job feeds and notifications."""

import logging
import re
import urllib.parse
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any, Callable, Dict, List, Sequence, Tuple, TypeVar

logger = logging.getLogger(__name__)

try:
    import defusedxml.ElementTree as _defused_et
except ImportError:  # pragma: no cover - optional dependency on minimal CI runners
    _defused_et = None  # type: ignore[assignment]

_UNSAFE_XML_DECL_RE = re.compile(r"<!\s*(?:DOCTYPE|ENTITY)\b", re.IGNORECASE)


def safe_fromstring(xml_content: str) -> Any:
    """Parse external XML safely, rejecting DTD/ENTITY declarations against XXE/DoS."""
    if not isinstance(xml_content, str):
        raise ValueError("XML content must be a string")
    if _UNSAFE_XML_DECL_RE.search(xml_content):
        raise ET.ParseError("XML document contains disallowed DOCTYPE or ENTITY declaration")
    if _defused_et is not None:
        return _defused_et.fromstring(xml_content)
    return ET.fromstring(xml_content)


def is_safe_http_url(url: str) -> bool:
    """Return True only for http:// or https:// URLs with a non-empty network host."""
    raw = (url or "").strip()
    if not raw or any(ord(ch) < 32 or ord(ch) == 127 for ch in raw):
        return False
    parsed = urllib.parse.urlsplit(raw)
    return parsed.scheme.lower() in {"http", "https"} and bool(parsed.netloc)


# ---------------------------------------------------------------------------
# Shared User-Agent pool and parallel HTTP helpers for ATS scrapers
# ---------------------------------------------------------------------------

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:133.0) Gecko/20100101 Firefox/133.0",
]

# Default cap on concurrent outbound HTTP requests to any single ATS provider.
ATS_MAX_WORKERS = 4

T = TypeVar("T")


def parallel_fetch_all(
    keys: Sequence[T],
    fetch_fn: Callable[[T], Any],
    *,
    max_workers: int = ATS_MAX_WORKERS,
) -> List[Tuple[T, Any]]:
    """Fetch data for *keys* concurrently, returning ``[(key, result), ...]`` in input order.

    Failed fetches log the exception and yield ``None`` as the result so one
    failing board never aborts the rest of the batch.
    """
    if not keys:
        return []

    def _safe_fetch(key: T) -> Any:
        try:
            return fetch_fn(key)
        except Exception as exc:
            logger.error("Parallel fetch failed for %s: %s", key, exc)
            return None

    # For a single key or serial cap (effective_workers == 1), skip thread-pool overhead.
    effective_workers = min(max(1, max_workers), len(keys))
    if effective_workers == 1:
        return [(key, _safe_fetch(key)) for key in keys]

    results: Dict[int, Tuple[T, Any]] = {}
    with ThreadPoolExecutor(max_workers=effective_workers) as pool:
        future_to_idx = {
            pool.submit(_safe_fetch, key): idx for idx, key in enumerate(keys)
        }
        for future in as_completed(future_to_idx):
            idx = future_to_idx[future]
            results[idx] = (keys[idx], future.result())

    return [results[i] for i in range(len(keys))]
