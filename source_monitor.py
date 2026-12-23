"""
Detects broken job sources and reports them to Telegram.

Scrapers catch their own request errors and return an empty list, so a dead source
used to look the same as "no matching vacancies". SourceErrorCapture reads the errors
scrapers already log, and report_source_problems() sends one message when a source
breaks and one when it recovers.
"""

import datetime
import html
import logging
import re
import threading
from typing import Any, Dict, Iterable, List

logger = logging.getLogger(__name__)

# Warnings that mean the source itself failed. Other scraper warnings (a skipped URL,
# one unavailable detail page) are routine.
_FAILURE_WARNING_RE = re.compile(r"^(?:Unexpected|Could not parse|Неожиданный статус)|API returned an un")
_URL_QUERY_RE = re.compile(r"\?[^\s)'\"]+")


class SourceErrorCapture(logging.Handler):
    """Collects source failures logged by scraper modules since the last drain()."""

    def __init__(self) -> None:
        super().__init__(level=logging.WARNING)
        self._messages: List[str] = []
        self._messages_lock = threading.Lock()

    def emit(self, record: logging.LogRecord) -> None:
        if not (record.name.endswith("_scraper") or record.name == "scraper_utils"):
            return
        message = record.getMessage()
        if record.levelno < logging.ERROR and not _FAILURE_WARNING_RE.search(message):
            return
        # last_error is stored in the public jobs_seen.db, so drop URL parameters.
        with self._messages_lock:
            self._messages.append(_URL_QUERY_RE.sub("", message))

    def drain(self) -> List[str]:
        with self._messages_lock:
            messages, self._messages = self._messages, []
        return messages


def source_error(scanned: int, failures: List[str], min_failures: int = 1) -> str:
    """Return the error to record, or "" when the source works.

    min_failures is the number of requests a multi-board source makes, so one dead
    company board does not mark the whole ATS as broken.
    """
    if scanned > 0 or len(failures) < max(1, min_failures):
        return ""
    return failures[-1]


def _days_since(timestamp: str, now: datetime.datetime) -> int:
    try:
        return (now - datetime.datetime.fromisoformat(timestamp)).days
    except (TypeError, ValueError):
        return 0


def report_source_problems(
    db: Any,
    notifier: Any,
    sources: Iterable[str],
    *,
    error_runs: int = 3,
    silent_days: int = 7,
) -> int:
    """Alert once per breakage and once per recovery. Returns the number of changes sent."""
    polled = set(sources)
    now = datetime.datetime.now(datetime.timezone.utc)
    lines: List[str] = []
    changes: Dict[str, str] = {}

    for row in db.get_source_health():
        name = row["source"]
        if name not in polled:
            continue
        safe_name = html.escape(name)
        current = row["alert_kind"]
        silent_for = _days_since(row["last_ok_at"], now) if row["last_ok_at"] else 0

        if row["consecutive_error_runs"] >= error_runs:
            if current != "error":
                error = html.escape(row["last_error"][:200])
                lines.append(
                    f"🔴 <b>{safe_name}</b>: не отвечает {row['consecutive_error_runs']} проверки подряд\n"
                    f"<i>{error}</i>"
                )
                changes[name] = "error"
        elif row["last_error"]:
            continue  # Failing, but not for long enough to report yet.
        elif row["last_scanned"] > 0 or current == "error":
            if current:
                lines.append(f"🟢 <b>{safe_name}</b>: снова работает")
                changes[name] = ""
        elif silent_for >= silent_days and not current:
            lines.append(
                f"🟡 <b>{safe_name}</b>: раньше находил вакансии, но уже {silent_for} дн. пусто. "
                "Возможно, сайт изменился"
            )
            changes[name] = "silent"

    if not lines:
        return 0
    if not notifier.send_message("🛠 <b>Состояние источников</b>\n\n" + "\n\n".join(lines)):
        logger.error("Не удалось отправить уведомление об источниках; повтор при следующем запуске")
        return 0
    for name, kind in changes.items():
        db.set_source_alert(name, kind)
    return len(changes)
