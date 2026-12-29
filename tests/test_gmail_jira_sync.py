import base64
import email.message
import io
import json
import sys
import types
import urllib.error
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import pytest

import gmail_jira_sync as sync


def _b64(text: str) -> str:
    return base64.urlsafe_b64encode(text.encode("utf-8")).decode("ascii").rstrip("=")


def test_request_context_labels_gmail_operations_without_message_ids():
    url = "https://gmail.googleapis.com/gmail/v1/users/me/messages/private-message-id?format=full"

    context = sync.request_context(url)

    assert context == "Gmail message retrieval"
    assert "private-message-id" not in context


def test_request_context_labels_jira_search_without_query_data():
    url = "https://pegasovich.atlassian.net/rest/api/3/search/jql?jql=private-query"

    context = sync.request_context(url)

    assert context == "Jira issue search"
    assert "private-query" not in context


def test_request_context_labels_jira_attachment_upload_without_issue_key():
    url = "https://pegasovich.atlassian.net/rest/api/3/issue/JA-123/attachments"

    context = sync.request_context(url)

    assert context == "Jira proof attachment upload"
    assert "JA-123" not in context


def test_safe_error_reason_extracts_codes_without_server_messages():
    payload = json.dumps({
        "error": {
            "status": "PERMISSION_DENIED",
            "message": "Private message subject should not be logged",
            "errors": [{"reason": "insufficientPermissions", "message": "Private detail"}],
        }
    }).encode()

    reason = sync.safe_error_reason(payload)

    assert reason == "PERMISSION_DENIED, insufficientPermissions"
    assert "Private" not in reason


def test_safe_error_reason_ignores_unsafe_reason_values():
    payload = json.dumps({"error": {"errors": [{"reason": "permission denied for user@example.com"}]}}).encode()

    assert sync.safe_error_reason(payload) == ""


def test_rate_limit_403_is_retried_but_permission_403_is_not():
    rate_limit = json.dumps({"error": {"errors": [{"reason": "rateLimitExceeded"}]}}).encode()
    permission = json.dumps({"error": {"errors": [{"reason": "domainPolicy"}]}}).encode()

    assert sync.is_retryable_http_error(403, rate_limit)
    assert not sync.is_retryable_http_error(403, permission)
    assert sync.is_retryable_http_error(503, b"")


def test_druva_role_filled_email_is_matched_as_rejection_with_role():
    subject = "Thank You for Considering Druva - Role has been filled"
    body = (
        "We’re excited that you were interested in the Senior Staff Engineer, QA role at Druva! "
        "The position was a popular one and we had a large pool of qualified applicants. "
        "The team has moved forward with another candidate that was further along in the process."
    )

    event = sync.classify_email(subject, body)

    assert event is not None
    assert event.target_status == "Rejected"
    assert sync.find_company(f"{subject}\n{body}", "no-reply@druva.com", []) == "Druva"
    assert sync.find_role(subject, body) == "Senior Staff Engineer, QA"


def test_run_cli_hides_unexpected_exception_details(monkeypatch, capsys):
    def boom():
        raise ValueError("Secret subject: Interview at SecretCorp")

    monkeypatch.setattr(sync, "main", boom)

    code = sync.run_cli()
    captured = capsys.readouterr()

    assert code == 1
    assert captured.err.strip() == "Gmail → Jira sync stopped safely (ValueError)"
    assert "SecretCorp" not in captured.err
    assert "Traceback" not in captured.err


def test_xml_safe_text_strips_control_chars_and_escapes_markup():
    raw = "Hello\x00\x0b\x1f <script>&\"test\""

    assert sync.xml_safe_text(raw) == 'Hello &lt;script&gt;&amp;"test"'


def test_jira_client_validates_https_and_rejects_embedded_credentials(monkeypatch):
    monkeypatch.setenv("JIRA_EMAIL", "user@example.com")
    monkeypatch.setenv("JIRA_API_TOKEN", "token123")

    monkeypatch.setenv("JIRA_BASE_URL", "http://pegasovich.atlassian.net")
    with pytest.raises(RuntimeError):
        sync.jira_client()

    monkeypatch.setenv("JIRA_BASE_URL", "https://user:pass@pegasovich.atlassian.net")
    with pytest.raises(RuntimeError):
        sync.jira_client()

    monkeypatch.setenv("JIRA_BASE_URL", "https://pegasovich.atlassian.net/")
    base, headers = sync.jira_client()
    assert base == "https://pegasovich.atlassian.net"
    assert headers["Authorization"].startswith("Basic ")


def test_email_match_data_ignores_promotions_and_mailing_lists():
    promo = {
        "id": "m1",
        "threadId": "t1",
        "labelIds": ["INBOX", "CATEGORY_PROMOTIONS"],
        "payload": {
            "headers": [
                {"name": "Subject", "value": "Thank you for applying"},
                {"name": "From", "value": "news@promo.example.com"},
            ],
            "mimeType": "text/plain",
            "body": {"data": _b64("Thank you for applying with us.")},
        },
    }
    mailing_list = {
        "id": "m2",
        "threadId": "t2",
        "labelIds": ["INBOX"],
        "payload": {
            "headers": [
                {"name": "Subject", "value": "Weekly QA Digest"},
                {"name": "From", "value": "digest@example.com"},
                {"name": "List-Id", "value": "<qa-digest.example.com>"},
            ],
            "mimeType": "text/plain",
            "body": {"data": _b64("We are not moving forward with old ads.")},
        },
    }
    ats_reply = {
        "id": "m3",
        "threadId": "t3",
        "labelIds": ["INBOX", "CATEGORY_UPDATES"],
        "payload": {
            "headers": [
                {"name": "Subject", "value": "Application update"},
                {"name": "From", "value": "no-reply@acme.com"},
                {"name": "Precedence", "value": "bulk"},
            ],
            "mimeType": "text/plain",
            "body": {"data": _b64("Thank you for applying to Acme.")},
        },
    }

    assert sync.email_match_data(promo)["event"] is None
    assert sync.email_match_data(mailing_list)["event"] is None
    assert sync.email_match_data(ats_reply)["event"] is not None
    assert sync.email_match_data(ats_reply)["event"].target_status == "Applied / Waiting"


def test_classify_email_handles_rejection_variants_and_avoids_false_positives():
    unable = sync.classify_email(
        "Your application to Acme",
        "Thank you for applying. Unfortunately we are unable to move forward at this time.",
    )
    assert unable is not None and unable.target_status == "Rejected"

    ukrainian_interview = sync.classify_email(
        "Запрошення",
        "Серед інших кандидатів ми запрошуємо на співбесіду на роль QA.",
    )
    assert ukrainian_interview is not None and ukrainian_interview.target_status == "Interview"

    unsubscribe_footer = sync.classify_email(
        "Вітаємо!",
        "Запрошуємо на співбесіду. Політика конфіденційності: відмова від розсилки можлива будь-коли.",
    )
    assert unsubscribe_footer is not None and unsubscribe_footer.target_status == "Interview"


def test_classify_email_does_not_reject_conditional_not_selected_in_receipt():
    grafana_receipt = sync.classify_email(
        "Thank you for applying to Grafana Labs",
        (
            "Oleg,\n"
            "Thank you for your interest in Grafana Labs! We wanted to let you know we received your "
            "application for AI Staff Application Security Engineer | Ireland | Remote.\n"
            "If you are not selected for this position, keep an eye on our jobs page as we're growing "
            "and adding openings regularly.\n"
            "The Grafana Recruiting Team"
        ),
    )
    assert grafana_receipt is not None
    assert grafana_receipt.target_status == "Applied / Waiting"

    for conditional_phrase in (
        "If you're not selected for this role, we may reach out later.",
        "If not selected, your profile stays on file.",
        "In the event you are not selected, please apply again.",
        "If your application is not selected, we will let you know.",
    ):
        event = sync.classify_email(
            "Thank you for applying",
            f"We received your application. {conditional_phrase}",
        )
        assert event is not None and event.target_status == "Applied / Waiting"

    real_rejection = sync.classify_email(
        "Update on your application",
        "Thank you for applying. Unfortunately, your application was not selected for this role.",
    )
    assert real_rejection is not None and real_rejection.target_status == "Rejected"

    simple_rejection = sync.classify_email("Application status", "Status: Not selected")
    assert simple_rejection is not None and simple_rejection.target_status == "Rejected"


def test_date_query_excludes_promotions_social_and_covers_all_stages():
    query = sync.date_query(datetime(2026, 11, 1, tzinfo=timezone.utc))

    assert "after:2026/11/01 -in:sent -category:promotions -category:social" in query
    assert '"screening call"' in query
    assert '"technical assessment"' in query
    assert '"formal job offer"' in query
    assert '"unable to move forward"' in query


def test_application_receipt_query_searches_promotions_for_explicit_receipts():
    query = sync.application_receipt_date_query(datetime(2026, 11, 1, tzinfo=timezone.utc))

    assert query.startswith("after:2026/11/01 -in:sent ")
    assert '"received your information"' in query
    assert "-category:promotions" not in query
    assert "-category:social" not in query


def test_find_company_uses_word_boundaries_and_ignores_generic_subdomains():
    issues = [{"key": "JA-1", "fields": {"summary": "Wise — QA Engineer"}}]

    assert sync.find_company("Otherwise we proceed with Best Regards.", "jobs@mail.acme.com", issues) == "Acme"
    assert sync.find_company("Application update", "no-reply@us.greenhouse-mail.io", issues) == ""
    assert sync.find_company("Update from Wise hiring team", "talent@wise.com", issues) == "Wise"


def test_find_company_prefers_explicit_subject_over_incidental_known_company_in_body():
    issues = [{"key": "JA-181", "fields": {"summary": "will carefully review your — Job application (role not stated)"}}]

    company = sync.find_company(
        "Thank you for applying to GR8_TECH\nWe will carefully review your application.",
        "no-reply@ashbyhq.com",
        issues,
    )

    assert company == "GR8_TECH"


def test_linkedin_easy_apply_prefers_explicit_employer_over_body_company_match():
    issue = {
        "key": "JA-100",
        "fields": {
            "summary": "Python — Opportunity – Automation Engineer | QA Test Automation : Remote",
            "description": {},
            "comment": {"comments": []},
        },
    }
    email = sync.email_match_data({
        "id": "li-easy-apply-1",
        "threadId": "li-easy-thread-1",
        "labelIds": ["INBOX"],
        "payload": {
            "headers": [
                {"name": "Subject", "value": "Oleg, your application was sent to Intec Select"},
                {"name": "From", "value": "LinkedIn <jobs-noreply@linkedin.com>"},
            ],
            "mimeType": "text/plain",
            "body": {"data": _b64("Automation Test Engineer – Regression Testing\nPython experience is required.")},
        },
    })

    # update_one_email repeats company discovery with current Jira summaries.
    # The word Python in the role description must not override the named employer.
    email["company"] = sync.find_company(
        f"{email['subject']}\n{sync.strip_quoted_reply(email['body'])}",
        email["sender"],
        [issue],
    )

    assert email["linkedin_kind"] == "easy_apply"
    assert email["company"] == "Intec Select"
    assert sync.select_issue(email, [issue]) is None


def test_select_issue_uses_word_boundaries_and_does_not_guess_on_role_tie():
    issues = [
        {"key": "JA-10", "fields": {"summary": "Metabase — QA Engineer", "description": {}, "comment": {"comments": []}}},
        {"key": "JA-11", "fields": {"summary": "Acme — Senior QA Engineer", "description": {}, "comment": {"comments": []}}},
        {"key": "JA-12", "fields": {"summary": "Acme — Senior QA Lead", "description": {}, "comment": {"comments": []}}},
    ]
    meta_email = {"id": "m10", "gmail_url": "https://mail.google.com/mail/u/0/#all/t10", "company": "Meta", "role": "QA Engineer"}
    tied_acme_email = {"id": "m11", "gmail_url": "https://mail.google.com/mail/u/0/#all/t11", "company": "Acme", "role": "Senior QA"}

    assert sync.select_issue(meta_email, issues) is None
    assert sync.select_issue(tied_acme_email, issues) is None


def test_issue_has_message_distinguishes_multiple_emails_in_same_thread_same_day():
    email_2 = {
        "id": "msg-2",
        "thread_id": "thread-1",
        "subject": "Re: QA Engineer at Acme",
        "date": datetime(2026, 11, 28, 14, 0, tzinfo=timezone.utc),
        "gmail_url": "https://mail.google.com/mail/u/0/#all/thread-1",
    }
    recorded_msg_1 = [{
        "body": sync.make_adf([
            [sync.text_node("Subject: Re: QA Engineer at Acme")],
            [sync.text_node("Received: 28 Nov 2026 09:00 UTC")],
            [sync.text_node("Open", email_2["gmail_url"])],
            [sync.text_node("Gmail message ID: msg-1")],
        ])
    }]
    legacy_comment = [{
        "body": sync.make_adf([
            [sync.text_node("Subject: Re: QA Engineer at Acme")],
            [sync.text_node("Received: 28 Nov 2026 09:00 UTC")],
            [sync.text_node("Open", email_2["gmail_url"])],
        ])
    }]

    assert not sync.issue_has_message({}, recorded_msg_1, email_2)
    assert sync.issue_has_message({}, legacy_comment, email_2)
    assert sync.issue_has_message({}, recorded_msg_1, {**email_2, "id": "msg-1"})


def test_gmail_link_searches_by_message_id_header():
    assert sync.gmail_link("<a+b/c=@mail.example.com>", "t1") == (
        "https://mail.google.com/mail/u/0/#search/rfc822msgid%3Aa%2Bb%2Fc%3D%40mail.example.com"
    )
    assert sync.gmail_link("", "t1") == "https://mail.google.com/mail/u/0/#all/t1"
    assert sync.gmail_link("", "") == ""


