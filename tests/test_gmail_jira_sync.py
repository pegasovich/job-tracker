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
