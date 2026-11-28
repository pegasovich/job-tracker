"""Shared security and parsing helpers for external job feeds and notifications."""

import re
import urllib.parse
import xml.etree.ElementTree as ET
from typing import Any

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