def test_thread_matching_works_for_old_links_and_new_markers():
    def raw(message_id: str) -> dict:
        return {
            "id": message_id,
            "threadId": "thr-77",
            "labelIds": ["INBOX"],
            "payload": {
                "headers": [
                    {"name": "Subject", "value": "Your application"},
                    {"name": "From", "value": "Acme <jobs@acme.com>"},
                    {"name": "Message-ID", "value": f"<{message_id}@acme.com>"},
                ],
                "mimeType": "text/plain",
                "body": {"data": _b64("Thank you for applying to Acme.")},
            },
        }

    def card(key: str, *line: dict) -> dict:
        return {
            "key": key,
            "fields": {"summary": f"Acme — Role {key}", "description": sync.make_adf([list(line)]), "comment": {"comments": []}},
        }

    first = sync.email_match_data(raw("msg-a"))
    reply = {**sync.email_match_data(raw("msg-b")), "company": "Acme", "role": ""}
    assert "rfc822msgid" in first["gmail_url"]

    unrelated = card("JA-2", sync.text_node("Gmail message ID: other (thread thr-770)"))
    old_card = card("JA-1", sync.text_node("Open email in Gmail", "https://mail.google.com/mail/u/0/#all/thr-77"))
    new_card = card("JA-3", sync.text_node(sync.message_marker(first)))

    assert sync.select_issue(reply, [unrelated, old_card])["key"] == "JA-1"
    assert sync.select_issue(reply, [unrelated, new_card])["key"] == "JA-3"
    comment = [{"body": sync.make_adf([[sync.text_node(sync.message_marker(first))]])}]
    assert sync.issue_has_message({}, comment, first)
    assert not sync.issue_has_message({}, comment, reply)


def test_can_transition_status_prevents_backward_downgrade():
    assert sync.can_transition_status("Applied / Waiting", "Screening")
    assert sync.can_transition_status("Interview", "Assessment")
    assert sync.can_transition_status("Assessment", "Interview")
    assert sync.can_transition_status("Offer", "Rejected")
    assert not sync.can_transition_status("Interview", "Applied / Waiting")
    assert not sync.can_transition_status("Offer", "Screening")
    assert not sync.can_transition_status("Rejected", "Applied / Waiting")


def test_update_one_email_reports_status_change_on_new_card_and_blocks_downgrade(monkeypatch):
    recorded_comments: list[bool] = []
    transitions: list[str] = []
    uploads: list[str] = []

    monkeypatch.setattr(sync, "create_issue", lambda base, auth, project, email, event, review_reason="": {
        "key": "JA-99",
        "fields": {"summary": "Acme — QA Engineer", "description": {}, "status": {"name": ""}, "attachment": [], "statuscategorychangedate": ""},
    })
    monkeypatch.setattr(sync, "transition_issue", lambda base, auth, key, target: transitions.append(target) or True)
    monkeypatch.setattr(sync, "get_issue_comments", lambda base, auth, key: [])
    monkeypatch.setattr(sync, "add_comment", lambda base, auth, key, email, event, status_changed: recorded_comments.append(status_changed))
    monkeypatch.setattr(sync, "build_pdf", lambda email, event: b"%PDF-1.4")
    monkeypatch.setattr(sync, "upload_pdf", lambda base, auth, key, filename, data: uploads.append(filename))

    issues: list[dict] = []
    counts = {"created": 0, "status_updated": 0, "commented": 0, "pdf_attached": 0, "already_recorded": 0, "needs_review": 0, "ignored": 0}
    new_email = {
        "id": "msg-100",
        "thread_id": "thr-100",
        "subject": "Application received for QA Engineer at Acme",
        "sender": "jobs@acme.com",
        "recipient": "me@example.com",
        "date": datetime(2026, 11, 28, 10, 0, tzinfo=timezone.utc),
        "body": "Thank you for applying to QA Engineer at Acme.",
        "event": sync.EmailEvent("Applied / Waiting", "Application received", "Received."),
        "gmail_url": "https://mail.google.com/mail/u/0/#all/thr-100",
        "company": "Acme",
        "role": "QA Engineer",
    }
    sync.update_one_email("https://pegasovich.atlassian.net", {}, "JA", new_email, issues, counts)

    assert recorded_comments == [True]
    assert transitions == ["Applied / Waiting"]
    assert uploads == ["gmail-thr-100-msg-100-evidence.pdf"]
    assert issues[0]["fields"]["attachment"] == [{"filename": "gmail-thr-100-msg-100-evidence.pdf"}]

    # Simulate an existing Interview issue receiving a late Applied / Waiting email
    issues[0]["fields"]["status"] = {"name": "Interview"}
    issues[0]["fields"]["statuscategorychangedate"] = ""
    late_receipt = {**new_email, "id": "msg-101", "date": datetime(2026, 11, 28, 12, 0, tzinfo=timezone.utc)}
    sync.update_one_email("https://pegasovich.atlassian.net", {}, "JA", late_receipt, issues, counts)

    assert transitions == ["Applied / Waiting"]
    assert recorded_comments == [True, False]


def _make_http_error(url: str, code: int, body: bytes = b"{}", headers: dict[str, str] | None = None) -> urllib.error.HTTPError:
    msg = email.message.Message()
    for k, v in (headers or {}).items():
        msg[k] = v
    err = urllib.error.HTTPError(url, code, "ERR", msg, io.BytesIO(body))
    if headers is None:
        err.headers = None  # type: ignore[assignment]
    return err


def test_http_request_retries_429_and_rate_limit_403_and_sanitizes_errors(monkeypatch):
    sleeps: list[float] = []
    monkeypatch.setattr(sync.time, "sleep", lambda s: sleeps.append(s))

    class FakeResp:
        status = 200
        headers = {"Content-Type": "application/json"}

        def read(self):
            return b'{"ok": true}'

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    rate_limit_403 = json.dumps({"error": {"errors": [{"reason": "rateLimitExceeded", "message": "Secret detail"}]}}).encode()
    attempts = [
        _make_http_error("https://gmail.googleapis.com/gmail/v1/users/me/messages", 429, b'{"error": {"message": "Private"}}', {"Retry-After": "3"}),
        _make_http_error("https://gmail.googleapis.com/gmail/v1/users/me/messages", 403, rate_limit_403, {}),
        FakeResp(),
    ]

    monkeypatch.setattr(sync.urllib.request, "urlopen", lambda req, timeout=40: attempts.pop(0) if isinstance(attempts[0], FakeResp) else (_ for _ in ()).throw(attempts.pop(0)))
    status, payload, hdrs = sync.http_request("https://gmail.googleapis.com/gmail/v1/users/me/messages")
    assert status == 200
    assert payload == b'{"ok": true}'
    assert hdrs["Content-Type"] == "application/json"
    assert sleeps == [3, 4]

    # Non-retryable 403 with headers=None should raise SafeRequestError without exposing body
    perm_403 = json.dumps({"error": {"status": "PERMISSION_DENIED", "message": "Secret subject XYZ"}}).encode()
    monkeypatch.setattr(
        sync.urllib.request,
        "urlopen",
        lambda req, timeout=40: (_ for _ in ()).throw(_make_http_error("https://gmail.googleapis.com/gmail/v1/users/me/profile", 403, perm_403, None)),
    )
    with pytest.raises(sync.SafeRequestError) as exc_info:
        sync.http_request("https://gmail.googleapis.com/gmail/v1/users/me/profile")
    assert "Gmail profile validation failed with HTTP status 403 (reason: PERMISSION_DENIED)" in str(exc_info.value)
    assert "Secret subject XYZ" not in str(exc_info.value)


def test_http_request_retries_urlerror_and_json_request_handles_empty_and_invalid(monkeypatch):
    sleeps: list[float] = []
    monkeypatch.setattr(sync.time, "sleep", lambda s: sleeps.append(s))
    monkeypatch.setattr(
        sync.urllib.request,
        "urlopen",
        lambda req, timeout=40: (_ for _ in ()).throw(urllib.error.URLError("dns failure secret.internal")),
    )
    with pytest.raises(sync.SafeRequestError) as exc_info:
        sync.http_request("https://pegasovich.atlassian.net/rest/api/3/myself")
    assert str(exc_info.value) == "Jira account validation failed (URLError)"
    assert sleeps == [1, 2, 4]

    monkeypatch.setattr(sync, "http_request", lambda url, **kwargs: (204, b"", {}))
    assert sync.json_request("https://pegasovich.atlassian.net/rest/api/3/issue/JA-1/transitions", method="POST", body={"transition": {"id": "5"}}) == {}

    monkeypatch.setattr(sync, "http_request", lambda url, **kwargs: (200, b"{not-json", {}))
    with pytest.raises(sync.SafeRequestError, match="invalid JSON"):
        sync.json_request("https://pegasovich.atlassian.net/rest/api/3/myself")

    monkeypatch.setattr(sync, "http_request", lambda url, **kwargs: (500, b"{}", {}))
    with pytest.raises(sync.SafeRequestError, match="status 500"):
        sync.json_request("https://pegasovich.atlassian.net/rest/api/3/myself")


def test_get_google_access_token_and_list_gmail_messages(monkeypatch):
    monkeypatch.delenv("GMAIL_CLIENT_ID", raising=False)
    with pytest.raises(RuntimeError, match="GMAIL_CLIENT_ID"):
        sync.required_env("GMAIL_CLIENT_ID")

    monkeypatch.setenv("GMAIL_CLIENT_ID", "cid")
    monkeypatch.setenv("GMAIL_CLIENT_SECRET", "csec")
    monkeypatch.setenv("GMAIL_REFRESH_TOKEN", "rtok")

    monkeypatch.setattr(sync, "http_request", lambda url, **kwargs: (200, b'{"access_token": "tok-123"}', {}))
    assert sync.get_google_access_token() == "tok-123"

    monkeypatch.setattr(sync, "http_request", lambda url, **kwargs: (200, b"{}", {}))
    with pytest.raises(sync.SafeRequestError, match="no access token"):
        sync.get_google_access_token()

    monkeypatch.setattr(sync, "http_request", lambda url, **kwargs: (200, b"bad-json", {}))
    with pytest.raises(sync.SafeRequestError, match="no access token"):
        sync.get_google_access_token()

    pages = [
        {"messages": [{"id": "m1"}], "nextPageToken": "p2"},
        {"messages": [{"id": "m2"}]},
    ]
    monkeypatch.setattr(sync, "gmail_get", lambda path, token, query=None: pages.pop(0))
    assert sync.list_gmail_messages("tok", "after:2026/11/01") == [{"id": "m1"}, {"id": "m2"}]

    monkeypatch.setattr(
        sync,
        "gmail_get",
        lambda path, token, query=None: {"messages": [{"id": f"m{i}"} for i in range(5000)], "nextPageToken": "more"},
    )
    with pytest.raises(RuntimeError, match="5,000"):
        sync.list_gmail_messages("tok", "after:2026/11/01")


def test_email_body_text_html_parser_attachments_and_snippet_fallback():
    html_doc = (
        "<html><head><style>.hide{display:none}</style><script>alert(1)</script></head>"
        "<body><div><a name='top'>Header</a></div>"
        "<p>We received your application for <b>QA Engineer</b>.</p>"
        "<p>Visit <a href='https://acme.example/jobs/1'>our portal</a> or "
        "<a href='https://acme.example/status'>https://acme.example/status</a> "
        "or <a href='mailto:hr@acme.example'>email us</a>.</p></body></html>"
    )
    msg_html = {
        "payload": {
            "mimeType": "multipart/mixed",
            "parts": [
                {
                    "mimeType": "multipart/alternative",
                    "parts": [
                        {"mimeType": "text/html", "body": {"data": _b64(html_doc)}},
                    ],
                },
                {"mimeType": "text/plain", "filename": "attached_cv.txt", "body": {"data": _b64("Should be ignored")}},
            ],
        }
    }
    body = sync.email_body_text(msg_html)
    assert "alert(1)" not in body
    assert "display:none" not in body
    assert "Should be ignored" not in body
    assert "our portal (https://acme.example/jobs/1)" in body
    assert "https://acme.example/status (https://acme.example/status)" not in body
    assert "mailto:hr@acme.example" not in body

    msg_plain = {
        "payload": {
            "mimeType": "multipart/alternative",
            "parts": [
                {"mimeType": "text/plain", "body": {"data": _b64("Plain   text\t\tbody &amp; update")}},
                {"mimeType": "text/html", "body": {"data": _b64("<p>HTML version</p>")}},
            ],
        }
    }
    assert sync.email_body_text(msg_plain) == "Plain text body & update"

    msg_snippet = {"snippet": "Fallback snippet &amp; summary", "payload": {}}
    assert sync.email_body_text(msg_snippet) == "Fallback snippet & summary"


def test_parse_date_handles_internal_date_rfc2822_and_fallback():
    dt_internal = sync.parse_date({"internalDate": str(int(datetime(2026, 11, 20, 15, 30, tzinfo=timezone.utc).timestamp() * 1000))})
    assert dt_internal == datetime(2026, 11, 20, 15, 30, tzinfo=timezone.utc)

    dt_header = sync.parse_date({"payload": {"headers": [{"name": "Date", "value": "Fri, 20 Nov 2026 16:45:00 +0100"}]}})
    assert dt_header == datetime(2026, 11, 20, 15, 45, tzinfo=timezone.utc)

    dt_naive = sync.parse_date({"payload": {"headers": [{"name": "Date", "value": "Fri, 20 Nov 2026 16:45:00"}]}})
    assert dt_naive == datetime(2026, 11, 20, 16, 45, tzinfo=timezone.utc)

    dt_fallback = sync.parse_date({"internalDate": "bad", "payload": {"headers": [{"name": "Date", "value": "not-a-date"}]}})
    assert dt_fallback.tzinfo == timezone.utc


def test_classify_email_handles_moving_forward_and_all_stages():
    moving = sync.classify_email(
        "Update on your application",
        "Thank you for applying. We have decided to move forward with other candidates.",
    )
    assert moving is not None and moving.target_status == "Rejected"

    moving2 = sync.classify_email(
        "Update",
        "We are moving forward with another candidate at this stage.",
    )
    assert moving2 is not None and moving2.target_status == "Rejected"

    offer = sync.classify_email("Great news", "We are pleased to offer you the QA Engineer position.")
    assert offer is not None and offer.target_status == "Offer"

    assessment = sync.classify_email("Next step", "Please complete the take-home assignment within 5 days.")
    assert assessment is not None and assessment.target_status == "Assessment"

    screening = sync.classify_email("Let's chat", "Can we schedule an initial call this week?")
    assert screening is not None and screening.target_status == "Screening"


