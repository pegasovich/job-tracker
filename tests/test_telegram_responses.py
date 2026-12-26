import io
import json
import urllib.error
from datetime import datetime, timezone
from unittest.mock import MagicMock, patch

import pytest

import applications_to_jira
from telegram_notifier import TelegramNotifier
from telegram_responses import ANSWERS, ResponseStore, answer_mark, collect_responses, response_key

CHAT_ID = "123456789"


class FakeTelegram:
    """Keeps presses the way Telegram does: a read confirms only updates below its offset."""

    chat_id = CHAT_ID

    def __init__(self, updates):
        self.updates = updates
        self.edits = []
        self.edit_result = {"ok": True}

    def call_api(self, method, payload):
        if method == "getUpdates":
            self.updates = [u for u in self.updates if u["update_id"] >= payload["offset"]]
            return {"ok": True, "result": list(self.updates)}
        if method == "editMessageReplyMarkup":
            self.edits.append((payload["message_id"], payload["reply_markup"]["inline_keyboard"]))
            return self.edit_result
        return {"ok": True}


def press(update_id, job_id, answer, message_id=10, chat_id=CHAT_ID):
    return {
        "update_id": update_id,
        "callback_query": {
            "id": str(update_id),
            "data": f"{answer}:{response_key(job_id)}",
            "message": {"message_id": message_id, "chat": {"id": int(chat_id)}, "date": 0},
        },
    }


@pytest.fixture
def store(tmp_path):
    return ResponseStore(tmp_path / "archive.db", "token")


@pytest.fixture
def db(memory_db, sample_job):
    memory_db.add_job(sample_job)
    return memory_db


def _response(body, status=200):
    resp = MagicMock(status=status)
    resp.read.return_value = json.dumps(body).encode()
    resp.__enter__.return_value = resp
    return resp


def _sent_payload(notifier, job):
    with patch("telegram_notifier.urllib.request.urlopen", return_value=_response({"ok": True})) as urlopen:
        assert notifier.send_job_alert(job)
    return json.loads(urlopen.call_args[0][0].data)


def test_card_has_every_answer_and_fits_telegram_limit(sample_job):
    job = {**sample_job, "id": "greenhouse_" + "x" * 200}
    payload = _sent_payload(TelegramNotifier("fake", CHAT_ID, answer_buttons=True), job)
    buttons = [button for row in payload["reply_markup"]["inline_keyboard"] for button in row]
    assert [button["text"] for button in buttons] == list(ANSWERS.values())
    assert all(len(button["callback_data"].encode()) <= 64 for button in buttons)


def test_card_has_no_buttons_by_default(notifier_configured, sample_job):
    assert "reply_markup" not in _sent_payload(notifier_configured, sample_job)


def test_press_is_saved_and_buttons_become_a_mark(db, store, sample_job):
    telegram = FakeTelegram([press(5, sample_job["id"], "applied")])
    assert collect_responses(telegram, db, store) == 1

    [application] = store.applications_without_card()
    assert (application["job_id"], application["company"]) == (sample_job["id"], sample_job["company"])
    [(message_id, [[mark]])] = telegram.edits
    assert message_id == 10
    assert mark["text"] == answer_mark("applied", datetime.now(timezone.utc).isoformat())

    assert collect_responses(telegram, db, store) == 0
    assert len(telegram.edits) == 1


def test_mark_text():
    assert answer_mark("applied", "2026-12-23T14:51:00+00:00") == "✅ Отклик 23 декабря"
    assert answer_mark("pay", "2026-12-23T14:51:00+00:00") == "❌ Мало платят"


def test_last_press_on_a_card_wins(db, store, sample_job):
    telegram = FakeTelegram([press(1, sample_job["id"], "applied"), press(2, sample_job["id"], "stack")])
    assert collect_responses(telegram, db, store) == 1
    assert store.applications_without_card() == []
    assert telegram.edits[0][1][0][0]["text"] == ANSWERS["stack"]


def test_presses_from_another_chat_and_unknown_data_are_ignored(db, store, sample_job, caplog):
    telegram = FakeTelegram(
        [
            press(1, sample_job["id"], "applied", chat_id="999"),
            press(2, "never_seen", "applied"),
            press(3, sample_job["id"], "done"),
            {"update_id": 4, "message": {"text": "hello"}},
        ]
    )
    with caplog.at_level("INFO"):
        assert collect_responses(telegram, db, store) == 0
    assert store.applications_without_card() == [] and telegram.edits == []
    assert store.next_update_id == 5
    assert "updates=4 collected=0 ignored_answer=2 ignored_chat=1 missing_job=1 edit_failed=0" in caplog.text
    assert "applied" not in caplog.text


def test_failed_edit_is_retried_on_the_next_run(db, store, sample_job):
    telegram = FakeTelegram([press(1, sample_job["id"], "applied")])
    telegram.edit_result = {"ok": False, "error_code": 429}
    assert collect_responses(telegram, db, store) == 0
    assert len(store.applications_without_card()) == 1

    telegram.edit_result = {"ok": True}
    assert collect_responses(telegram, db, store) == 1


def test_deleted_card_does_not_block_later_presses(db, store, sample_job):
    telegram = FakeTelegram([press(1, sample_job["id"], "applied")])
    telegram.edit_result = {"ok": False, "error_code": 400}
    assert collect_responses(telegram, db, store) == 1
    assert store.next_update_id == 2


def test_lost_archive_reads_the_same_presses_again(db, store, sample_job, tmp_path):
    telegram = FakeTelegram([press(1, sample_job["id"], "applied")])
    collect_responses(telegram, db, store)
    restored = ResponseStore(tmp_path / "previous_archive.db", "token")
    assert collect_responses(telegram, db, restored) == 1
    assert len(restored.applications_without_card()) == 1


