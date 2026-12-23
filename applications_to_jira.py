"""Create Jira cards for jobs marked "Откликнулся" in Telegram.

Runs after both the Gmail sync and the tracker, so an application that the employer has already
confirmed by email is found here instead of being added twice.
"""

import os
import sys
from typing import Any, Dict, List

import config
import gmail_jira_sync as jira
from database import normalize_company_name
from telegram_responses import ResponseStore

APPLIED_STATUS = "Applied / Waiting"


def find_card(application: Dict[str, Any], issues: List[Dict[str, Any]]) -> Dict[str, Any] | None:
    """Find the card of the same vacancy by its link, or by its company and exact role."""
    url = application["url"]
    companies = (application["company"], normalize_company_name(application["company"]))
    for issue in issues:
        summary = str(issue.get("fields", {}).get("summary", ""))
        if url and url in jira.issue_text(issue).split():
            return issue
        if any(jira.summary_matches_company_role(summary, name, application["title"]) for name in companies):
            return issue
    return None


def create_card(base: str, auth: Dict[str, str], project: str, application: Dict[str, Any]) -> Dict[str, Any]:
    summary = f"{application['company']} — {application['title']}"[:250]
    paragraphs = [
        [jira.text_node(f"Employer: {application['company']}")],
        [jira.text_node(f"Role: {application['title']}")],
        [jira.text_node(f"Marked as applied in Telegram: {application['answered_at'][:10]}")],
    ]
    if application["url"]:
        paragraphs.append([jira.text_node("Vacancy: "), jira.text_node(application["url"], application["url"])])
    fields = {
        "project": {"key": project},
        "issuetype": {"name": "Task"},
        "summary": summary,
        "description": jira.make_adf(paragraphs),
        "labels": ["telegram-applied"],
    }
    created = jira.jira_json(base, auth, "issue", method="POST", body={"fields": fields})
    return {"key": created["key"], "fields": fields}


def sync_applications(store: ResponseStore) -> int:
    """Link every new application to a Jira card and return how many cards were created."""
    applications = store.applications_without_card()
    if not applications:
        return 0
    base, auth = jira.jira_client()
    project = os.environ.get("JIRA_PROJECT_KEY", jira.DEFAULT_PROJECT_KEY).strip()
    issues = jira.fetch_jira_issues(base, auth, project)
    created = 0
    for application in applications:
        issue = find_card(application, issues)
        if issue is None:
            issue = create_card(base, auth, project, application)
            jira.transition_issue(base, auth, issue["key"], APPLIED_STATUS)
            jira.rank_issue_to_top(base, auth, project, issue["key"], issues)
            issues.insert(0, issue)
            created += 1
        store.set_jira_key(application["job_id"], issue["key"])
    return created


def main() -> int:
    try:
        created = sync_applications(ResponseStore(config.JOB_ARCHIVE_FILE, config.TELEGRAM_BOT_TOKEN))
    except (jira.SafeRequestError, RuntimeError) as exc:
        print(f"Could not add Telegram applications to Jira, the next run retries: {exc}")
        return 1
    print(f"Jira cards created from Telegram applications: {created}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