def test_find_company_and_find_role_avoid_false_captures():
    issues = [
        {"key": "JA-1", "fields": {"summary": "Wise — QA Engineer"}},
        {"key": "JA-2", "fields": {"summary": "Employer to verify — Application update (28 Nov 2026)"}},
    ]

    # Lowercase "wise" in prose must not hijack an email from Acme
    assert sync.find_company(
        "Application update\nThat would be a wise decision. Speak with John Smith tomorrow.",
        "careers@acme.com",
        issues,
    ) == "Acme"

    # Signature and subject extraction work cleanly
    assert sync.find_company("Thank you!\nBest,\nTalent Acquisition Team NovaSoft", "noreply@greenhouse-mail.io", []) == "NovaSoft"
    assert sync.find_company("Interview at CloudScale\nCall with Your recruiter via Zoom.", "noreply@ashbyhq.com", []) == "CloudScale"

    # Role extraction strips trailing company and ignores placeholders
    assert sync.find_role("Your application for Senior SDET at CloudScale", "") == "Senior SDET"
    assert sync.find_role("Update", "Thank you for applying for the position of QA Automation Lead at NovaSoft.") == "QA Automation Lead"
    assert sync.find_role("Update", "Interested in the role.") == ""


def test_application_ack_uses_hr_team_signature_and_ignores_body_prose():
    body = (
        "Hello!\n\n"
        "Thank you for your interest in our company and for submitting your application.\n"
        "We have successfully received your information and added it to our database.\n"
        "Our recruitment team will carefully review your profile. If your experience matches "
        "our current or upcoming opportunities, we will contact you.\n"
        "Thank you for taking the time to apply and for your interest in joining our team.\n\n"
        "Best regards,\nHR Team Ixilix"
    )
    message = {
        "id": "ixilix-ack-1",
        "threadId": "ixilix-thread-1",
        # Gmail can categorize a genuine PeopleForce acknowledgement as a
        # promotion even when it also appears in the Inbox.
        "labelIds": ["INBOX", "CATEGORY_PROMOTIONS"],
        "payload": {
            "headers": [
                {"name": "Subject", "value": "Thank you for your application"},
                {"name": "From", "value": "IXILIX <sender@peopleforce.io>"},
            ],
            "mimeType": "text/plain",
            "body": {"data": _b64(body)},
        },
    }

    parsed = sync.email_match_data(message)

    assert parsed["event"] is not None
    assert parsed["event"].target_status == "Applied / Waiting"
    assert parsed["company"] == "Ixilix"
    assert parsed["role"] == ""

    existing_issue = [{"fields": {"summary": "Acme — QA Engineer"}}]
    body_with_incidental_company = body.replace(
        "Best regards,", "Our current vendor is Acme.\n\nBest regards,"
    )
    assert sync.find_company(
        f"Thank you for your application\n{body_with_incidental_company}",
        "sender@peopleforce.io",
        existing_issue,
    ) == "Ixilix"

    # The same acknowledgement without an employer signature must stay
    # unassigned instead of turning generic review prose into a company.
    unsigned_body = body.removesuffix("Best regards,\nHR Team Ixilix")
    assert sync.find_company(
        f"Thank you for your application\n{unsigned_body}",
        "sender@peopleforce.io",
        [],
    ) == ""


def test_dou_application_receipt_survives_dou_list_metadata_and_extracts_role():
    query = sync.dou_date_query(datetime(2026, 11, 1, tzinfo=timezone.utc))
    assert query.startswith("after:2026/11/01 -in:sent ")
    assert "from:dou.ua" in query
    assert '"your application"' in query

    body = (
        "Dear Oleg Kryvokobylskyi,\n\n"
        "Thank you for applying to the Middle / Senior Manual QA Engineer position at Aimprosoft.\n\n"
        "We would like to inform you that we received your application.\n"
        "If you are among qualified candidates, you will receive an email from one of our recruiters.\n\n"
        "Sincerely,\nAimprosoft Recruiting Team"
    )
    message = {
        "id": "dou-aimprosoft-ack-1",
        "threadId": "dou-aimprosoft-thread-1",
        "labelIds": ["INBOX", "CATEGORY_PROMOTIONS"],
        "payload": {
            "headers": [
                {"name": "From", "value": "DOU <no-reply@dou.ua>"},
                {"name": "Subject", "value": "Your application to Aimprosoft"},
                {"name": "List-Id", "value": "<jobs.dou.ua>"},
            ],
            "mimeType": "text/plain",
            "body": {"data": _b64(body)},
        },
    }

    data = sync.email_match_data(message)

    assert data["dou_kind"] == "application_receipt"
    assert data["event"] is not None
    assert data["event"].target_status == "Applied / Waiting"
    assert data["company"] == "Aimprosoft"
    assert data["role"] == "Middle / Senior Manual QA Engineer"


def test_dou_daily_digest_is_not_trusted_as_application_receipt():
    message = {
        "id": "dou-daily-1",
        "threadId": "dou-daily-thread-1",
        "labelIds": ["INBOX", "CATEGORY_PROMOTIONS"],
        "payload": {
            "headers": [
                {"name": "From", "value": "DOU <no-reply@dou.ua>"},
                {"name": "Subject", "value": "DOU Daily: нові вакансії для QA"},
                {"name": "List-Id", "value": "<daily.dou.ua>"},
            ],
            "mimeType": "text/plain",
            "body": {"data": _b64("Нова добірка вакансій та новини спільноти DOU.")},
        },
    }

    data = sync.email_match_data(message)

    assert data["dou_kind"] == ""
    assert data["event"] is None


def test_select_issue_handles_exact_ids_and_role_disambiguation():
    issues = [
        {
            "key": "JA-1",
            "fields": {
                "summary": "Acme — Senior QA Automation Engineer",
                "description": sync.make_adf([[sync.text_node("Gmail message ID: msg-exact")]]),
                "comment": {"comments": []},
            },
        },
        {
            "key": "JA-2",
            "fields": {
                "summary": "Acme — Manual QA Tester",
                "description": {},
                "comment": {"comments": []},
            },
        },
        {
            "key": "JA-3",
            "fields": {
                "summary": "SoloCorp — SDET",
                "description": {},
                "comment": {"comments": []},
            },
        },
    ]

    match_1 = sync.select_issue({"id": "msg-exact", "gmail_url": "", "company": "", "role": ""}, issues)
    match_2 = sync.select_issue({"id": "msg-new", "gmail_url": "", "company": "Acme", "role": "Manual QA Tester"}, issues)
    match_3 = sync.select_issue({"id": "msg-new2", "gmail_url": "", "company": "SoloCorp", "role": ""}, issues)
    assert match_1 is not None and match_1["key"] == "JA-1"
    assert match_2 is not None and match_2["key"] == "JA-2"
    assert match_3 is not None and match_3["key"] == "JA-3"


def test_build_pdf_with_mocked_reportlab_and_missing_deps(monkeypatch, tmp_path):
    sample_email = {
        "id": "msg-pdf-1",
        "thread_id": "thr-pdf-1",
        "subject": "Interview <Invitation> & Details",
        "sender": "hr@acme.com",
        "recipient": "me@example.com",
        "date": datetime(2026, 11, 28, 10, 0, tzinfo=timezone.utc),
        "body": "Paragraph 1\x00\x0b\n\n" + ("A" * 26000),
        "gmail_url": "https://mail.google.com/mail/u/0/#all/thr-pdf-1?a=1&b=2",
        "company": "Acme",
        "role": "SDET",
    }
    event = sync.EmailEvent("Interview", "Interview invitation", "Invited.")

    # Missing reportlab raises clean RuntimeError
    orig_import = __import__

    def fail_reportlab(name, *args, **kwargs):
        if name.startswith("reportlab"):
            raise ImportError("no reportlab")
        return orig_import(name, *args, **kwargs)

    monkeypatch.setattr("builtins.__import__", fail_reportlab)
    with pytest.raises(RuntimeError, match="PDF dependency missing"):
        sync.build_pdf(sample_email, event)
    monkeypatch.setattr("builtins.__import__", orig_import)

    # Install lightweight fake reportlab package in sys.modules
    rendered_paragraphs: list[str] = []
    registered_fonts: set[str] = set()

    rl_mod: Any = types.ModuleType("reportlab")
    lib_mod: Any = types.ModuleType("reportlab.lib")
    colors_mod: Any = types.ModuleType("reportlab.lib.colors")
    colors_mod.HexColor = lambda value: value
    enums_mod: Any = types.ModuleType("reportlab.lib.enums")
    enums_mod.TA_LEFT = 0
    pagesizes_mod: Any = types.ModuleType("reportlab.lib.pagesizes")
    pagesizes_mod.A4 = (595, 842)
    styles_mod: Any = types.ModuleType("reportlab.lib.styles")
    styles_mod.ParagraphStyle = lambda name, **kwargs: {"name": name, **kwargs}
    styles_mod.getSampleStyleSheet = lambda: {"Title": {}, "BodyText": {}}
    units_mod: Any = types.ModuleType("reportlab.lib.units")
    units_mod.mm = 2.83
    pdfbase_mod: Any = types.ModuleType("reportlab.pdfbase")
    pdfmetrics_mod: Any = types.ModuleType("reportlab.pdfbase.pdfmetrics")
    pdfmetrics_mod.getRegisteredFontNames = lambda: list(registered_fonts)
    pdfmetrics_mod.registerFont = lambda font: registered_fonts.add(font[0])
    ttfonts_mod: Any = types.ModuleType("reportlab.pdfbase.ttfonts")
    ttfonts_mod.TTFont = lambda name, path: (name, path)
    platypus_mod: Any = types.ModuleType("reportlab.platypus")

    class FakeParagraph:
        def __init__(self, text, style=None):
            rendered_paragraphs.append(text)

    class FakeTable:
        def __init__(self, rows, **kwargs):
            self.rows = rows

        def setStyle(self, style):
            pass

    class FakeDoc:
        def __init__(self, buf, **kwargs):
            self.buf = buf

        def build(self, story):
            self.buf.write(b"%PDF-1.4\n%fake")

    platypus_mod.Paragraph = FakeParagraph
    platypus_mod.SimpleDocTemplate = FakeDoc
    platypus_mod.Spacer = lambda w, h: None
    platypus_mod.Table = FakeTable
    platypus_mod.TableStyle = lambda cmds: cmds

    for mod_name, mod_obj in {
        "reportlab": rl_mod,
        "reportlab.lib": lib_mod,
        "reportlab.lib.colors": colors_mod,
        "reportlab.lib.enums": enums_mod,
        "reportlab.lib.pagesizes": pagesizes_mod,
        "reportlab.lib.styles": styles_mod,
        "reportlab.lib.units": units_mod,
        "reportlab.pdfbase": pdfbase_mod,
        "reportlab.pdfbase.pdfmetrics": pdfmetrics_mod,
        "reportlab.pdfbase.ttfonts": ttfonts_mod,
        "reportlab.platypus": platypus_mod,
    }.items():
        monkeypatch.setitem(sys.modules, mod_name, mod_obj)

    # No font file found -> RuntimeError
    monkeypatch.setattr(sync.Path, "is_file", lambda self: False)
    with pytest.raises(RuntimeError, match="No Unicode font"):
        sync.build_pdf(sample_email, event)

    # Font file found -> generates PDF with single-escaped URL and truncated body
    monkeypatch.setattr(sync.Path, "is_file", lambda self: True)
    pdf_bytes = sync.build_pdf(sample_email, event)
    assert pdf_bytes.startswith(b"%PDF-1.4")
    assert "EmailEvidence" in registered_fonts
    assert any('href="https://mail.google.com/mail/u/0/#all/thr-pdf-1?a=1&amp;b=2"' in p for p in rendered_paragraphs)
    assert not any("&amp;amp;" in p for p in rendered_paragraphs)
    assert any("[... truncated for PDF size ...]" in p for p in rendered_paragraphs)
    assert any("Interview &lt;Invitation&gt; &amp; Details" in p for p in rendered_paragraphs)


