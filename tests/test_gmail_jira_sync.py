import base64
import json
from datetime import datetime, timezone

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


def test_date_query_excludes_promotions_social_and_covers_all_stages():
    query = sync.date_query(datetime(2026, 11, 1, tzinfo=timezone.utc))

    assert "after:2026/11/01 -in:sent -category:promotions -category:social" in query
    assert '"screening call"' in query
    assert '"technical assessment"' in query
    assert '"formal job offer"' in query
    assert '"unable to move forward"' in query


def test_find_company_uses_word_boundaries_and_ignores_generic_subdomains():
    issues = [{"key": "JA-1", "fields": {"summary": "Wise — QA Engineer"}}]

    assert sync.find_company("Otherwise we proceed with Best Regards.", "jobs@mail.acme.com", issues) == "Acme"
    assert sync.find_company("Application update", "no-reply@us.greenhouse-mail.io", issues) == ""
    assert sync.find_company("Update from Wise hiring team", "talent@wise.com", issues) == "Wise"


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

