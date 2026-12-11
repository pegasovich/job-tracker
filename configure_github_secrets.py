"""One-time local setup for Gmail OAuth and Jira credentials in GitHub Secrets.

The refresh token and Jira API token are sent to GitHub CLI over stdin and are
never printed or written to this repository.
"""

from __future__ import annotations

import argparse
import getpass
import http.server
import json
import secrets
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from pathlib import Path
from typing import Any, Sequence


REPO = "pegasovich/job-tracker"
SCOPE = "https://www.googleapis.com/auth/gmail.readonly"


class CallbackHandler(http.server.BaseHTTPRequestHandler):
    def do_GET(self) -> None:  # noqa: N802 - BaseHTTPRequestHandler API name
        parsed = urllib.parse.urlparse(self.path)
        values = urllib.parse.parse_qs(parsed.query)
        self.server.oauth_values = values  # type: ignore[attr-defined]
        body = b"Authorization received. You can return to the terminal and close this tab."
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: Any) -> None:
        return


def request_json(url: str, *, data: bytes | None = None, headers: dict[str, str] | None = None) -> dict[str, Any]:
    request = urllib.request.Request(url, data=data, headers=headers or {})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"Google OAuth request failed with HTTP status {exc.code}") from None
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Google OAuth request failed ({type(exc).__name__})") from None


def exchange_code(client_id: str, client_secret: str, code: str, redirect_uri: str) -> dict[str, Any]:
    form = urllib.parse.urlencode({
        "code": code,
        "client_id": client_id,
        "client_secret": client_secret,
        "redirect_uri": redirect_uri,
        "grant_type": "authorization_code",
    }).encode("ascii")
    return request_json("https://oauth2.googleapis.com/token", data=form, headers={"Content-Type": "application/x-www-form-urlencoded"})


def google_refresh_token(client_path: Path) -> tuple[str, str, str, str]:
    try:
        client_json = json.loads(client_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        raise RuntimeError("Could not read the Google OAuth client JSON file") from None
    client = client_json.get("installed")
    if not isinstance(client, dict) or not client.get("client_id") or not client.get("client_secret"):
        raise RuntimeError("Use a Google OAuth client of type Desktop app (installed)")
    client_id = str(client["client_id"])
    client_secret = str(client["client_secret"])

    server = http.server.HTTPServer(("127.0.0.1", 0), CallbackHandler)
    server.timeout = 300
    port = server.server_address[1]
    redirect_uri = f"http://127.0.0.1:{port}/"
    state = secrets.token_urlsafe(24)
    params = {
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": SCOPE,
        "access_type": "offline",
        "prompt": "consent",
        "state": state,
    }
    authorize_url = "https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode(params)
    print("A browser will open for Gmail read-only authorization.")
    if not webbrowser.open(authorize_url):
        print("Open this authorization URL in your browser:")
        print(authorize_url)
    server.handle_request()
    values = getattr(server, "oauth_values", {})
    server.server_close()
    if values.get("state", [""])[0] != state:
        raise RuntimeError("OAuth state did not match; run setup again")
    if values.get("error"):
        raise RuntimeError("Google did not grant Gmail read-only access")
    code = values.get("code", [""])[0]
    if not code:
        raise RuntimeError("No authorization code received; run setup again")
    tokens = exchange_code(client_id, client_secret, code, redirect_uri)
    refresh = tokens.get("refresh_token")
    access = tokens.get("access_token")
    if not refresh or not access:
        raise RuntimeError("Google did not return an offline refresh token; revoke the app and run setup again")
    profile = request_json(
        "https://gmail.googleapis.com/gmail/v1/users/me/profile",
        headers={"Authorization": f"Bearer {access}", "Accept": "application/json"},
    )
    account = str(profile.get("emailAddress", ""))
    if not account:
        raise RuntimeError("Could not verify the authorized Gmail account")
    return client_id, client_secret, str(refresh), account


def gh_secret_set(name: str, value: str, repo: str) -> None:
    process = subprocess.run(
        ["gh", "secret", "set", name, "--repo", repo],
        input=value,
        text=True,
        capture_output=True,
        check=False,
    )
    if process.returncode != 0:
        raise RuntimeError(f"GitHub CLI could not save secret {name}. Confirm `gh auth login` and repository admin access.")


def check_github(repo: str) -> None:
    try:
        result = subprocess.run(["gh", "api", "user"], capture_output=True, text=True, check=False)
    except FileNotFoundError:
        raise RuntimeError("GitHub CLI (gh) is not installed") from None
    if result.returncode != 0:
        raise RuntimeError("GitHub CLI is not authenticated. Run `gh auth login` and then rerun this setup.")
    repo_check = subprocess.run(["gh", "repo", "view", repo, "--json", "name"], capture_output=True, text=True, check=False)
    if repo_check.returncode != 0:
        raise RuntimeError(f"GitHub CLI cannot access {repo}; verify repository access before continuing")


def check_jira(email: str, token: str) -> None:
    import base64

    encoded = base64.b64encode(f"{email}:{token}".encode("utf-8")).decode("ascii")
    request = urllib.request.Request(
        "https://pegasovich.atlassian.net/rest/api/3/myself",
        headers={"Authorization": f"Basic {encoded}", "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            if response.status != 200:
                raise RuntimeError("Jira API credentials could not be verified")
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"Jira API credentials could not be verified (HTTP {exc.code})") from None
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Jira API check failed ({type(exc).__name__})") from None


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Save Gmail and Jira credentials as GitHub repository secrets.")
    parser.add_argument("--google-client-file", required=True, help="Path to the downloaded Desktop OAuth client JSON")
    parser.add_argument("--repo", default=REPO, help=f"GitHub repository (default: {REPO})")
    parser.add_argument("--gmail-email", default="pegasovich@gmail.com", help="Gmail account the sync should read")
    parser.add_argument("--jira-email", default="pegasovich@gmail.com", help="Atlassian account email")
    parser.add_argument(
        "--gmail-only",
        action="store_true",
        help="Update only Gmail OAuth secrets without prompting for or modifying Jira credentials",
    )
    args = parser.parse_args(argv)

    check_github(args.repo)
    jira_token = ""
    if not args.gmail_only:
        jira_token = getpass.getpass("Paste your Atlassian API token (input hidden): ").strip()
        if not jira_token:
            raise RuntimeError("Jira API token is required")
        check_jira(args.jira_email, jira_token)
    client_id, client_secret, refresh_token, gmail_account = google_refresh_token(Path(args.google_client_file).expanduser())
    if gmail_account.casefold() != args.gmail_email.casefold():
        raise RuntimeError(f"Authorized Gmail account does not match --gmail-email ({args.gmail_email})")

    secrets_to_set = {
        "GMAIL_CLIENT_ID": client_id,
        "GMAIL_CLIENT_SECRET": client_secret,
        "GMAIL_REFRESH_TOKEN": refresh_token,
    }
    if not args.gmail_only:
        secrets_to_set["JIRA_EMAIL"] = args.jira_email
        secrets_to_set["JIRA_API_TOKEN"] = jira_token
    for name, value in secrets_to_set.items():
        gh_secret_set(name, value, args.repo)
    print(f"Saved {len(secrets_to_set)} repository secrets to {args.repo}. Secret values were not printed.")
    print("You can now start the scheduled Gmail → Jira workflow from GitHub Actions.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except RuntimeError as exc:
        print(f"Setup stopped: {exc}", file=sys.stderr)
        raise SystemExit(1)