def test_jira_operations_and_state_cursor_and_main_orchestration(monkeypatch, tmp_path, capsys):
    # fetch_jira_issues pagination + validation
    with pytest.raises(RuntimeError, match="JIRA_PROJECT_KEY"):
        sync.fetch_jira_issues("https://pegasovich.atlassian.net", {}, "bad project!")

    search_pages = [
        {"issues": [{"key": "JA-1"}], "nextPageToken": "tok2"},
        {"issues": [{"key": "JA-2"}]},
    ]
    monkeypatch.setattr(sync, "jira_json", lambda base, auth, path, method="GET", body=None: search_pages.pop(0))
    assert [i["key"] for i in sync.fetch_jira_issues("https://pegasovich.atlassian.net", {}, "JA")] == ["JA-1", "JA-2"]

    # transition_issue
    calls: list[tuple[str, str, Any]] = []

    def fake_jira_json(base, auth, path, method="GET", body=None):
        calls.append((method, path, body))
        if path.endswith("/transitions") and method == "GET":
            return {"transitions": [{"id": "31", "to": {"name": "Interview"}}]}
        if path == "issue" and method == "POST":
            return {"key": "JA-55"}
        if path.endswith("/comment"):
            return {"comments": []}
        return {}

    monkeypatch.setattr(sync, "jira_json", fake_jira_json)
    assert sync.transition_issue("https://pegasovich.atlassian.net", {}, "JA-1", "Interview") is True
    assert sync.transition_issue("https://pegasovich.atlassian.net", {}, "JA-1", "Missing") is False

    # upload_pdf
    uploaded: list[tuple[str, bytes]] = []

    def fake_upload_http(url, method="GET", headers=None, data=None):
        uploaded.append(((headers or {})["Content-Type"], data or b""))
        return 200, b"{}", {}

    monkeypatch.setattr(sync, "http_request", fake_upload_http)
    sync.upload_pdf("https://pegasovich.atlassian.net", {"Authorization": "Basic x"}, "JA-1", 'weird"name.pdf', b"%PDF")
    assert "multipart/form-data; boundary=" in uploaded[0][0]
    assert b'filename="weird_name.pdf"' in uploaded[0][1]

    # create_issue with review_reason
    email_sample = {
        "id": "m55",
        "thread_id": "t55",
        "subject": "Application update",
        "sender": "noreply@greenhouse-mail.io",
        "recipient": "me@example.com",
        "date": datetime(2026, 11, 28, 10, 0, tzinfo=timezone.utc),
        "body": "Thank you for applying.",
        "event": sync.EmailEvent("Applied / Waiting", "Application received", "Confirmed."),
        "gmail_url": "https://mail.google.com/mail/u/0/#all/t55",
        "company": "",
        "role": "",
    }
    created = sync.create_issue("https://pegasovich.atlassian.net", {}, "JA", email_sample, email_sample["event"], "Employer unknown")
    assert created["key"] == "JA-55"
    assert "Employer to verify" in created["fields"]["summary"]

    # Cursor save & restore
    cursor_file = tmp_path / "state.json"
    monkeypatch.setenv("GMAIL_STATE_PATH", str(cursor_file))
    monkeypatch.delenv("GMAIL_FORCE_LOOKBACK_DAYS", raising=False)
    now = datetime(2026, 11, 28, 12, 0, tzinfo=timezone.utc)
    sync.save_cursor(now)
    assert sync.find_search_start(now) == datetime(2026, 11, 27, 12, 0, tzinfo=timezone.utc)

    cursor_file.write_text("{broken", encoding="utf-8")
    monkeypatch.setenv("GMAIL_FORCE_LOOKBACK_DAYS", "7")
    assert sync.find_search_start(now) == datetime(2026, 11, 21, 12, 0, tzinfo=timezone.utc)

    # Full main() orchestration
    summary_file = tmp_path / "summary.md"
    monkeypatch.setenv("GMAIL_FORCE_LOOKBACK_DAYS", "")
    monkeypatch.setenv("GMAIL_INITIAL_LOOKBACK_DAYS", "30")
    monkeypatch.setenv("GMAIL_CLIENT_ID", "cid")
    monkeypatch.setenv("GMAIL_CLIENT_SECRET", "csec")
    monkeypatch.setenv("GMAIL_REFRESH_TOKEN", "rtok")
    monkeypatch.setenv("JIRA_EMAIL", "me@example.com")
    monkeypatch.setenv("JIRA_API_TOKEN", "secret-jira-token")
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary_file))

    monkeypatch.setattr(sync, "get_google_access_token", lambda: "gmail-access-tok")
    monkeypatch.setattr(sync, "list_gmail_messages", lambda tok, q: [{"id": "m-main-1"}, {"id": "m-ignore"}])

    def fake_gmail_get(path, tok, query=None):
        if path == "profile":
            return {"emailAddress": "private@example.com"}
        if path == "messages/m-main-1":
            return {
                "id": "m-main-1",
                "threadId": "thr-main-1",
                "internalDate": str(int(datetime(2026, 11, 28, 9, 0, tzinfo=timezone.utc).timestamp() * 1000)),
                "payload": {
                    "headers": [
                        {"name": "Subject", "value": "Interview invitation at Acme"},
                        {"name": "From", "value": "jobs@acme.com"},
                        {"name": "To", "value": "me@example.com"},
                    ],
                    "mimeType": "text/plain",
                    "body": {"data": _b64("We would like to invite you to an interview for QA Engineer at Acme.")},
                },
            }
        return {
            "id": "m-ignore",
            "threadId": "thr-ignore",
            "payload": {"headers": [{"name": "Subject", "value": "Newsletter"}], "mimeType": "text/plain", "body": {"data": _b64("Hello")}},
        }

    monkeypatch.setattr(sync, "gmail_get", fake_gmail_get)
    monkeypatch.setattr(sync, "fetch_jira_issues", lambda base, auth, project: [
        {"key": "JA-77", "fields": {"summary": "Acme — QA Engineer", "description": {}, "status": {"name": "Applied / Waiting"}, "attachment": [], "comment": {"comments": []}, "statuscategorychangedate": "2026-11-27T10:00:00Z"}}
    ])
    monkeypatch.setattr(sync, "get_issue_comments", lambda base, auth, key: [])
    monkeypatch.setattr(sync, "build_pdf", lambda email, event: b"%PDF-1.4")
    monkeypatch.setattr(sync, "upload_pdf", lambda base, auth, key, filename, data: None)
    monkeypatch.setattr(sync, "jira_json", fake_jira_json)

    exit_code = sync.main()
    out = capsys.readouterr().out
    summary_text = summary_file.read_text(encoding="utf-8")

    assert exit_code == 0
    assert "Candidate email messages scanned: 2" in out
    assert "Recognized employer updates: 1" in out
    assert "Jira statuses updated: 1" in out
    assert "Jira comments added: 1" in out
    assert "PDF proofs attached: 1" in out
    assert "## Gmail → Jira sync" in summary_text
    assert "secret-jira-token" not in out + summary_text
    assert "private@example.com" not in out + summary_text
    assert "Interview invitation at Acme" not in out + summary_text
    assert Path(cursor_file).is_file()


def test_update_one_email_edge_cases_and_cli_and_error_branches(monkeypatch, capsys):
    # safe_error_reason string error & invalid utf-8
    assert sync.safe_error_reason(b'{"error": "invalid_grant"}') == "invalid_grant"
    assert sync.safe_error_reason(b"\xff\xfe") == ""

    # add_comment & get_issue_comments
    posted: list[Any] = []
    monkeypatch.setattr(sync, "jira_json", lambda base, auth, path, method="GET", body=None: posted.append((path, method, body)) or {"comments": [{"id": "c1"}]})
    assert sync.get_issue_comments("https://pegasovich.atlassian.net", {}, "JA-1") == [{"id": "c1"}]
    email_obj = {
        "id": "m-edge",
        "thread_id": "t-edge",
        "subject": "Screening call",
        "sender": "hr@acme.com",
        "recipient": "me@example.com",
        "date": datetime(2026, 11, 28, 8, 0, tzinfo=timezone.utc),
        "body": "Initial call",
        "event": sync.EmailEvent("Screening", "Screening requested", "Screening."),
        "gmail_url": "https://mail.google.com/mail/u/0/#all/t-edge",
        "company": "Acme",
        "role": "SDET",
    }
    adf = sync.add_comment("https://pegasovich.atlassian.net", {}, "JA-1", email_obj, email_obj["event"], False)
    assert "Gmail message ID: m-edge" in sync.adf_to_text(adf)

    # create_issue missing key & upload_pdf non-200
    monkeypatch.setattr(sync, "jira_json", lambda base, auth, path, method="GET", body=None: {})
    with pytest.raises(sync.SafeRequestError, match="created issue key"):
        sync.create_issue("https://pegasovich.atlassian.net", {}, "JA", email_obj, email_obj["event"])

    monkeypatch.setattr(sync, "http_request", lambda url, **kwargs: (500, b"", {}))
    with pytest.raises(sync.SafeRequestError, match="attachment upload failed"):
        sync.upload_pdf("https://pegasovich.atlassian.net", {}, "JA-1", "a.pdf", b"%PDF")

    # update_one_email: ignored event, ambiguous multi-role needs_review, backfilled PDF on already_recorded, and date-guarded transition
    counts = {"created": 0, "status_updated": 0, "commented": 0, "pdf_attached": 0, "already_recorded": 0, "needs_review": 0, "ignored": 0}
    sync.update_one_email("https://pegasovich.atlassian.net", {}, "JA", {**email_obj, "event": None}, [], counts)
    assert counts["ignored"] == 1

    issues = [
        {"key": "JA-10", "fields": {"summary": "Acme — QA Lead", "description": {}, "status": {"name": "Applied / Waiting"}, "attachment": [], "comment": {"comments": []}, "statuscategorychangedate": "2026-11-29T00:00:00Z"}},
        {"key": "JA-11", "fields": {"summary": "Acme — Backend QA", "description": {}, "status": {"name": "Applied / Waiting"}, "attachment": [], "comment": {"comments": []}, "statuscategorychangedate": ""}},
    ]
    created_reasons: list[str] = []
    monkeypatch.setattr(sync, "create_issue", lambda base, auth, project, email, event, review_reason="": created_reasons.append(review_reason) or {"key": "JA-12", "fields": {"summary": "Acme — Application update", "description": {}, "status": {"name": ""}, "attachment": [], "comment": {"comments": []}, "statuscategorychangedate": ""}})
    monkeypatch.setattr(sync, "transition_issue", lambda base, auth, key, target: True)
    monkeypatch.setattr(sync, "get_issue_comments", lambda base, auth, key: [])
    monkeypatch.setattr(sync, "add_comment", lambda base, auth, key, email, event, status_changed: {})
    monkeypatch.setattr(sync, "build_pdf", lambda email, event: b"%PDF")
    monkeypatch.setattr(sync, "upload_pdf", lambda base, auth, key, fn, data: None)

    ambiguous_email = {**email_obj, "id": "m-ambig", "role": "", "body": "Initial call from Acme."}
    sync.update_one_email("https://pegasovich.atlassian.net", {}, "JA", ambiguous_email, issues, counts)
    assert counts["needs_review"] == 1
    assert "Several roles" in created_reasons[0]

    # Existing issue already has message recorded, but missing PDF -> attaches PDF and counts already_recorded
    monkeypatch.setattr(sync, "get_issue_comments", lambda base, auth, key: [{"body": sync.make_adf([[sync.text_node("Gmail message ID: m-recorded")]])}])
    existing_issue = {"key": "JA-10", "fields": {"summary": "Acme — QA Lead", "description": {}, "status": {"name": "Screening"}, "attachment": [], "comment": {"comments": []}, "statuscategorychangedate": "2026-11-29T00:00:00Z"}}
    sync.update_one_email("https://pegasovich.atlassian.net", {}, "JA", {**email_obj, "id": "m-recorded", "role": "QA Lead"}, [existing_issue], counts)
    assert counts["already_recorded"] == 1
    assert existing_issue["fields"]["attachment"][0]["filename"] == "gmail-t-edge-m-recorded-evidence.pdf"

    # Older email than statuscategorychangedate must not transition status
    transitions_called: list[str] = []
    monkeypatch.setattr(sync, "get_issue_comments", lambda base, auth, key: [])
    monkeypatch.setattr(sync, "transition_issue", lambda base, auth, key, target: transitions_called.append(target) or True)
    older_issue = {"key": "JA-20", "fields": {"summary": "Solo — QA Lead", "description": {}, "status": {"name": "Applied / Waiting"}, "attachment": [], "comment": {"comments": []}, "statuscategorychangedate": "2026-11-30T00:00:00Z"}}
    sync.update_one_email("https://pegasovich.atlassian.net", {}, "JA", {**email_obj, "id": "m-old", "company": "Solo", "role": "QA Lead", "body": "Initial call at Solo."}, [older_issue], counts)
    assert transitions_called == []

    # run_cli success & SafeRequestError
    monkeypatch.setattr(sync, "main", lambda: 0)
    assert sync.run_cli() == 0
    monkeypatch.setattr(sync, "main", lambda: (_ for _ in ()).throw(sync.SafeRequestError("Jira API request failed with HTTP status 401")))
    assert sync.run_cli() == 1
    assert "HTTP status 401" in capsys.readouterr().err


def test_redirect_handler_pagination_cap_and_quote_stripping(monkeypatch):
    handler = sync._SameHostHttpsRedirectHandler()
    req = sync.urllib.request.Request("https://pegasovich.atlassian.net/rest/api/3/myself", headers={"Authorization": "Basic abc"})

    with pytest.raises(sync.SafeRequestError, match="blocked unsafe redirect"):
        handler.redirect_request(req, None, 302, "Found", {}, "https://evil.example.com/steal")

    with pytest.raises(sync.SafeRequestError, match="blocked unsafe redirect"):
        handler.redirect_request(req, None, 302, "Found", {}, "http://pegasovich.atlassian.net/downgrade")

    same_host = handler.redirect_request(req, None, 307, "Temporary Redirect", {}, "https://pegasovich.atlassian.net/rest/api/3/myself?x=1")
    assert same_host is not None and same_host.full_url == "https://pegasovich.atlassian.net/rest/api/3/myself?x=1"

    # fetch_jira_issues pagination cap > 5000
    monkeypatch.setattr(sync, "jira_json", lambda base, auth, path, method="GET", body=None: {"issues": [{"key": f"JA-{i}"} for i in range(5000)], "nextPageToken": "next"})
    with pytest.raises(RuntimeError, match="5,000"):
        sync.fetch_jira_issues("https://pegasovich.atlassian.net", {}, "JA")

    # Quoted history must not override an interview reply above it, while PDF body stays intact
    reply_msg = {
        "id": "msg-reply-2",
        "threadId": "thr-reply-2",
        "payload": {
            "headers": [
                {"name": "Subject", "value": "Re: QA Engineer"},
                {"name": "From", "value": "recruiter@acme.com"},
            ],
            "mimeType": "text/plain",
            "body": {
                "data": _b64(
                    "Hi, we would like to invite you to an interview next week.\n\n"
                    "On Fri, Nov 27, 2026 at 10:00 AM, Acme wrote:\n"
                    "> Thank you for applying. We regret to inform you that we moved forward with another candidate."
                )
            },
        },
    }
    parsed = sync.email_match_data(reply_msg)
    assert parsed["event"] is not None
    assert parsed["event"].target_status == "Interview"
    assert "moved forward with another candidate" in parsed["body"]


