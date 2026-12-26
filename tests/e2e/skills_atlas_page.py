"""Page Object Model for the local QA Skills Atlas web viewer."""

from __future__ import annotations

from playwright.sync_api import Locator, Page, expect


class SkillsAtlasPage:
    """Encapsulates locators and user actions for knowledge-base/index.html."""

    def __init__(self, page: Page, base_url: str) -> None:
        self.page = page
        self.base_url = base_url

        # Header stats
        self.stat_vacancies: Locator = page.locator("#stat-vacancies")
        self.stat_skills: Locator = page.locator("#stat-skills")
        self.stat_required: Locator = page.locator("#stat-required")
        self.stat_sources: Locator = page.locator("#stat-sources")
        self.stat_ready: Locator = page.locator("#stat-ready")
        self.visible_count: Locator = page.locator("#visible-count")

        # Filters & search
        self.search_input: Locator = page.locator("#search")
        self.category_buttons: Locator = page.locator("#category-filters .category-button")
        self.sort_select: Locator = page.locator("#sort-select")

        # Graph / list toolbar
        self.graph_panel: Locator = page.locator(".graph-panel")
        self.graph_tab: Locator = page.locator("#graph-tab")
        self.list_tab: Locator = page.locator("#list-tab")
        self.list_view: Locator = page.locator("#list-view")
        self.list_rows: Locator = page.locator("#list-view .skill-row")
        self.list_empty: Locator = page.locator("#list-view .list-empty")
        self.zoom_in_button: Locator = page.locator("#zoom-in")
        self.zoom_out_button: Locator = page.locator("#zoom-out")
        self.zoom_slider: Locator = page.locator("#zoom-slider")
        self.zoom_level: Locator = page.locator("#zoom-level")
        self.reset_view_button: Locator = page.locator("#reset-view")
        self.fullscreen_button: Locator = page.locator("#toggle-fullscreen")

        # Detail panel
        self.detail_content: Locator = page.locator("#detail-content")

    def open(self) -> None:
        self.page.goto(self.base_url, wait_until="domcontentloaded")
        expect(self.stat_vacancies).not_to_have_text("—")
        expect(self.visible_count).not_to_have_text("0")

    def category_button(self, category: str) -> Locator:
        return self.page.locator(f'#category-filters .category-button[data-category="{category}"]')

    def level_checkbox(self, level: str) -> Locator:
        return self.page.locator(f'.check-row input[value="{level}"]')

    def status_filter_button(self, status: str) -> Locator:
        return self.page.locator(f'#status-filters .status-filter-btn[data-status="{status}"]')

    def search_for(self, query: str) -> None:
        self.search_input.fill(query)

    def clear_search(self) -> None:
        self.search_input.fill("")

    def switch_to_list(self) -> None:
        self.list_tab.click()
        expect(self.list_tab).to_have_attribute("aria-selected", "true")
        expect(self.list_view).to_be_visible()

    def switch_to_graph(self) -> None:
        self.graph_tab.click()
        expect(self.graph_tab).to_have_attribute("aria-selected", "true")
        expect(self.list_view).to_be_hidden()

    def visible_skill_count(self) -> int:
        return int(self.visible_count.inner_text().strip())

    def set_zoom_slider(self, percent: int) -> None:
        self.zoom_slider.fill(str(percent))
        self.zoom_slider.dispatch_event("input")

    def current_zoom_percent(self) -> int:
        return int(self.zoom_level.inner_text().strip().rstrip("%"))

    def select_first_list_skill(self) -> str:
        first_row = self.list_rows.first
        skill_id = first_row.get_attribute("data-skill") or ""
        first_row.click()
        return skill_id

    def set_detail_status(self, status: str) -> None:
        self.detail_content.locator(f'[data-set-status="{status}"]').click()
