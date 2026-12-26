"""Fixtures for Playwright E2E tests against the local QA Skills Atlas."""

from __future__ import annotations

import functools
import http.server
import re
import socketserver
import threading
from pathlib import Path
from typing import TYPE_CHECKING, Iterator

import pytest

if TYPE_CHECKING:
    from playwright.sync_api import Browser, Page

    from tests.e2e.skills_atlas_page import SkillsAtlasPage

REPO_ROOT = Path(__file__).resolve().parents[2]
KNOWLEDGE_BASE_DIR = REPO_ROOT / "knowledge-base"
ARTIFACTS_DIR = REPO_ROOT / "test-results" / "e2e"


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args) -> None:  # noqa: A002
        return


class _ReusableTCPServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True


def _sanitize_node_id(node_id: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", node_id).strip("_")


@pytest.hookimpl(hookwrapper=True, tryfirst=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    setattr(item, f"rep_{report.when}", report)


@pytest.fixture(scope="session")
def atlas_server_url() -> Iterator[str]:
    handler = functools.partial(_QuietHandler, directory=str(KNOWLEDGE_BASE_DIR))
    with _ReusableTCPServer(("127.0.0.1", 0), handler) as server:
        host, port = server.server_address
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://{host}:{port}/index.html"
        finally:
            server.shutdown()
            thread.join(timeout=5)


@pytest.fixture(scope="session")
def browser() -> Iterator[Browser]:
    from playwright.sync_api import sync_playwright

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        try:
            yield browser
        finally:
            browser.close()


@pytest.fixture()
def page(browser: Browser, request: pytest.FixtureRequest) -> Iterator[Page]:
    context = browser.new_context(viewport={"width": 1280, "height": 860})
    context.tracing.start(screenshots=True, snapshots=True, sources=False)
    page = context.new_page()
    try:
        yield page
    finally:
        rep_call = getattr(request.node, "rep_call", None)
        failed = bool(rep_call and rep_call.failed)
        if failed:
            ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
            safe_name = _sanitize_node_id(request.node.nodeid)
            page.screenshot(path=str(ARTIFACTS_DIR / f"{safe_name}.png"), full_page=True)
            context.tracing.stop(path=str(ARTIFACTS_DIR / f"{safe_name}.zip"))
        else:
            context.tracing.stop()
        context.close()


@pytest.fixture()
def atlas_page(page: Page, atlas_server_url: str) -> SkillsAtlasPage:
    from tests.e2e.skills_atlas_page import SkillsAtlasPage

    atlas = SkillsAtlasPage(page, atlas_server_url)
    atlas.open()
    return atlas