def test_linkedin_inmail_messages_easy_apply_and_sponsored_filtering():
    assert sync.request_context("https://api.telegram.org/bot12345:SECRET_TOKEN/sendMessage") == "Telegram Bot API"
    assert "SECRET_TOKEN" not in sync.request_context("https://api.telegram.org/bot12345:SECRET_TOKEN/sendMessage")

    li_query = sync.linkedin_date_query(datetime(2026, 11, 20, tzinfo=timezone.utc))
    assert "-category:promotions" in li_query
    assert "-category:social" not in li_query
    assert "inmail-hit-reply@linkedin.com" in li_query

    inmail = {
        "id": "li-inmail-1",
        "threadId": "li-thr-1",
        "labelIds": ["INBOX", "CATEGORY_SOCIAL"],
        "payload": {
            "headers": [
                {"name": "Subject", "value": "Katherine C. sent you an InMail"},
                {"name": "From", "value": '"Katherine C. via LinkedIn" <inmail-hit-reply@linkedin.com>'},
                {"name": "List-Id", "value": "<linkedin-inmail.linkedin.com>"},
                {"name": "Precedence", "value": "list"},
            ],
            "mimeType": "text/plain",
            "body": {"data": _b64("Senior SDET | Build Quality Platform @ Pleased\nHi Oleg, would love to connect.")},
        },
    }
    parsed_inmail = sync.email_match_data(inmail)
    assert parsed_inmail["event"] is not None
    assert parsed_inmail["event"].target_status == "Screening"
    assert parsed_inmail["event"].event_name == "LinkedIn InMail"
    assert parsed_inmail["is_linkedin_message"] is True
    assert parsed_inmail["recruiter"] == "Katherine C."
    assert parsed_inmail["company"] == "Pleased"
    assert parsed_inmail["role"] == "Senior SDET | Build Quality Platform"

    sponsored = {
        "id": "li-ad-1",
        "threadId": "li-thr-ad",
        "labelIds": ["INBOX", "CATEGORY_SOCIAL"],
        "payload": {
            "headers": [
                {"name": "Subject", "value": "Maria Clark sent you an InMail"},
                {"name": "From", "value": '"Maria Clark via LinkedIn" <inmail-hit-reply@linkedin.com>'},
            ],
            "mimeType": "text/plain",
            "body": {"data": _b64("Sponsored · Earn $1K+ USD weekly: Side gig with flexible hours")},
        },
    }
    assert sync.email_match_data(sponsored)["event"] is None

    sent_reply = {
        "id": "li-reply-1",
        "threadId": "li-thr-1",
        "labelIds": ["SENT"],
        "payload": {
            "headers": [
                {"name": "Subject", "value": "Re: Katherine C. sent you an InMail"},
                {"name": "From", "value": "pegasovich@gmail.com"},
                {"name": "To", "value": '"Katherine C." <inmail-hit-reply@linkedin.com>'},
            ],
            "mimeType": "text/plain",
            "body": {"data": _b64("Hi Katherine, happy to chat this week.")},
        },
    }
    parsed_reply = sync.email_match_data(sent_reply)
    assert parsed_reply["event"] is not None
    assert parsed_reply["event"].event_name == "LinkedIn reply sent"
    assert parsed_reply["is_linkedin_message"] is True

    easy_apply = {
        "id": "li-apply-1",
        "threadId": "li-thr-apply",
        "labelIds": ["INBOX", "CATEGORY_UPDATES"],
        "payload": {
            "headers": [
                {"name": "Subject", "value": "Oleg, your application was sent to EuroTech"},
                {"name": "From", "value": "LinkedIn <jobs-noreply@linkedin.com>"},
            ],
            "mimeType": "text/plain",
            "body": {"data": _b64("Your application was sent to EuroTech\nSenior QA Automation Engineer\nEuroTech")},
        },
    }
    parsed_apply = sync.email_match_data(easy_apply)
    assert parsed_apply["event"] is not None
    assert parsed_apply["event"].target_status == "Applied / Waiting"
    assert parsed_apply["company"] == "EuroTech"
    assert parsed_apply["role"] == "Senior QA Automation Engineer"
    assert parsed_apply["is_linkedin_message"] is False


def test_linkedin_message_creates_jira_card_sends_telegram_once_and_respects_age_and_errors(monkeypatch, capsys):
    created_payloads: list[dict[str, Any]] = []
    telegram_payloads: list[dict[str, Any]] = []

    def fake_jira_json(base, auth, path, method="GET", body=None):
        if path == "issue" and method == "POST":
            if body is not None:
                created_payloads.append(body)
            return {"key": f"JA-{200 + len(created_payloads)}"}
        if path.endswith("/transitions") and method == "GET":
            return {"transitions": [{"id": "21", "to": {"name": "Screening"}}]}
        return {}

    def fake_json_request(url, method="GET", headers=None, body=None):
        if "api.telegram.org" in url:
            assert "botSUPER_SECRET_BOT_TOKEN" in url
            if body is not None:
                telegram_payloads.append(body)
            return {"ok": True}
        return {}

    monkeypatch.setattr(sync, "jira_json", fake_jira_json)
    monkeypatch.setattr(sync, "get_issue_comments", lambda base, auth, key: [])
    monkeypatch.setattr(sync, "build_pdf", lambda email, event: b"%PDF-1.4")
    monkeypatch.setattr(sync, "upload_pdf", lambda base, auth, key, filename, data: None)
    monkeypatch.setattr(sync, "json_request", fake_json_request)
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "SUPER_SECRET_BOT_TOKEN")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "999888777")
    monkeypatch.setenv("LINKEDIN_TELEGRAM_MAX_AGE_DAYS", "7")

    recent_email = {
        "id": "li-msg-new",
        "thread_id": "li-thr-new",
        "subject": "Vinayak Soni sent you a message",
        "sender": '"Vinayak Soni via LinkedIn" <messages-noreply@linkedin.com>',
        "recipient": "me@example.com",
        "date": datetime.now(timezone.utc) - timedelta(days=1),
        "body": "Hi Oleg, we have an SDET opening.",
        "event": sync.EmailEvent("Screening", "LinkedIn message", "Recruiter messaged."),
        "gmail_url": "https://mail.google.com/mail/u/0/#all/li-thr-new",
        "company": "",
        "role": "",
        "is_linkedin_message": True,
        "linkedin_kind": "message",
        "recruiter": "Vinayak Soni",
    }
    issues: list[dict[str, Any]] = []
    counts = {"created": 0, "status_updated": 0, "commented": 0, "pdf_attached": 0, "already_recorded": 0, "needs_review": 0, "telegram_sent": 0, "ignored": 0}

    sync.update_one_email("https://pegasovich.atlassian.net", {}, "JA", dict(recent_email), issues, counts)
    assert counts["created"] == 1
    assert counts["telegram_sent"] == 1
    assert created_payloads[0]["fields"]["labels"] == ["linkedin-message", "needs-reply", "email-needs-review"]
    assert created_payloads[0]["fields"]["summary"].startswith("LinkedIn (Vinayak Soni)")
    assert "Vinayak Soni" in telegram_payloads[0]["text"]
    assert "JA-201" in telegram_payloads[0]["text"]

    # Reprocessing same already-recorded message must NOT re-send Telegram
    issues[0]["fields"]["attachment"] = [{"filename": "gmail-li-thr-new-li-msg-new-evidence.pdf"}]
    monkeypatch.setattr(sync, "get_issue_comments", lambda base, auth, key: [{"body": sync.make_adf([[sync.text_node("Gmail message ID: li-msg-new")]])}])
    sync.update_one_email("https://pegasovich.atlassian.net", {}, "JA", dict(recent_email), issues, counts)
    assert counts["already_recorded"] == 1
    assert counts["telegram_sent"] == 1

    # Old LinkedIn message (> 7 days) creates Jira card without sending Telegram
    old_email = {
        **recent_email,
        "id": "li-msg-old",
        "thread_id": "li-thr-old",
        "gmail_url": "https://mail.google.com/mail/u/0/#all/li-thr-old",
        "date": datetime.now(timezone.utc) - timedelta(days=20),
        "body": "Hi Oleg, SDET role at Acme.",
        "company": "Acme",
        "role": "SDET",
    }
    monkeypatch.setattr(sync, "get_issue_comments", lambda base, auth, key: [])
    sync.update_one_email("https://pegasovich.atlassian.net", {}, "JA", old_email, issues, counts)
    assert counts["created"] == 2
    assert counts["telegram_sent"] == 1

    # Telegram failure does not break sync and never prints bot token
    def fail_telegram(url, method="GET", headers=None, body=None):
        raise sync.SafeRequestError(f"{sync.request_context(url)} failed with HTTP status 401")

    monkeypatch.setattr(sync, "json_request", fail_telegram)
    err_email = {
        **recent_email,
        "id": "li-msg-err",
        "thread_id": "li-thr-err",
        "gmail_url": "https://mail.google.com/mail/u/0/#all/li-thr-err",
        "body": "Hi Oleg, QA Lead role at BetaCorp.",
        "company": "BetaCorp",
        "role": "QA Lead",
    }
    sync.update_one_email("https://pegasovich.atlassian.net", {}, "JA", err_email, issues, counts)
    stderr_text = capsys.readouterr().err
    assert counts["created"] == 3
    assert counts["telegram_sent"] == 1
    assert "Telegram Bot API failed with HTTP status 401" in stderr_text
    assert "SUPER_SECRET_BOT_TOKEN" not in stderr_text


def test_djinni_recruiter_message_bypasses_social_and_list_id_filters():
    """Djinni recruiter messages from magic@djinni.co must not be ignored
    even when Gmail categorises them as Social or they carry List-Id headers."""
    recruiter_msg = {
        "id": "dj-msg-1",
        "threadId": "dj-thr-1",
        "labelIds": ["INBOX", "CATEGORY_SOCIAL"],
        "payload": {
            "headers": [
                {"name": "Subject", "value": "Повідомлення від Viktoria, Dream Play"},
                {"name": "From", "value": "Djinni.co <magic@djinni.co>"},
                {"name": "List-Id", "value": "<djinni-notifications.djinni.co>"},
                {"name": "Precedence", "value": "list"},
            ],
            "mimeType": "text/plain",
            "body": {"data": _b64(
                "Привіт! Дякуємо за відгук та інтерес до нашої вакансії 😊\n"
                "Ми ознайомимось детальніше з вашим досвідом і найближчим часом "
                "повернемось до вас із фідбеком."
            )},
        },
    }
    parsed = sync.email_match_data(recruiter_msg)

    assert parsed["event"] is not None
    assert parsed["event"].target_status == "Applied / Waiting"
    # classify_email catches "дякуємо за відгук" in the body before the
    # Djinni-specific fallback; that is correct — the platform kind still
    # ensures the email bypasses Social / List-Id filters.
    assert parsed["is_djinni_message"] is True
    assert parsed["djinni_kind"] == "recruiter_message"
    assert parsed["company"] == "Dream Play"
    assert parsed["recruiter"] == "Viktoria"


def test_djinni_recruiter_message_fallback_when_body_has_no_generic_pattern():
    """When the Djinni message body has no generic APPLICATION_PATTERNS match,
    the Djinni-specific fallback should still produce an event."""
    msg = {
        "id": "dj-fallback-1",
        "threadId": "dj-thr-fb",
        "labelIds": ["INBOX", "CATEGORY_SOCIAL"],
        "payload": {
            "headers": [
                {"name": "Subject", "value": "Повідомлення від Halyna, Balto"},
                {"name": "From", "value": "Djinni.co <magic@djinni.co>"},
            ],
            "mimeType": "text/plain",
            "body": {"data": _b64("Привіт! Розкажіть детальніше про ваш досвід з Selenium.")},
        },
    }
    parsed = sync.email_match_data(msg)

    assert parsed["event"] is not None
    assert parsed["event"].event_name == "Djinni recruiter message"
    assert parsed["event"].target_status == "Screening"
    assert parsed["is_djinni_message"] is True
    assert parsed["company"] == "Balto"
    assert parsed["recruiter"] == "Halyna"


def test_djinni_rejection_bypasses_social_filter():
    """Djinni employer rejection notifications must be classified as Rejected."""
    rejection_msg = {
        "id": "dj-rej-1",
        "threadId": "dj-thr-rej",
        "labelIds": ["INBOX", "CATEGORY_SOCIAL"],
        "payload": {
            "headers": [
                {"name": "Subject", "value": "Роботодавець зазначив, що ви не підійшли"},
                {"name": "From", "value": "Djinni.co <magic@djinni.co>"},
            ],
            "mimeType": "text/plain",
            "body": {"data": _b64("На жаль, роботодавець зазначив, що ви не підійшли на цю позицію.")},
        },
    }
    parsed = sync.email_match_data(rejection_msg)

    assert parsed["event"] is not None
    assert parsed["event"].target_status == "Rejected"
    assert parsed["is_djinni_message"] is True
    assert parsed["djinni_kind"] == "rejection"


def test_djinni_application_ack_is_classified():
    """Djinni 'дякуємо за відгук' in the body is an application acknowledgement."""
    ack_msg = {
        "id": "dj-ack-1",
        "threadId": "dj-thr-ack",
        "labelIds": ["INBOX"],
        "payload": {
            "headers": [
                {"name": "Subject", "value": "Повідомлення від Julia, PayPilot"},
                {"name": "From", "value": "Djinni.co <magic@djinni.co>"},
            ],
            "mimeType": "text/plain",
            "body": {"data": _b64("Дякуємо за відгук! Розглянемо ваш профіль.")},
        },
    }
    parsed = sync.email_match_data(ack_msg)

    assert parsed["event"] is not None
    assert parsed["event"].target_status == "Applied / Waiting"
    assert parsed["company"] == "PayPilot"
    assert parsed["recruiter"] == "Julia"


def test_djinni_job_alert_digest_is_ignored():
    """Djinni subscription digest emails must be ignored."""
    digest = {
        "id": "dj-digest-1",
        "threadId": "dj-thr-digest",
        "labelIds": ["INBOX", "CATEGORY_SOCIAL"],
        "payload": {
            "headers": [
                {"name": "Subject", "value": "Нові вакансії за вашими підписками"},
                {"name": "From", "value": "Djinni.co <magic@djinni.co>"},
            ],
            "mimeType": "text/plain",
            "body": {"data": _b64("Beetroot Academy, QA Engineer, Remote")},
        },
    }
    parsed = sync.email_match_data(digest)

    assert parsed["event"] is None
    assert parsed["djinni_kind"] == "alert"


def test_djinni_date_query_does_not_exclude_social():
    """Djinni query must not exclude category:social since Djinni lands there."""
    query = sync.djinni_date_query(datetime(2026, 11, 1, tzinfo=timezone.utc))

    assert "after:2026/11/01" in query
    assert "-category:promotions" in query
    assert "-category:social" not in query
    assert "magic@djinni.co" in query
    assert "Повідомлення від" in query


