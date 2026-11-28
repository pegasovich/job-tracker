import json

import gmail_jira_sync as sync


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
