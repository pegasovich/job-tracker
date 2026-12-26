"""End-to-end smoke tests for the QA Skills Atlas web viewer (knowledge-base/)."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from playwright.sync_api import Page

    from tests.e2e.skills_atlas_page import SkillsAtlasPage

pytestmark = pytest.mark.e2e
_playwright = pytest.importorskip("playwright.sync_api")
expect = _playwright.expect
from tests.e2e.skills_atlas_page import SkillsAtlasPage  # noqa: E402


def test_atlas_loads_graph_data_without_errors(page: Page, atlas_server_url: str) -> None:
    console_errors: list[str] = []
    page_errors: list[str] = []
    page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
    page.on("pageerror", lambda err: page_errors.append(str(err)))

    atlas = SkillsAtlasPage(page, atlas_server_url)
    atlas.open()

    assert int(atlas.stat_vacancies.inner_text()) > 0
    assert int(atlas.stat_skills.inner_text()) > 0
    assert int(atlas.stat_required.inner_text()) > 0
    assert int(atlas.stat_sources.inner_text()) > 0
    assert atlas.visible_skill_count() > 0
    assert console_errors == []
    assert page_errors == []


def test_search_filters_skills_and_handles_empty_state(atlas_page: SkillsAtlasPage) -> None:
    initial_count = atlas_page.visible_skill_count()
    atlas_page.switch_to_list()

    atlas_page.search_for("Playwright")
    expect(atlas_page.visible_count).not_to_have_text(str(initial_count))
    filtered_count = atlas_page.visible_skill_count()
    assert 0 < filtered_count < initial_count
    expect(atlas_page.list_rows.first).to_contain_text("Playwright")

    atlas_page.search_for("zzzx_nonexistent_skill_999")
    expect(atlas_page.visible_count).to_have_text("0")
    expect(atlas_page.list_empty).to_be_visible()

    atlas_page.clear_search()
    expect(atlas_page.visible_count).to_have_text(str(initial_count))


def test_category_and_level_filters_update_results(atlas_page: SkillsAtlasPage) -> None:
    initial_count = atlas_page.visible_skill_count()

    atlas_page.category_button("automation").click()
    expect(atlas_page.category_button("automation")).to_have_class(re.compile(r"\bselected\b"))
    automation_count = atlas_page.visible_skill_count()
    assert 0 < automation_count < initial_count

    atlas_page.category_button("all").click()
    assert atlas_page.visible_skill_count() == initial_count

    atlas_page.level_checkbox("mentioned").uncheck()
    atlas_page.level_checkbox("preferred").uncheck()
    required_only_count = atlas_page.visible_skill_count()
    assert 0 < required_only_count <= initial_count

    atlas_page.level_checkbox("required").uncheck()
    expect(atlas_page.visible_count).to_have_text("0")


def test_view_tabs_and_sorting_reorder_skill_list(atlas_page: SkillsAtlasPage) -> None:
    atlas_page.switch_to_list()
    atlas_page.sort_select.select_option("name")

    names = [
        atlas_page.list_rows.nth(i).locator("strong").inner_text().lstrip("● ").strip()
        for i in range(min(10, atlas_page.list_rows.count()))
    ]
    assert names == sorted(names, key=str.casefold)

    atlas_page.sort_select.select_option("frequency")
    atlas_page.switch_to_graph()
    expect(atlas_page.graph_tab).to_have_attribute("aria-selected", "true")


def test_zoom_controls_stay_synchronized(atlas_page: SkillsAtlasPage) -> None:
    assert atlas_page.current_zoom_percent() == 100
    expect(atlas_page.zoom_slider).to_have_value("100")

    atlas_page.zoom_in_button.click()
    zoomed_in = atlas_page.current_zoom_percent()
    assert zoomed_in > 100
    expect(atlas_page.zoom_slider).to_have_value(str(zoomed_in))

    atlas_page.set_zoom_slider(250)
    assert atlas_page.current_zoom_percent() == 250
    expect(atlas_page.zoom_level).to_have_text("250%")

    atlas_page.zoom_slider.focus()
    atlas_page.page.keyboard.press("ArrowDown")
    assert atlas_page.current_zoom_percent() == 249

    atlas_page.set_zoom_slider(55)
    assert atlas_page.current_zoom_percent() == 55
    atlas_page.zoom_out_button.click()
    assert atlas_page.current_zoom_percent() == 55
    expect(atlas_page.zoom_slider).to_have_value("55")

    atlas_page.reset_view_button.click()
    assert atlas_page.current_zoom_percent() == 100
    expect(atlas_page.zoom_slider).to_have_value("100")


def test_fullscreen_toggle_button_and_keyboard_shortcuts(atlas_page: SkillsAtlasPage) -> None:
    atlas_page.fullscreen_button.click()
    expect(atlas_page.graph_panel).to_have_class(re.compile(r"\bis-fullscreen\b"))
    expect(atlas_page.fullscreen_button).to_have_attribute("aria-pressed", "true")

    atlas_page.page.keyboard.press("Escape")
    expect(atlas_page.graph_panel).not_to_have_class(re.compile(r"\bis-fullscreen\b"))
    expect(atlas_page.fullscreen_button).to_have_attribute("aria-pressed", "false")

    atlas_page.page.keyboard.press("f")
    expect(atlas_page.graph_panel).to_have_class(re.compile(r"\bis-fullscreen\b"))
    atlas_page.page.keyboard.press("f")
    expect(atlas_page.graph_panel).not_to_have_class(re.compile(r"\bis-fullscreen\b"))


def test_slash_shortcut_focuses_search_and_controls_have_labels(atlas_page: SkillsAtlasPage) -> None:
    atlas_page.page.keyboard.press("/")
    expect(atlas_page.search_input).to_be_focused()

    expect(atlas_page.zoom_in_button).to_have_attribute("aria-label", "Zoom in")
    expect(atlas_page.zoom_out_button).to_have_attribute("aria-label", "Zoom out")
    expect(atlas_page.zoom_slider).to_have_attribute("aria-label", "Zoom level")
    expect(atlas_page.fullscreen_button).to_have_attribute("aria-label", "Fullscreen")
    expect(atlas_page.sort_select).to_have_attribute("aria-label", "Sort skills")


def test_skill_progress_persists_in_local_storage(atlas_page: SkillsAtlasPage) -> None:
    atlas_page.switch_to_list()
    skill_id = atlas_page.select_first_list_skill()
    assert skill_id

    atlas_page.set_detail_status("confident")
    expect(atlas_page.stat_ready).to_have_text("1")

    atlas_page.page.reload(wait_until="domcontentloaded")
    expect(atlas_page.stat_ready).to_have_text("1")

    atlas_page.status_filter_button("confident").click()
    expect(atlas_page.visible_count).to_have_text("1")
    atlas_page.switch_to_list()
    expect(atlas_page.list_rows.first).to_have_attribute("data-skill", skill_id)