def test_djinni_email_kind_classifies_all_known_types():
    """djinni_email_kind returns correct kinds for each message pattern."""
    djinni_from = {"from": "Djinni.co <magic@djinni.co>"}

    assert sync.djinni_email_kind(djinni_from, "Повідомлення від Halyna, Balto", "") == "recruiter_message"
    assert sync.djinni_email_kind(djinni_from, "Повідомлення від Halyna, Balto", "Привіт! Дякуємо за відгук") == "recruiter_message"
    assert sync.djinni_email_kind(djinni_from, "Повідомлення від Halyna, Balto", "Вам надіслали тестове завдання") == "assessment"
    assert sync.djinni_email_kind(djinni_from, "Повідомлення від Halyna, Balto", "Запрошуємо на співбесіду") == "interview"
    assert sync.djinni_email_kind(djinni_from, "Повідомлення від Halyna, Balto", "На жаль, ви не підійшли") == "rejection"
    assert sync.djinni_email_kind(djinni_from, "Повідомлення від Halyna, Balto", "Пропонуємо вам роботу") == "offer"
    assert sync.djinni_email_kind(djinni_from, "Роботодавець зазначив, що ви не підійшли", "") == "rejection"
    assert sync.djinni_email_kind(djinni_from, "Нові вакансії за вашими підписками", "") == "alert"
    assert sync.djinni_email_kind(djinni_from, "Update", "Дякуємо за відгук на вакансію") == "application_ack"
    assert sync.djinni_email_kind(djinni_from, "Update", "Вам надіслали тестове завдання") == "assessment"
    assert sync.djinni_email_kind(djinni_from, "Update", "Запрошуємо на співбесіду") == "interview"
    assert sync.djinni_email_kind(djinni_from, "Update", "Пропонуємо вам роботу") == "offer"
    # Non-Djinni sender is not classified
    assert sync.djinni_email_kind({"from": "other@example.com"}, "Повідомлення від X, Y", "") == ""


def test_djinni_message_creates_jira_card_with_label(monkeypatch):
    """Djinni recruiter messages create Jira cards with the djinni-message label."""
    created_payloads: list[dict] = []

    def fake_jira_json(base, auth, path, method="GET", body=None):
        if path == "issue" and method == "POST":
            if body is not None:
                created_payloads.append(body)
            return {"key": f"JA-{300 + len(created_payloads)}"}
        if path.endswith("/transitions") and method == "GET":
            return {"transitions": [{"id": "11", "to": {"name": "Screening"}}]}
        return {}

    monkeypatch.setattr(sync, "jira_json", fake_jira_json)
    monkeypatch.setattr(sync, "get_issue_comments", lambda base, auth, key: [])
    monkeypatch.setattr(sync, "build_pdf", lambda email, event: b"%PDF-1.4")
    monkeypatch.setattr(sync, "upload_pdf", lambda base, auth, key, filename, data: None)

    djinni_email = {
        "id": "dj-msg-create",
        "thread_id": "dj-thr-create",
        "subject": "Повідомлення від Viktoria, Dream Play",
        "sender": "Djinni.co <magic@djinni.co>",
        "recipient": "me@example.com",
        "date": datetime(2026, 11, 25, 8, 33, tzinfo=timezone.utc),
        "body": "Привіт! Дякуємо за відгук та інтерес до нашої вакансії.",
        "event": sync.EmailEvent("Screening", "Djinni recruiter message", "Recruiter wrote via Djinni."),
        "gmail_url": "https://mail.google.com/mail/u/0/#all/dj-thr-create",
        "company": "Dream Play",
        "role": "",
        "is_linkedin_message": False,
        "is_djinni_message": True,
        "linkedin_kind": "",
        "djinni_kind": "recruiter_message",
        "recruiter": "Viktoria",
    }
    issues: list[dict] = []
    counts = {"created": 0, "status_updated": 0, "commented": 0, "pdf_attached": 0, "already_recorded": 0, "needs_review": 0, "telegram_sent": 0, "ignored": 0}

    sync.update_one_email("https://pegasovich.atlassian.net", {}, "JA", djinni_email, issues, counts)

    assert counts["created"] == 1
    assert created_payloads[0]["fields"]["labels"] == ["djinni-message", "needs-reply"]
    assert "Dream Play" in created_payloads[0]["fields"]["summary"]
    assert "(Djinni: Viktoria)" in created_payloads[0]["fields"]["summary"]


def test_djinni_message_matches_existing_jira_card_by_company(monkeypatch):
    """When a Djinni recruiter message names a company that already has a Jira card,
    it should update that card rather than creating a new one."""
    commented: list[str] = []
    labeled: list[tuple[str, list[str]]] = []

    monkeypatch.setattr(sync, "get_issue_comments", lambda base, auth, key: [])
    monkeypatch.setattr(sync, "add_comment", lambda base, auth, key, email, event, changed: commented.append(key))
    monkeypatch.setattr(sync, "add_issue_labels", lambda base, auth, key, labels: labeled.append((key, labels)))
    monkeypatch.setattr(sync, "build_pdf", lambda email, event: b"%PDF-1.4")
    monkeypatch.setattr(sync, "upload_pdf", lambda base, auth, key, filename, data: None)
    monkeypatch.setattr(sync, "transition_issue", lambda base, auth, key, target: True)

    issues = [
        {"key": "JA-50", "fields": {"summary": "Dream Play — QA Engineer", "description": {}, "status": {"name": "Applied / Waiting"}, "labels": [], "attachment": [], "comment": {"comments": []}, "statuscategorychangedate": "2026-11-20T00:00:00Z"}},
    ]
    djinni_email = {
        "id": "dj-match-1",
        "thread_id": "dj-thr-match",
        "subject": "Повідомлення від Viktoria, Dream Play",
        "sender": "Djinni.co <magic@djinni.co>",
        "recipient": "me@example.com",
        "date": datetime(2026, 11, 25, 8, 33, tzinfo=timezone.utc),
        "body": "Привіт! Дякуємо за відгук та інтерес до нашої вакансії.",
        "event": sync.EmailEvent("Screening", "Djinni recruiter message", "Recruiter wrote."),
        "gmail_url": "https://mail.google.com/mail/u/0/#all/dj-thr-match",
        "company": "Dream Play",
        "role": "",
        "is_linkedin_message": False,
        "is_djinni_message": True,
        "linkedin_kind": "",
        "djinni_kind": "recruiter_message",
        "recruiter": "Viktoria",
    }
    counts = {"created": 0, "status_updated": 0, "commented": 0, "pdf_attached": 0, "already_recorded": 0, "needs_review": 0, "telegram_sent": 0, "ignored": 0}

    sync.update_one_email("https://pegasovich.atlassian.net", {}, "JA", djinni_email, issues, counts)

    assert counts["created"] == 0
    assert counts["commented"] == 1
    assert counts["status_updated"] == 1
    assert commented == ["JA-50"]
    assert labeled == [("JA-50", ["needs-reply"])]
    assert issues[0]["fields"]["status"]["name"] == "Screening"
    assert "needs-reply" in issues[0]["fields"]["labels"]


def test_rank_issue_to_top_places_new_card_before_current_first(monkeypatch):
    assert sync.request_context("https://pegasovich.atlassian.net/rest/agile/1.0/issue/rank") == "Jira issue ranking"
    assert sync.request_context("https://pegasovich.atlassian.net/rest/agile/1.0/board") == "Jira board lookup"

    # When there are no other issues, ranking is skipped cleanly.
    assert sync.rank_issue_to_top("https://pegasovich.atlassian.net", {}, "JA", "JA-10", [{"key": "JA-10"}]) is False

    rank_calls: list[tuple[str, str, Any]] = []

    def fake_jira_json(base, auth, path, method="GET", body=None):
        assert path == "search/jql"
        assert "ORDER BY Rank ASC" in body["jql"]
        return {"issues": [{"key": "JA-10"}, {"key": "JA-1"}]}

    def fake_json_request(url, method="GET", headers=None, body=None):
        rank_calls.append((method, url, body))
        return {}

    monkeypatch.setattr(sync, "jira_json", fake_jira_json)
    monkeypatch.setattr(sync, "json_request", fake_json_request)

    issues = [{"key": "JA-10"}, {"key": "JA-1"}]
    assert sync.rank_issue_to_top("https://pegasovich.atlassian.net", {}, "JA", "JA-10", issues) is True
    assert rank_calls == [
        (
            "PUT",
            "https://pegasovich.atlassian.net/rest/agile/1.0/issue/rank",
            {"issues": ["JA-10"], "rankBeforeIssue": "JA-1"},
        )
    ]

    # Agile API errors must not break the sync.
    def fail_rank(url, method="GET", headers=None, body=None):
        raise sync.SafeRequestError("Jira issue ranking failed with HTTP status 403")

    monkeypatch.setattr(sync, "json_request", fail_rank)
    assert sync.rank_issue_to_top("https://pegasovich.atlassian.net", {}, "JA", "JA-10", issues) is False


def test_linkedin_application_update_rejection_is_classified_and_not_ignored():
    assert "jobs-noreply@linkedin.com" in sync.LINKEDIN_GMAIL_QUERY_TERMS
    assert "your application to" in sync.LINKEDIN_GMAIL_QUERY_TERMS.lower()
    assert "your update from" in sync.LINKEDIN_GMAIL_QUERY_TERMS.lower()

    msg = {
        "id": "msg-li-rej-1",
        "threadId": "thr-li-rej-1",
        "labelIds": ["INBOX", "CATEGORY_SOCIAL"],
        "payload": {
            "headers": [
                {"name": "From", "value": "LinkedIn <jobs-noreply@linkedin.com>"},
                {"name": "Subject", "value": "Your application to Senior Test Engineer at World Wide Technology"},
                {"name": "List-Id", "value": "<jobs.linkedin.com>"},
            ],
            "mimeType": "text/plain",
            "body": {
                "data": _b64(
                    "Your update from World Wide Technology\n\n"
                    "Senior Test Engineer\n"
                    "World Wide Technology · United Kingdom\n"
                    "Applied on Nov 27\n\n"
                    "Thank you for your interest in the Senior Test Engineer position at World Wide "
                    "Technology in United Kingdom. Unfortunately, we will not be moving forward "
                    "with your application, but we appreciate your time and interest in World Wide "
                    "Technology.\n\n"
                    "Regards,\nWorld Wide Technology\n\n"
                    "Top jobs looking for your skills\n"
                    "QA Automation Engineer\n"
                )
            },
        },
    }

    data = sync.email_match_data(msg)
    assert data["linkedin_kind"] == "application_update"
    assert data["is_linkedin_message"] is False
    assert data["event"] is not None
    assert data["event"].target_status == "Rejected"
    assert data["company"] == "World Wide Technology"
    assert data["role"] == "Senior Test Engineer"

    # Matches an existing World Wide Technology Jira card.
    existing_issue = {
        "key": "JA-77",
        "fields": {
            "summary": "World Wide Technology — Senior Test Engineer",
            "status": {"name": "Applied / Waiting"},
            "description": {},
            "comment": {"comments": []},
        },
    }
    assert sync.select_issue(data, [existing_issue]) == existing_issue


def test_find_company_from_linkedin_application_update_subject_without_body_phrase():
    company = sync.find_company(
        "Your application to Senior Test Engineer at World Wide Technology\nWe will not be moving forward.",
        "LinkedIn <jobs-noreply@linkedin.com>",
        [],
    )
    assert company == "World Wide Technology"


def test_linkedin_application_update_handles_promotions_label_wrapped_lines_and_html_fallback(monkeypatch):
    app_query = sync.linkedin_application_date_query(datetime(2026, 11, 29, tzinfo=timezone.utc))
    assert "-category:promotions" not in app_query
    assert "jobs-noreply@linkedin.com" in app_query

    # 1) Promotions label + hard line wraps + zero-width char + curly apostrophe
    wrapped_msg = {
        "id": "msg-li-promo-wrap",
        "threadId": "thr-li-promo-wrap",
        "labelIds": ["INBOX", "CATEGORY_PROMOTIONS"],
        "internalDate": str(int(datetime(2026, 11, 30, 9, 58, tzinfo=timezone.utc).timestamp() * 1000)),
        "payload": {
            "headers": [
                {"name": "From", "value": "LinkedIn <jobs-noreply@linkedin.com>"},
                {"name": "Subject", "value": "Your application to Senior Test Engineer at World Wide Technology"},
                {"name": "List-Id", "value": "<jobs.linkedin.com>"},
            ],
            "mimeType": "text/plain",
            "body": {
                "data": _b64(
                    "Your update from World Wide Technology\n\n"
                    "Thank you for your interest. Unfortunately, we will not be moving\n"
                    "for\u200cward with your application.\n\n"
                    "Top jobs looking for your skills\n"
                )
            },
        },
    }
    wrapped_data = sync.email_match_data(wrapped_msg)
    assert wrapped_data["linkedin_kind"] == "application_update"
    assert wrapped_data["event"] is not None
    assert wrapped_data["event"].target_status == "Rejected"
    assert wrapped_data["company"] == "World Wide Technology"
    assert wrapped_data["role"] == "Senior Test Engineer"

    # Matches an existing generic-role Easy Apply card like JA-28 and transitions it to Rejected.
    transitions: list[str] = []
    comments: list[str] = []
    uploads: list[str] = []
    ja_28 = {
        "key": "JA-28",
        "fields": {
            "summary": "World Wide Technology — LinkedIn application sent (role not stated in alert)",
            "status": {"name": "Applied / Waiting"},
            "statuscategorychangedate": "2026-11-27T19:05:00+00:00",
            "description": {},
            "comment": {"comments": []},
            "attachment": [],
        },
    }
    monkeypatch.setattr(sync, "get_issue_comments", lambda b, a, k: [])
    monkeypatch.setattr(sync, "transition_issue", lambda b, a, k, s: transitions.append(f"{k}:{s}") or True)
    monkeypatch.setattr(sync, "add_comment", lambda b, a, k, e, ev, sc: comments.append(k) or {})
    monkeypatch.setattr(sync, "build_pdf", lambda e, ev: b"%PDF")
    monkeypatch.setattr(sync, "upload_pdf", lambda b, a, k, fn, d: uploads.append(k))
    counts = {"created": 0, "status_updated": 0, "commented": 0, "pdf_attached": 0, "already_recorded": 0, "needs_review": 0, "telegram_sent": 0, "ignored": 0}
    sync.update_one_email("https://pegasovich.atlassian.net", {}, "JA", wrapped_data, [ja_28], counts)
    assert transitions == ["JA-28:Rejected"]
    assert comments == ["JA-28"]
    assert uploads == ["JA-28"]

    # 2) Multipart message with minimal text/plain stub and full rejection in text/html
    multipart_msg = {
        "id": "msg-li-html-fallback",
        "threadId": "thr-li-html-fallback",
        "labelIds": ["INBOX", "CATEGORY_PROMOTIONS"],
        "payload": {
            "headers": [
                {"name": "From", "value": "LinkedIn <jobs-noreply@linkedin.com>"},
                {"name": "Subject", "value": "Your application to Senior Test Engineer at World Wide Technology"},
            ],
            "mimeType": "multipart/alternative",
            "parts": [
                {
                    "mimeType": "text/plain",
                    "body": {"data": _b64("View this update on LinkedIn: https://www.linkedin.com/jobs/")},
                },
                {
                    "mimeType": "text/html",
                    "body": {
                        "data": _b64(
                            "<table><tr><td><h2>Your update from World Wide Technology</h2></td>"
                            "<td><p>Unfortunately, we won\u2019t be moving forward with your application.</p></td></tr></table>"
                        )
                    },
                },
            ],
        },
    }
    html_data = sync.email_match_data(multipart_msg)
    assert html_data["event"] is not None
    assert html_data["event"].target_status == "Rejected"
    assert html_data["company"] == "World Wide Technology"

    # 3) Pure promo digest from jobs-noreply without application phrases is still ignored
    promo_digest = {
        "id": "msg-li-jobs-promo",
        "threadId": "thr-li-jobs-promo",
        "labelIds": ["INBOX", "CATEGORY_PROMOTIONS"],
        "payload": {
            "headers": [
                {"name": "From", "value": "LinkedIn <jobs-noreply@linkedin.com>"},
                {"name": "Subject", "value": "Top job picks for you"},
            ],
            "mimeType": "text/plain",
            "body": {"data": _b64("Top job picks for QA Engineer. Jobs you may be interested in.")},
        },
    }
    assert sync.email_match_data(promo_digest)["event"] is None


