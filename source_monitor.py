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
# The list still loads, but the site refuses the pages needed to check unclear locations.
_DETAIL_REFUSED_RE = re.compile(r"^Error querying .+ (?:job|detail) page: HTTP Error (?:401|403|429|451)\b")
DETAIL_REFUSED_PREFIX = "Job pages refused: "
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
        if record.levelno < logging.ERROR and not (
            _FAILURE_WARNING_RE.search(message) or _DETAIL_REFUSED_RE.search(message)
        ):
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
    company board does not mark the whole ATS as broken. Refused job pages are recorded
    even when the list itself works, because the affected jobs are skipped.
    """
    refused = [message for message in failures if _DETAIL_REFUSED_RE.search(message)]
    broken = [message for message in failures if message not in refused]
    if scanned <= 0 and len(broken) >= max(1, min_failures):
        return broken[-1]
    return DETAIL_REFUSED_PREFIX + refused[-1] if refused else ""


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
    never_days: int = 14,
) -> int:
    """Alert once per breakage and once per recovery. Returns the number of changes sent.

    Refused job pages are reported once and stay marked: a run without unclear jobs makes
    no such request, so it does not prove that the pages open again.
    """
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
        silent_for = _days_since(row["last_ok_at"] or row["first_run_at"], now)
        pages_refused = row["last_error"].startswith(DETAIL_REFUSED_PREFIX)

        if pages_refused and current in ("error", "silent") and row["last_scanned"] > 0:
            lines.append(f"🟢 <b>{safe_name}</b>: снова работает")
            changes[name] = ""
        elif pages_refused:
            if row["consecutive_error_runs"] >= error_runs and not current:
                error = html.escape(row["last_error"][len(DETAIL_REFUSED_PREFIX):][:200])
                lines.append(
                    f"🟠 <b>{safe_name}</b>: список вакансий открывается, а страницы вакансий нет. "
                    "Вакансии, где непонятно, подходит ли Ирландия, пропускаются\n"
                    f"<i>{error}</i>"
                )
                changes[name] = "pages"
        elif row["consecutive_error_runs"] >= error_runs:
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
            if current and current != "pages":
                lines.append(f"🟢 <b>{safe_name}</b>: снова работает")
                changes[name] = ""
        elif row["last_ok_at"] and silent_for >= silent_days and current != "silent":
            lines.append(
                f"🟡 <b>{safe_name}</b>: раньше находил вакансии, но уже {silent_for} дн. пусто. "
                "Возможно, сайт изменился"
            )
            changes[name] = "silent"
        elif not row["last_ok_at"] and silent_for >= never_days and current != "silent":
            lines.append(
                f"⚪ <b>{safe_name}</b>: отвечает, но за {silent_for} дн. не дал ни одной вакансии. "
                "Стоит проверить, нужен ли он"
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
