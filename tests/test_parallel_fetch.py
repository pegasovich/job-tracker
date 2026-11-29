"""Tests for scraper_utils.parallel_fetch_all and shared helpers."""

import time
import threading
from unittest.mock import patch

from greenhouse_scraper import GreenhouseJobScraper
from scraper_utils import parallel_fetch_all, USER_AGENTS
from smartrecruiters_scraper import SmartRecruitersJobScraper


class TestParallelFetchAll:
    """Unit tests for the concurrent fan-out helper."""

    def test_returns_results_in_original_order(self):
        """Results must follow the input key order, not completion order."""
        def fetch(key):
            # Reverse delay so later keys finish first.
            time.sleep(0.05 * (3 - key))
            return key * 10

        results = parallel_fetch_all([0, 1, 2, 3], fetch)
        assert results == [(0, 0), (1, 10), (2, 20), (3, 30)]

    def test_single_key_skips_thread_pool(self):
        """A single key should skip thread-pool overhead."""
        calls = []

        def fetch(key):
            calls.append(threading.current_thread().name)
            return "ok"

        results = parallel_fetch_all(["only"], fetch)
        assert results == [("only", "ok")]
        assert calls == [threading.current_thread().name]

    def test_single_key_exception_returns_none(self):
        """Single-key path must return None on failure just like the pooled path."""
        def fetch(key):
            raise RuntimeError("boom")

        assert parallel_fetch_all(["only"], fetch) == [("only", None)]

    def test_non_positive_max_workers_clamps_safely(self):
        results = parallel_fetch_all(["a", "b"], lambda k: k.upper(), max_workers=0)
        assert results == [("a", "A"), ("b", "B")]

    def test_empty_keys_returns_empty(self):
        assert parallel_fetch_all([], lambda k: k) == []

    def test_failed_fetch_returns_none(self):
        """An exception in fetch_fn should not crash other fetches."""
        def fetch(key):
            if key == "bad":
                raise ConnectionError("boom")
            return f"result-{key}"

        results = parallel_fetch_all(["good", "bad", "also_good"], fetch)
        assert results[0] == ("good", "result-good")
        assert results[1] == ("bad", None)
        assert results[2] == ("also_good", "result-also_good")

    def test_concurrency_actually_happens(self):
        """Multiple keys should run concurrently, not sequentially."""
        active = {"count": 0, "max": 0}
        lock = threading.Lock()

        def fetch(key):
            with lock:
                active["count"] += 1
                active["max"] = max(active["max"], active["count"])
            time.sleep(0.1)
            with lock:
                active["count"] -= 1
            return key

        results = parallel_fetch_all([1, 2, 3, 4], fetch, max_workers=4)
        assert len(results) == 4
        # At least 2 should have been running concurrently.
        assert active["max"] >= 2

    def test_max_workers_caps_concurrency(self):
        """max_workers=1 should force sequential execution."""
        active = {"count": 0, "max": 0}
        lock = threading.Lock()

        def fetch(key):
            with lock:
                active["count"] += 1
                active["max"] = max(active["max"], active["count"])
            time.sleep(0.05)
            with lock:
                active["count"] -= 1
            return key

        parallel_fetch_all([1, 2, 3], fetch, max_workers=1)
        assert active["max"] == 1

    def test_none_results_are_preserved(self):
        """fetch_fn returning None should be passed through, not treated as failure."""
        results = parallel_fetch_all(["a", "b"], lambda k: None)
        assert results == [("a", None), ("b", None)]


class TestSharedUserAgents:
    def test_user_agents_list_is_non_empty(self):
        assert len(USER_AGENTS) >= 3

    def test_user_agents_contain_browser_strings(self):
        for ua in USER_AGENTS:
            assert "Mozilla" in ua


class TestMultiCompanyATSParallelism:
    def test_greenhouse_preserves_company_order_and_isolates_failures(self):
        scraper = GreenhouseJobScraper(companies=["first", "broken", "third"])

        def fake_fetch(company):
            if company == "broken":
                raise ConnectionError("network timeout")
            if company == "first":
                time.sleep(0.05)
            return {
                "jobs": [
                    {
                        "id": f"id-{company}",
                        "title": "Senior QA Engineer",
                        "company_name": company.title(),
                        "location": {"name": "Remote - Europe"},
                        "content": "<p>Fully remote across Europe.</p>",
                    }
                ]
            }

        with patch.object(scraper, "_fetch_company_jobs", side_effect=fake_fetch):
            jobs = scraper.search_jobs(remote_only=True, qa_only=True)

        assert [j["id"] for j in jobs] == ["gh_first_id-first", "gh_third_id-third"]

    def test_smartrecruiters_short_circuits_queries_and_handles_multiple_companies(self):
        scraper = SmartRecruitersJobScraper(companies=["CompA", "CompB"])
        fetched_queries = []

        def fake_postings(company, query="", limit=50):
            fetched_queries.append((company, query))
            if company == "CompA" and query == "QA":
                return [
                    {
                        "id": "job-1",
                        "name": "Senior QA Engineer",
                        "location": {"fullLocation": "Remote, Europe", "country": "ie", "remote": True, "hybrid": False},
                    }
                ]
            return []

        def fake_detail(company, posting_id):
            return {
                "id": posting_id,
                "name": "Senior QA Engineer",
                "company": {"name": company},
                "location": {"fullLocation": "Remote, Europe", "country": "ie", "remote": True, "hybrid": False},
                "jobAd": {"sections": {"jobDescription": {"text": "<p>Remote across Europe.</p>"}}},
            }

        with (
            patch.object(scraper, "_fetch_company_postings", side_effect=fake_postings),
            patch.object(scraper, "_fetch_posting_detail", side_effect=fake_detail),
        ):
            jobs = scraper.search_jobs(
                queries=["QA", "SDET"],
                remote_only=True,
                limit_per_company=1,
                qa_only=True,
            )

        assert [j["id"] for j in jobs] == ["smartrecruiters_CompA_job-1"]
        # CompA reached limit_per_company=1 on "QA", so "SDET" was not queried for CompA.
        assert ("CompA", "QA") in fetched_queries
        assert ("CompA", "SDET") not in fetched_queries
        assert ("CompB", "QA") in fetched_queries
        assert ("CompB", "SDET") in fetched_queries