def test_linkedin_marketing_trends_articles_and_hiring_digests_are_ignored():
    hiring_trends = {
        "id": "msg-li-trends-1",
        "threadId": "thr-li-trends-1",
        "labelIds": ["INBOX", "CATEGORY_SOCIAL"],
        "payload": {
            "headers": [
                {"name": "From", "value": "LinkedIn <messages-noreply@linkedin.com>"},
                {"name": "Subject", "value": "Software Test Engineer: Medtronic and Creditsafe Group are hiring"},
            ],
            "mimeType": "text/plain",
            "body": {
                "data": _b64(
                    "Hiring trends for Software Test Engineer roles\n"
                    "+60% New job openings in the Ireland in the past week\n"
                    "Companies with the most job openings in your role\n"
                    "Medtronic\nCreditsafe Group\n"
                    "People with similar roles applied to these jobs"
                )
            },
        },
    }
    trends_data = sync.email_match_data(hiring_trends)
    assert trends_data["linkedin_kind"] == "noise"
    assert trends_data["event"] is None

    second_opinion = {
        "id": "msg-li-article-1",
        "threadId": "thr-li-article-1",
        "labelIds": ["INBOX"],
        "payload": {
            "headers": [
                {"name": "From", "value": "LinkedIn <messages-noreply@linkedin.com>"},
                {"name": "Subject", "value": "Maksym Lynnyk would like a second opinion 😬"},
            ],
            "mimeType": "text/plain",
            "body": {"data": _b64("Contribute to this collaborative article on QA automation.")},
        },
    }
    assert sync.email_match_data(second_opinion)["event"] is None

    network_hiring_digest = {
        "id": "msg-li-digest-hiring-1",
        "threadId": "thr-li-digest-hiring-1",
        "labelIds": ["INBOX"],
        "payload": {
            "headers": [
                {"name": "From", "value": "LinkedIn <messages-noreply@linkedin.com>"},
                {"name": "Subject", "value": "Viktoriia Tachyilova and Artem Bykovets are hiring"},
            ],
            "mimeType": "text/plain",
            "body": {"data": _b64("Intellias connections are hiring. Prepare for your next interview availability check.")},
        },
    }
    assert sync.email_match_data(network_hiring_digest)["event"] is None

    # Real recruiter DM via messages-noreply@linkedin.com still works even with a custom subject
    real_dm = {
        "id": "msg-li-real-dm-1",
        "threadId": "thr-li-real-dm-1",
        "labelIds": ["INBOX", "CATEGORY_SOCIAL"],
        "payload": {
            "headers": [
                {"name": "From", "value": '"Vinayak Soni via LinkedIn" <messages-noreply@linkedin.com>'},
                {"name": "Subject", "value": "Opportunity - Automation Engineer | QA Test Automation : Remote"},
            ],
            "mimeType": "text/plain",
            "body": {"data": _b64("Hi Oleg, we are hiring for a remote SDET role. Are you open to chat?")},
        },
    }
    dm_data = sync.email_match_data(real_dm)
    assert dm_data["event"] is not None
    assert dm_data["event"].target_status == "Screening"
    assert dm_data["is_linkedin_message"] is True
    assert dm_data["recruiter"] == "Vinayak Soni"

    # Unread message digest with HTML-only message phrase falls back to text/html and is captured
    digest_dm = {
        "id": "msg-li-digest-dm-1",
        "threadId": "thr-li-digest-dm-1",
        "labelIds": ["INBOX", "CATEGORY_SOCIAL"],
        "payload": {
            "headers": [
                {"name": "From", "value": "LinkedIn <messaging-digest-noreply@linkedin.com>"},
                {"name": "Subject", "value": "You have 1 unread message"},
            ],
            "mimeType": "multipart/alternative",
            "parts": [
                {"mimeType": "text/plain", "body": {"data": _b64("View on LinkedIn")}},
                {"mimeType": "text/html", "body": {"data": _b64("<p>Jane Doe sent you a message about QA Engineer.</p>")}},
            ],
        },
    }
    digest_data = sync.email_match_data(digest_dm)
    assert digest_data["event"] is not None
    assert digest_data["event"].target_status == "Screening"
    assert digest_data["is_linkedin_message"] is True


def test_ukrainian_personal_rejection_assessment_withdrawn_and_board_receipts():
    query = sync.date_query(datetime(2026, 12, 13, tzinfo=timezone.utc))
    assert '"дякую за відгук"' in query
    assert '"відгук на вакансію"' in query
    assert '"application submitted"' in query
    assert '"assessment submitted"' in query
    assert '"has been withdrawn"' in query

    # 1) Ukrainian individual recruiter rejection ("Дякую за відгук... На жаль, критично потрібен...")
    ua_rejection = sync.email_match_data({
        "id": "msg-ua-rej-1",
        "threadId": "thr-ua-rej-1",
        "labelIds": ["INBOX"],
        "payload": {
            "headers": [
                {"name": "From", "value": "Recruiter <recruiter@binariks.example>"},
                {"name": "Subject", "value": "Senior AQA Engineer (Playwright, RestAssured, TS&JS) at Binariks"},
            ],
            "mimeType": "text/plain",
            "body": {
                "data": _b64(
                    "Вітаю, Олеже! Дякую за відгук на вакансію Senior Automation QA Engineer. "
                    "На жаль, на цьому проєкті критично потрібен комерційний досвід саме з "
                    "TypeScript (Playwright) та Java (RestAssured), тому не можемо рухатися далі."
                )
            },
        },
    })
    assert ua_rejection["event"] is not None
    assert ua_rejection["event"].target_status == "Rejected"
    assert ua_rejection["company"] == "Binariks"
    assert ua_rejection["role"] == "Senior Automation QA Engineer"

    # Non-rejection Ukrainian email with "На жаль" + interview invitation must remain Interview
    ua_reschedule = sync.classify_email(
        "Співбесіда",
        "На жаль, менеджер захворів, але ми запрошуємо на співбесіду у вівторок.",
    )
    assert ua_reschedule is not None
    assert ua_reschedule.target_status == "Interview"

    # 2) Assessment submission confirmation (Coderbyte for client employer)
    assessment_done = sync.email_match_data({
        "id": "msg-coderbyte-1",
        "threadId": "thr-coderbyte-1",
        "labelIds": ["INBOX"],
        "payload": {
            "headers": [
                {"name": "From", "value": "Coderbyte <no-reply@coderbyte.com>"},
                {"name": "Subject", "value": "Assessment submitted for Lemon.io"},
            ],
            "mimeType": "text/plain",
            "body": {
                "data": _b64(
                    "Hi, This is your confirmation email letting you know that you have "
                    "successfully submitted your answers for the Lemon.io assessment."
                )
            },
        },
    })
    assert assessment_done["event"] is not None
    assert assessment_done["event"].target_status == "Assessment"
    assert assessment_done["company"] == "Lemon.io"
    assert sync._extract_assessment_company("for the online assessment") == ""

    # 3) Role withdrawn update must classify as Rejected and extract the role
    withdrawn = sync.email_match_data({
        "id": "msg-withdrawn-1",
        "threadId": "thr-withdrawn-1",
        "labelIds": ["INBOX"],
        "payload": {
            "headers": [
                {"name": "From", "value": "James Jarvis from V... <jobs@vendor.example>"},
                {"name": "Subject", "value": "Update on your application"},
            ],
            "mimeType": "text/plain",
            "body": {
                "data": _b64(
                    "Hi OLEG, Thank you for your application. The QA/Test Engineer role has "
                    "been withdrawn due to client project changes."
                )
            },
        },
    })
    assert withdrawn["event"] is not None
    assert withdrawn["event"].target_status == "Rejected"
    assert withdrawn["role"] == "QA/Test Engineer"

    # 4) "your application for <Role> has been sent" (IrishJobs)
    irishjobs = sync.email_match_data({
        "id": "msg-irishjobs-1",
        "threadId": "thr-irishjobs-1",
        "labelIds": ["INBOX"],
        "payload": {
            "headers": [
                {"name": "From", "value": "IrishJobs <noreply@irishjobs.ie>"},
                {"name": "Subject", "value": "Oleg, your application for QA Automation Engineer has been sent"},
            ],
            "mimeType": "text/plain",
            "body": {"data": _b64("We're keeping our fingers crossed that you get through to the next round.")},
        },
    })
    assert irishjobs["event"] is not None
    assert irishjobs["event"].target_status == "Applied / Waiting"
    assert irishjobs["role"] == "QA Automation Engineer"
    assert irishjobs["company"] == ""

    # 5) Pipe-delimited "KEYES | <Role> | Application Submitted" & Indeed Apply fallback
    keyes = sync.email_match_data({
        "id": "msg-keyes-1",
        "threadId": "thr-keyes-1",
        "labelIds": ["INBOX"],
        "payload": {
            "headers": [
                {"name": "From", "value": "KEYES/QA Automation <noreply@indeedemail.com>"},
                {"name": "Subject", "value": "KEYES | QA Automation Engineer (remote EU or Luxembourg) - financial sector | Application Submitted"},
            ],
            "mimeType": "text/plain",
            "body": {
                "data": _b64(
                    "Dear OLEG Thank you for your recent inquiry regarding employment opportunities "
                    "at our company, and for submitting your application for the position of QA Automation Engineer."
                )
            },
        },
    })
    assert keyes["event"] is not None
    assert keyes["event"].target_status == "Applied / Waiting"
    assert keyes["company"] == "KEYES"
    assert keyes["role"] == "QA Automation Engineer"
    assert sync._extract_pipe_subject_company("Senior QA Engineer | Remote | Application Received") == ""

    indeed_apply = sync.email_match_data({
        "id": "msg-indeed-1",
        "threadId": "thr-indeed-1",
        "labelIds": ["INBOX"],
        "payload": {
            "headers": [
                {"name": "From", "value": "Indeed Apply <indeedapply@indeed.com>"},
                {"name": "Subject", "value": "Indeed Application: QA Automation Engineer (remote EU or Luxembourg) - financial sector"},
            ],
            "mimeType": "text/plain",
            "body": {"data": _b64("Application submitted. The following items were sent to KEYES.")},
        },
    })
    assert indeed_apply["event"] is not None
    assert indeed_apply["event"].target_status == "Applied / Waiting"
    assert indeed_apply["company"] == "KEYES"
    assert "QA Automation Engineer" in indeed_apply["role"]

    # 6) DOU English "Thank you for your application" in Promotions still passes
    dou_thank = sync.email_match_data({
        "id": "msg-dou-thank-1",
        "threadId": "thr-dou-thank-1",
        "labelIds": ["INBOX", "CATEGORY_PROMOTIONS"],
        "payload": {
            "headers": [
                {"name": "From", "value": "DOU <no-reply@dou.ua>"},
                {"name": "Subject", "value": "DOU — Thank you for your application for QA Engineer at Acme"},
                {"name": "List-Id", "value": "<jobs.dou.ua>"},
            ],
            "mimeType": "text/plain",
            "body": {"data": _b64("Thank you for your application for QA Engineer at Acme.")},
        },
    })
    assert dou_thank["dou_kind"] == "application_receipt"
    assert dou_thank["event"] is not None
    assert dou_thank["event"].target_status == "Applied / Waiting"
    assert dou_thank["company"] == "Acme"
    assert dou_thank["role"] == "QA Engineer"