def test_answers_are_readable_only_with_the_bot_token(store, sample_job, tmp_path, caplog):
    store.save(sample_job, "applied")
    store.set_next_update_id(7)
    raw = (tmp_path / "archive.db").read_bytes()
    for private in (sample_job["id"], sample_job["title"], sample_job["company"], "applied", "answered_at"):
        assert private.encode() not in raw

    reopened = ResponseStore(tmp_path / "archive.db", "token")
    assert reopened.next_update_id == 7
    assert len(reopened.applications_without_card()) == 1

    other = ResponseStore(tmp_path / "archive.db", "another token")
    assert other.next_update_id == 0 and other.applications_without_card() == []
    assert "another bot token" in caplog.text


def test_store_needs_the_bot_token(tmp_path):
    with pytest.raises(RuntimeError, match="TELEGRAM_BOT_TOKEN"):
        ResponseStore(tmp_path / "archive.db", "")


def test_refused_read_is_logged(db, store, caplog):
    notifier = MagicMock(chat_id=CHAT_ID)
    notifier.call_api.return_value = {"ok": False, "error_code": 409}
    assert collect_responses(notifier, db, store) == 0
    assert "409" in caplog.text


def test_unreachable_telegram_changes_nothing(db, store):
    notifier = TelegramNotifier("SECRET_TOKEN", CHAT_ID)
    with patch("telegram_notifier.urllib.request.urlopen", side_effect=urllib.error.URLError("down")):
        assert collect_responses(notifier, db, store) == 0
    assert store.next_update_id == 0


def test_api_errors_are_returned_without_the_token_in_logs(caplog):
    notifier = TelegramNotifier("SECRET_TOKEN", CHAT_ID)
    body = io.BytesIO(b'{"ok": false, "error_code": 400}')
    error = urllib.error.HTTPError("https://api.telegram.org/botSECRET_TOKEN/x", 400, "Bad Request", {}, body)
    with patch("telegram_notifier.urllib.request.urlopen", side_effect=error):
        assert notifier.call_api("editMessageReplyMarkup", {}) == {"ok": False, "error_code": 400}
    with patch("telegram_notifier.urllib.request.urlopen", side_effect=TimeoutError):
        assert notifier.call_api("getUpdates", {}) == {"ok": False}
    assert "SECRET_TOKEN" not in caplog.text


@pytest.fixture
def jira(monkeypatch):
    """Replace every Jira request with an in-memory project."""
    issues, calls = [], []

    def jira_json(_base, _auth, path, *, method="GET", body=None):
        calls.append((method, path, body))
        return {"key": "JA-900"}

    monkeypatch.setattr(applications_to_jira.jira, "jira_client", lambda: ("https://jira.example", {}))
    monkeypatch.setattr(applications_to_jira.jira, "fetch_jira_issues", lambda *_a: issues)
    monkeypatch.setattr(applications_to_jira.jira, "jira_json", jira_json)
    monkeypatch.setattr(
        applications_to_jira.jira,
        "transition_issue",
        lambda _base, _auth, key, status: calls.append(("transition", key, status)),
    )
    monkeypatch.setattr(
        applications_to_jira.jira, "rank_issue_to_top", lambda *_a: calls.append(("rank", _a[3], None))
    )
    return MagicMock(issues=issues, calls=calls)


def test_application_gets_a_card_once(store, sample_job, jira):
    store.save(sample_job, "applied")
    assert applications_to_jira.sync_applications(store) == 1
    assert [call[0] for call in jira.calls] == ["POST", "transition", "rank"]
    assert jira.calls[1][1:] == ("JA-900", "Applied / Waiting")
    fields = jira.calls[0][2]["fields"]
    assert fields["summary"] == f"{sample_job['company']} — {sample_job['title']}"
    assert sample_job["url"] in json.dumps(fields["description"])

    assert applications_to_jira.sync_applications(store) == 0
    assert len(jira.calls) == 3


@pytest.mark.parametrize(
    "summary, description",
    [
        ("Tech Innovations — Senior SDET / QA Automation Engineer", {}),
        (
            "Employer to verify — SDET",
            applications_to_jira.jira.make_adf(
                [[applications_to_jira.jira.text_node("Link", "https://www.linkedin.com/jobs/view/123456")]]
            ),
        ),
    ],
)
def test_card_created_from_an_email_is_reused(store, sample_job, jira, summary, description):
    jira.issues.append({"key": "JA-7", "fields": {"summary": summary, "description": description}})
    store.save(sample_job, "applied")
    assert applications_to_jira.sync_applications(store) == 0
    assert jira.calls == []
    assert store.applications_without_card() == []


def test_other_role_at_the_same_company_gets_its_own_card(store, sample_job, jira):
    jira.issues.append({"key": "JA-7", "fields": {"summary": "Tech Innovations Ltd — QA Lead"}})
    store.save(sample_job, "applied")
    assert applications_to_jira.sync_applications(store) == 1


def test_rejection_reasons_never_reach_jira(store, sample_job, jira):
    store.save(sample_job, "pay")
    assert applications_to_jira.sync_applications(store) == 0
    assert jira.calls == []


def test_jira_failure_keeps_the_application_queued(store, sample_job, jira, monkeypatch, capsys):
    store.save(sample_job, "applied")
    monkeypatch.setattr(applications_to_jira, "ResponseStore", lambda *_args: store)
    monkeypatch.setattr(
        applications_to_jira.jira,
        "fetch_jira_issues",
        MagicMock(side_effect=applications_to_jira.jira.SafeRequestError("Jira issue search failed")),
    )
    assert applications_to_jira.main() == 1
    assert len(store.applications_without_card()) == 1
    assert sample_job["company"] not in capsys.readouterr().out
