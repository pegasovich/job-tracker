"""Unit tests for configure_github_secrets CLI helper."""

from __future__ import annotations

import pytest

import configure_github_secrets as cgs


def test_gmail_only_skips_jira_and_updates_only_gmail_secrets(monkeypatch, tmp_path, capsys):
    client_file = tmp_path / "client.json"
    client_file.write_text("{}", encoding="utf-8")

    saved: list[tuple[str, str, str]] = []
    monkeypatch.setattr(cgs, "check_github", lambda repo: None)
    monkeypatch.setattr(
        cgs.getpass,
        "getpass",
        lambda prompt: (_ for _ in ()).throw(AssertionError("getpass must not be called in --gmail-only mode")),
    )
    monkeypatch.setattr(
        cgs,
        "check_jira",
        lambda email, token: (_ for _ in ()).throw(AssertionError("check_jira must not be called in --gmail-only mode")),
    )
    monkeypatch.setattr(
        cgs,
        "google_refresh_token",
        lambda path: ("cid-1", "csec-1", "rtok-1", "dedicated@gmail.com"),
    )
    monkeypatch.setattr(cgs, "gh_secret_set", lambda name, value, repo: saved.append((name, value, repo)))

    rc = cgs.main([
        "--google-client-file",
        str(client_file),
        "--gmail-email",
        "dedicated@gmail.com",
        "--gmail-only",
    ])

    assert rc == 0
    assert saved == [
        ("GMAIL_CLIENT_ID", "cid-1", cgs.REPO),
        ("GMAIL_CLIENT_SECRET", "csec-1", cgs.REPO),
        ("GMAIL_REFRESH_TOKEN", "rtok-1", cgs.REPO),
    ]
    out = capsys.readouterr().out
    assert "Saved 3 repository secrets" in out


def test_default_mode_updates_gmail_and_jira_secrets(monkeypatch, tmp_path):
    client_file = tmp_path / "client.json"
    client_file.write_text("{}", encoding="utf-8")

    saved: list[tuple[str, str, str]] = []
    jira_checked: list[tuple[str, str]] = []
    monkeypatch.setattr(cgs, "check_github", lambda repo: None)
    monkeypatch.setattr(cgs.getpass, "getpass", lambda prompt: "jira-tok-123")
    monkeypatch.setattr(cgs, "check_jira", lambda email, token: jira_checked.append((email, token)))
    monkeypatch.setattr(
        cgs,
        "google_refresh_token",
        lambda path: ("cid-2", "csec-2", "rtok-2", "user@gmail.com"),
    )
    monkeypatch.setattr(cgs, "gh_secret_set", lambda name, value, repo: saved.append((name, value, repo)))

    rc = cgs.main([
        "--google-client-file",
        str(client_file),
        "--gmail-email",
        "user@gmail.com",
        "--jira-email",
        "jira@example.com",
    ])

    assert rc == 0
    assert jira_checked == [("jira@example.com", "jira-tok-123")]
    assert saved == [
        ("GMAIL_CLIENT_ID", "cid-2", cgs.REPO),
        ("GMAIL_CLIENT_SECRET", "csec-2", cgs.REPO),
        ("GMAIL_REFRESH_TOKEN", "rtok-2", cgs.REPO),
        ("JIRA_EMAIL", "jira@example.com", cgs.REPO),
        ("JIRA_API_TOKEN", "jira-tok-123", cgs.REPO),
    ]


def test_gmail_account_mismatch_raises_without_setting_secrets(monkeypatch, tmp_path):
    client_file = tmp_path / "client.json"
    client_file.write_text("{}", encoding="utf-8")

    saved: list[tuple[str, str, str]] = []
    monkeypatch.setattr(cgs, "check_github", lambda repo: None)
    monkeypatch.setattr(
        cgs,
        "google_refresh_token",
        lambda path: ("cid-1", "csec-1", "rtok-1", "wrong@gmail.com"),
    )
    monkeypatch.setattr(cgs, "gh_secret_set", lambda name, value, repo: saved.append((name, value, repo)))

    with pytest.raises(RuntimeError, match="does not match --gmail-email"):
        cgs.main([
            "--google-client-file",
            str(client_file),
            "--gmail-email",
            "expected@gmail.com",
            "--gmail-only",
        ])

    assert saved == []
