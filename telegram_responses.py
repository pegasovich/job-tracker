"""Answer buttons under Telegram job cards, collected without a server.

Every cloud run reads the presses that Telegram kept since the previous one. Answers are private,
but this repository, its Actions logs and its Actions cache are not: store answers only encrypted.
"""

import base64
import contextlib
import datetime
import hashlib
import json
import logging
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Dict, List

logger = logging.getLogger(__name__)

ANSWERS = {
    "applied": "✅ Откликнулся",
    "stack": "❌ Не тот стек",
    "country": "❌ Не та страна",
    "pay": "❌ Мало платят",
    "other": "❌ Другое",
}
_KEYBOARD_ROWS = (("applied",), ("stack", "country"), ("pay", "other"))
_MONTHS = (
    "января", "февраля", "марта", "апреля", "мая", "июня",
    "июля", "августа", "сентября", "октября", "ноября", "декабря",
)
# Telegram will never accept the edit, e.g. the card is already marked or was deleted.
_FINAL_ERROR_CODES = {400, 403}


def response_key(job_id: str) -> str:
    """Short job reference: Telegram limits callback_data to 64 bytes, job IDs can be longer."""
    return hashlib.sha256(job_id.encode("utf-8")).hexdigest()[:16]


def response_keyboard(job_id: str) -> Dict[str, Any]:
    key = response_key(job_id)
    return {
        "inline_keyboard": [
            [{"text": ANSWERS[answer], "callback_data": f"{answer}:{key}"} for answer in row]
            for row in _KEYBOARD_ROWS
        ]
    }


def answer_mark(answer: str, answered_at: str) -> str:
    if answer != "applied":
        return ANSWERS[answer]
    day = datetime.datetime.fromisoformat(answered_at)
    return f"✅ Отклик {day.day} {_MONTHS[day.month - 1]}"


class ResponseStore:
    """Answers and the Telegram read position, saved together as one encrypted value.

    Pull requests from forks can read this repository's Actions cache but not its secrets, so the
    key comes from the bot token. A new token cannot read old answers and starts an empty store.
    """

    def __init__(self, db_path: str, bot_token: str):
        # Imported here because a local tracker has no answer buttons and may lack the package.
        from cryptography.fernet import Fernet, InvalidToken

        if not bot_token:
            raise RuntimeError("TELEGRAM_BOT_TOKEN is needed to read Telegram answers")
        digest = hashlib.sha256(f"telegram-answers:{bot_token}".encode("utf-8")).digest()
        self._cipher = Fernet(base64.urlsafe_b64encode(digest))
        self.db_path = str(db_path)
        self._state: Dict[str, Any] = {"next_update_id": 0, "answers": {}}
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        with self._session() as conn:
            conn.execute(
                "CREATE TABLE IF NOT EXISTS telegram_answers "
                "(id INTEGER PRIMARY KEY CHECK (id = 1), encrypted BLOB NOT NULL)"
            )
            row = conn.execute("SELECT encrypted FROM telegram_answers").fetchone()
        if row:
            try:
                self._state = json.loads(self._cipher.decrypt(row[0]))
            except InvalidToken:
                logger.warning("Saved Telegram answers use another bot token; starting an empty store")

    @contextmanager
    def _session(self):
        with contextlib.closing(sqlite3.connect(self.db_path)) as conn:
            with conn:
                yield conn

    def _save_state(self) -> None:
        encrypted = self._cipher.encrypt(json.dumps(self._state, ensure_ascii=False).encode("utf-8"))
        with self._session() as conn:
            conn.execute("INSERT OR REPLACE INTO telegram_answers VALUES (1, ?)", (encrypted,))

    @property
    def next_update_id(self) -> int:
        return self._state["next_update_id"]

    def set_next_update_id(self, update_id: int) -> None:
        self._state["next_update_id"] = update_id
        self._save_state()

    def save(self, job: Dict[str, Any], answer: str) -> str:
        """Store the answer and return when it was first received."""
        saved = self._state["answers"].setdefault(job["id"], {"jira_key": ""})
        if saved.get("answer") != answer:
            now = datetime.datetime.now(datetime.timezone.utc).isoformat()
            saved.update(
                title=job["title"], company=job["company"], url=job["url"], answer=answer, answered_at=now
            )
            self._save_state()
        return saved["answered_at"]

    def applications_without_card(self) -> List[Dict[str, Any]]:
        return [
            {"job_id": job_id, **saved}
            for job_id, saved in self._state["answers"].items()
            if saved["answer"] == "applied" and not saved["jira_key"]
        ]

    def set_jira_key(self, job_id: str, jira_key: str) -> None:
        self._state["answers"][job_id]["jira_key"] = jira_key
        self._save_state()


def collect_responses(notifier, db, store: ResponseStore) -> int:
    """Save new presses, replace the buttons on those cards with a mark, and return their count.

    The read position moves only after every card is marked. Telegram keeps unread presses for
    24 hours, so a failed run, or one whose archive was not saved, reads them again.
    """
    response = notifier.call_api(
        "getUpdates",
        {
            "offset": store.next_update_id,
            "limit": 100,
            "timeout": 0,
            "allowed_updates": ["callback_query"],
        },
    )
    if not response.get("ok"):
        logger.warning("Telegram did not return button presses (error %s)", response.get("error_code"))
        return 0
    updates = response["result"]

    presses = {}
    ignored_answer = 0
    ignored_chat = 0
    for update in updates:
        query = update.get("callback_query") or {}
        message = query.get("message") or {}
        answer, _, key = str(query.get("data") or "").partition(":")
        if answer not in ANSWERS:
            ignored_answer += 1
            continue
        if str(message.get("chat", {}).get("id")) != str(notifier.chat_id):
            ignored_chat += 1
            continue
        presses[key] = (answer, message["message_id"], query["id"])  # The last press wins.

    jobs = {response_key(job["id"]): job for job in db.get_seen_jobs()} if presses else {}
    collected = 0
    missing_job = 0
    edit_failed = 0
    for key, (answer, message_id, query_id) in presses.items():
        if key not in jobs:
            missing_job += 1
            continue
        answered_at = store.save(jobs[key], answer)
        # Stops the loading animation on the button; Telegram rejects this for older presses.
        notifier.call_api("answerCallbackQuery", {"callback_query_id": query_id})
        mark = {"text": answer_mark(answer, answered_at), "callback_data": "done"}
        result = notifier.call_api(
            "editMessageReplyMarkup",
            {
                "chat_id": notifier.chat_id,
                "message_id": message_id,
                "reply_markup": {"inline_keyboard": [[mark]]},
            },
        )
        if not result.get("ok") and result.get("error_code") not in _FINAL_ERROR_CODES:
            edit_failed += 1
            logger.info(
                "Telegram button poll: offset=%s updates=%s collected=%s ignored_answer=%s "
                "ignored_chat=%s missing_job=%s edit_failed=%s",
                store.next_update_id, len(updates), collected, ignored_answer,
                ignored_chat, missing_job, edit_failed,
            )
            return collected
        collected += 1

    logger.info(
        "Telegram button poll: offset=%s updates=%s collected=%s ignored_answer=%s "
        "ignored_chat=%s missing_job=%s edit_failed=%s",
        store.next_update_id, len(updates), collected, ignored_answer,
        ignored_chat, missing_job, edit_failed,
    )
    if updates:
        store.set_next_update_id(updates[-1]["update_id"] + 1)
    return collected