def test_canonical_receipt_is_not_classified_as_interview_or_attached_to_rejected_card():
    canonical_body = (
        "Dear Oleg\n\n"
        "Thank you for applying to the Senior Security Operations Engineer position at Canonical.\n\n"
        "You can at any time choose to pursue multiple opportunities at Canonical, although you will "
        "need to keep track of multiple parallel requests for interview availability.\n\n"
        "For reference, our interview process starts with a written interview, which will be reviewed "
        "in an anonymized queue to reduce bias. At some stage you will have an interview with our Talent team. "
        "We may finish the process with a panel interview for shortlisted candidates.\n\n"
        "Regards,\nCanonical Hiring Team"
    )
    event = sync.classify_email("Thank you for applying to Canonical", canonical_body)
    assert event is not None
    assert event.target_status == "Applied / Waiting"

    # Explicit next-step invitation in a receipt-like subject still classifies as Interview/Assessment.
    real_assessment = sync.classify_email(
        "Thank you for applying to Acme",
        "As the next step, please complete the take-home assignment within 5 days.",
    )
    assert real_assessment is not None
    assert real_assessment.target_status == "Assessment"

    real_interview = sync.classify_email(
        "Interview next step",
        "Please share your interview availability for a call next week.",
    )
    assert real_interview is not None
    assert real_interview.target_status == "Interview"

    # Must NOT attach Senior Security Operations Engineer receipt to old Rejected JA-22 card.
    old_canonical_card = {
        "key": "JA-22",
        "fields": {
            "summary": "Canonical — Distributed Systems Testing Software Engineer, Python / Go (rejected 24 Nov)",
            "status": {"name": "Rejected"},
            "description": {},
            "comment": {"comments": []},
        },
    }
    new_email = {
        "id": "msg-canonical-secops",
        "gmail_url": "https://mail.google.com/mail/u/0/#all/thr-secops",
        "company": "Canonical",
        "role": "Senior Security Operations Engineer",
        "event": event,
    }
    assert sync.select_issue(new_email, [old_canonical_card]) is None

    # Even if JA-22 were still open (Applied / Waiting), generic "engineer"/"senior" must not match it.
    open_different_role = {
        "key": "JA-22",
        "fields": {
            "summary": "Canonical — Distributed Systems Testing Software Engineer, Python / Go",
            "status": {"name": "Applied / Waiting"},
            "description": {},
            "comment": {"comments": []},
        },
    }
    assert sync.select_issue(new_email, [open_different_role]) is None

    # Same-company role-less placeholder card (non-Rejected) can still be reused.
    placeholder_card = {
        "key": "JA-300",
        "fields": {
            "summary": "Canonical — Job application (role not stated)",
            "status": {"name": "Applied / Waiting"},
            "description": {},
            "comment": {"comments": []},
        },
    }
    matched = sync.select_issue(new_email, [placeholder_card])
    assert matched is not None and matched["key"] == "JA-300"

    # Role-less new receipt must not hijack an already-Rejected card.
    roleless_receipt = {
        "id": "msg-canonical-roleless",
        "gmail_url": "",
        "company": "Canonical",
        "role": "",
        "event": event,
    }
    assert sync.select_issue(roleless_receipt, [old_canonical_card]) is None


def test_gemini_classifier_reclassifies_filters_noise_and_respects_confidence_and_fallback(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-gemini-key")
    monkeypatch.delenv("GMAIL_GEMINI_CLASSIFIER", raising=False)
    assert sync.gemini_classifier_enabled() is True
    assert sync.request_context("https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent") == "Gemini email classification"

    email_item = {
        "id": "msg-graf-1",
        "thread_id": "thr-graf-1",
        "subject": "Thank you for applying to Grafana Labs",
        "sender": "no-reply@grafana.com",
        "recipient": "me@example.com",
        "date": datetime(2026, 12, 21, 0, 18, tzinfo=timezone.utc),
        "body": "We received your application. If you are not selected, keep an eye on our jobs page.",
        "event": sync.EmailEvent("Rejected", "Application rejected", "Regex fallback."),
        "gmail_url": "https://mail.google.com/mail/u/0/#all/thr-graf-1",
        "company": "Grafana Labs",
        "role": "AI Staff Application Security Engineer",
    }
    existing_rejected = {
        "key": "JA-22",
        "fields": {
            "summary": "Canonical — Distributed Systems Testing Software Engineer, Python / Go (rejected 24 Nov)",
            "status": {"name": "Rejected"},
            "description": {},
            "comment": {"comments": []},
            "attachment": [],
            "statuscategorychangedate": "",
        },
    }

    # 1) Valid JSON wrapped in markdown fences reclassifies & rejects unknown matched_issue_key.
    captured_headers: list[dict[str, str]] = []

    def fake_json_request(url, method="GET", headers=None, body=None):
        captured_headers.append(dict(headers or {}))
        return {
            "candidates": [{
                "content": {
                    "parts": [{
                        "text": (
                            "```json\n"
                            + json.dumps({
                                "event_type": "application_receipt",
                                "confidence": 0.96,
                                "company": "Grafana Labs",
                                "role": "AI Staff Application Security Engineer",
                                "matched_issue_key": "JA-999-HALLUCINATED",
                                "reason": "Conditional boilerplate; email confirms receipt of application.",
                            })
                            + "\n```"
                        )
                    }]
                }
            }]
        }

    monkeypatch.setattr(sync, "json_request", fake_json_request)
    verdict = sync.classify_email_with_gemini(email_item, [existing_rejected], "test-gemini-key")
    assert verdict is not None
    assert verdict["event_type"] == "application_receipt"
    assert verdict["confidence"] == 0.96
    assert verdict["matched_issue_key"] == ""
    assert captured_headers[0]["x-goog-api-key"] == "test-gemini-key"

    # 2) update_one_email uses Gemini verdict and creates clean non-review card for new role.
    created_args: list[tuple[str, str]] = []
    transitions: list[str] = []
    monkeypatch.setattr(sync, "create_issue", lambda base, auth, project, email, event, review_reason="": created_args.append((event.target_status, review_reason)) or {
        "key": "JA-301",
        "fields": {"summary": f"{email['company']} — {email['role']}", "description": {}, "status": {"name": ""}, "attachment": [], "comment": {"comments": []}, "statuscategorychangedate": ""},
    })
    monkeypatch.setattr(sync, "transition_issue", lambda base, auth, key, target: transitions.append(target) or True)
    monkeypatch.setattr(sync, "rank_issue_to_top", lambda *args, **kwargs: True)
    monkeypatch.setattr(sync, "get_issue_comments", lambda base, auth, key: [])
    monkeypatch.setattr(sync, "add_comment", lambda base, auth, key, email, event, status_changed: {})
    monkeypatch.setattr(sync, "build_pdf", lambda email, event: b"%PDF-1.4")
    monkeypatch.setattr(sync, "upload_pdf", lambda base, auth, key, fn, data: None)

    issues = [existing_rejected]
    counts = {"created": 0, "status_updated": 0, "commented": 0, "pdf_attached": 0, "already_recorded": 0, "needs_review": 0, "ignored": 0}
    budget = {"remaining": 5}
    canonical_email = {
        **email_item,
        "id": "msg-can-new",
        "subject": "Thank you for applying to Canonical",
        "sender": "no-reply@us.greenhouse-mail.io",
        "company": "Canonical",
        "role": "Senior Security Operations Engineer",
        "event": sync.EmailEvent("Interview", "Interview invitation", "Regex fallback."),
    }
    monkeypatch.setattr(sync, "classify_email_with_gemini", lambda email, cands, api_key: {
        "event_type": "application_receipt",
        "confidence": 0.95,
        "company": "Canonical",
        "role": "Senior Security Operations Engineer",
        "matched_issue_key": "JA-22",  # must be blocked because JA-22 is Rejected and role differs
        "reason": "Application confirmation describing future interview process.",
    })
    sync.update_one_email("https://pegasovich.atlassian.net", {}, "JA", canonical_email, issues, counts, gemini_budget=budget)
    assert counts["created"] == 1
    assert counts["gemini_reclassified"] == 1
    assert counts["needs_review"] == 0
    assert created_args == [("Applied / Waiting", "")]
    assert transitions == ["Applied / Waiting"]
    assert budget["remaining"] == 4

    # 3) Gemini "ignore" filters out false positive completely.
    monkeypatch.setattr(sync, "classify_email_with_gemini", lambda email, cands, api_key: {
        "event_type": "ignore",
        "confidence": 0.92,
        "company": "",
        "role": "",
        "matched_issue_key": "",
        "reason": "Unrelated marketing newsletter.",
    })
    noise_email = {**email_item, "id": "msg-noise-1"}
    sync.update_one_email("https://pegasovich.atlassian.net", {}, "JA", noise_email, issues, counts, gemini_budget=budget)
    assert counts["gemini_ignored"] == 1
    assert counts["created"] == 1

    # 4) Low-confidence classification flags needs_review and skips automatic status transition.
    monkeypatch.setattr(sync, "classify_email_with_gemini", lambda email, cands, api_key: {
        "event_type": "rejection",
        "confidence": 0.42,
        "company": "Acme",
        "role": "QA Engineer",
        "matched_issue_key": "",
        "reason": "Ambiguous wording.",
    })
    existing_acme = {
        "key": "JA-400",
        "fields": {"summary": "Acme — QA Engineer", "status": {"name": "Applied / Waiting"}, "description": {}, "comment": {"comments": []}, "attachment": [], "statuscategorychangedate": ""},
    }
    low_conf_email = {**email_item, "id": "msg-low-1", "company": "Acme", "role": "QA Engineer"}
    transitions.clear()
    sync.update_one_email("https://pegasovich.atlassian.net", {}, "JA", low_conf_email, [existing_acme], counts, gemini_budget=budget)
    assert transitions == []
    assert counts["needs_review"] == 1

    # 5) Already-recorded message ID skips Gemini call entirely.
    gemini_called = []
    monkeypatch.setattr(sync, "classify_email_with_gemini", lambda *args, **kwargs: gemini_called.append(1))
    recorded_issue = {
        "key": "JA-401",
        "fields": {
            "summary": "Acme — QA Engineer",
            "status": {"name": "Applied / Waiting"},
            "description": sync.make_adf([[sync.text_node("Gmail message ID: msg-already-in-jira")]]),
            "comment": {"comments": []},
            "attachment": [],
        },
    }
    monkeypatch.setattr(sync, "get_issue_comments", lambda base, auth, key: [{"body": sync.make_adf([[sync.text_node("Gmail message ID: msg-already-in-jira")]])}])
    sync.update_one_email("https://pegasovich.atlassian.net", {}, "JA", {**low_conf_email, "id": "msg-already-in-jira"}, [recorded_issue], counts, gemini_budget=budget)
    assert gemini_called == []

    # 6) Gemini HTTP error / invalid JSON falls back safely to None.
    monkeypatch.setattr(sync, "json_request", lambda *args, **kwargs: (_ for _ in ()).throw(sync.SafeRequestError("HTTP 503")))
    assert sync.classify_email_with_gemini(email_item, [], "test-gemini-key") is None
    monkeypatch.setattr(sync, "json_request", lambda *args, **kwargs: {"candidates": [{"content": {"parts": [{"text": "{bad json"}]}}]})
    assert sync.classify_email_with_gemini(email_item, [], "test-gemini-key") is None


def test_screening_questions_and_needs_reply_apply_across_all_sources():
    event = sync.classify_email(
        "Follow-up on Senior QA Engineer application",
        "Hi! Could you please clarify a few questions regarding your experience and expectations?",
    )
    assert event is not None
    assert event.target_status == "Screening"

    assert sync._email_needs_reply({"linkedin_kind": "", "djinni_kind": ""}, event) is True
    assert sync._email_needs_reply({"linkedin_kind": "message", "djinni_kind": ""}, event) is True
    assert sync._email_needs_reply({"linkedin_kind": "reply_sent", "djinni_kind": ""}, event) is False
    assert sync._email_needs_reply({"linkedin_kind": "", "djinni_kind": "recruiter_message"}, event) is True
    assert sync._email_needs_reply(
        {"linkedin_kind": "", "djinni_kind": "application_ack"},
        sync.EmailEvent("Applied / Waiting", "Application received", ""),
    ) is False

    # Ukrainian and Russian clarifying-question phrases also trigger Screening.
    assert sync.classify_email("QA Engineer", "Хочемо уточнити кілька питань перед дзвінком").target_status == "Screening"
    assert sync.classify_email("QA Engineer", "Хотим уточнить несколько вопросов по опыту").target_status == "Screening"


def test_add_comment_includes_cleaned_and_truncated_email_body(monkeypatch):
    posted: list[dict] = []
    monkeypatch.setattr(sync, "jira_json", lambda base, auth, path, method="GET", body=None: posted.append(body) or {})

    email = {
        "id": "msg-comment-body",
        "thread_id": "thr-comment-body",
        "subject": "Повідомлення від Аліна, Uvik Software",
        "sender": "Djinni.co <magic@djinni.co>",
        "recipient": "me@example.com",
        "date": datetime(2026, 12, 28, 11, 23, tzinfo=timezone.utc),
        "body": "Hi!\n\nCould you clarify a few questions?\n> old quoted reply\n",
        "gmail_url": "https://mail.google.com/mail/u/0/#search/rfc822msgid%3Aabc",
        "company": "Uvik Software",
        "role": "Senior QA Engineer",
    }
    event = sync.EmailEvent("Screening", "Djinni recruiter message", "Recruiter wrote via Djinni.")
    adf = sync.add_comment("https://pegasovich.atlassian.net", {}, "JA-285", email, event, True)
    text = sync.adf_to_text(adf)

    assert "Email text:" in text
    assert "Could you clarify a few questions?" in text
    assert "old quoted reply" not in text
    assert len(posted) == 1

    # When body is empty (e.g. first email whose body is already in description), comment omits Email text.
    comment_no_body = sync.add_comment("https://pegasovich.atlassian.net", {}, "JA-285", {**email, "body": ""}, event, True)
    assert "Email text:" not in sync.adf_to_text(comment_no_body)

    created_bodies: list[dict] = []
    monkeypatch.setattr(sync, "jira_json", lambda base, auth, path, method="GET", body=None: created_bodies.append(body) or {"key": "JA-999"})
    issue = sync.create_issue(
        "https://pegasovich.atlassian.net",
        {},
        "JA",
        {**email, "is_linkedin_message": False, "is_djinni_message": True, "djinni_kind": "recruiter_message", "linkedin_kind": "", "recruiter": "Аліна"},
        event,
    )
    desc_text = sync.adf_to_text(issue["fields"]["description"])
    assert "Email text:" in desc_text
    assert "Could you clarify a few questions?" in desc_text
    assert "old quoted reply" not in desc_text

    long_lines = sync.format_email_body_for_comment("\n".join(f"Line {i}" for i in range(60)))
    assert long_lines[-1] == "[truncated — see Gmail link or PDF for full email]"
    assert len(long_lines) == sync.EMAIL_COMMENT_BODY_MAX_LINES + 1







