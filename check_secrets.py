"""
Fails when a tracked file, or a file inside a tracked ZIP archive, looks like it holds a real secret.

Run by tests.yml. Prints only the file and the kind of secret, never the value.
"""

import io
import re
import subprocess
import sys
import zipfile
from pathlib import Path, PurePosixPath
from typing import List, Tuple

SECRET_PATTERNS = (
    ("Telegram bot token", re.compile(rb"(?<![\w-])\d{8,10}:[A-Za-z0-9_-]{35}(?![\w-])")),
    ("Google API key", re.compile(rb"(?<![\w-])AIza[0-9A-Za-z_-]{35}(?![\w-])")),
    ("Google OAuth client secret", re.compile(rb"GOCSPX-[0-9A-Za-z_-]{20,}")),
    ("Google refresh token", re.compile(rb"(?<![\w/])1//0[0-9A-Za-z_-]{30,}")),
    ("GitHub token", re.compile(rb"(?<!\w)(?:gh[pousr]_[0-9A-Za-z]{36}|github_pat_[0-9A-Za-z_]{60,})")),
    ("Atlassian API token", re.compile(rb"ATATT3[0-9A-Za-z_=-]{50,}")),
    ("private key", re.compile(rb"-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----")),
)
MAX_ARCHIVE_DEPTH = 3


def scan_bytes(name: str, data: bytes, depth: int = 0) -> List[Tuple[str, str]]:
    """Return (file, kind) findings for one file, looking inside ZIP archives."""
    findings = [(name, kind) for kind, pattern in SECRET_PATTERNS if pattern.search(data)]
    if PurePosixPath(name.split("!")[-1]).name == ".env":
        findings.append((name, ".env file"))
    if data[:4] == b"PK\x03\x04" and depth < MAX_ARCHIVE_DEPTH:
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                for info in archive.infolist():
                    if not info.is_dir():
                        findings += scan_bytes(f"{name}!{info.filename}", archive.read(info), depth + 1)
        except (zipfile.BadZipFile, RuntimeError, NotImplementedError):
            findings.append((name, "unreadable archive"))
    return findings


def main() -> int:
    root = Path(__file__).parent
    listing = subprocess.run(["git", "ls-files", "-z"], cwd=root, check=True, capture_output=True).stdout
    findings: List[Tuple[str, str]] = []
    for name in filter(None, listing.decode("utf-8").split("\0")):
        path = root / name
        if path.is_file():
            findings += scan_bytes(name, path.read_bytes())
    for name, kind in findings:
        print(f"{name}: {kind}")
    if findings:
        print("Possible secrets found. Remove them and revoke any that were real.")
        return 1
    print("No secrets found in tracked files.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
