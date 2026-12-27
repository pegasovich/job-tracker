import json
import sys
from io import BytesIO
from pathlib import Path

import pytest

KB_DIR = Path(__file__).resolve().parent.parent / "knowledge-base"
if str(KB_DIR) not in sys.path:
    sys.path.insert(0, str(KB_DIR))

import build_graph
import skill_taxonomy
import sync_vacancies
from database import JobDatabase
from description_archive import JobDescriptionArchive


def test_build_graph_gmail_privacy_redacts_sensitive_text():
    payload = {
        "sources": [
            {
                "id": "privacy-test",
                "company": "Example Co",
                "title": "QA Engineer",
                "url": "https://jobs.example.com/qa/123",
                "sourceLinks": [
                    {"url": "https://jobs.example.com/qa/123", "label": "vacancy"},
                    {"url": "https://mail.google.com/mail/u/0/#all/private-thread", "label": "email"},
                ],
                "requirements": [
                    {
                        "id": "playwright",
                        "name": "Playwright",
                        "category": "testing",
                        "level": "required",
                        "evidence": "Playwright required. Gmail message ID: private-message-id",
                        "description": "Private email link: https://mail.google.com/mail/u/0/#all/private-thread",
                    },
                    {
                        "id": "python",
                        "name": "Python",
                        "category": "programming",
                        "level": "preferred",
                        "evidence": "Python is preferred.",
                        "description": "",
                    },
                ],
            }
        ]
    }

    graph = build_graph.build_graph(payload)
    serialized = json.dumps(graph, ensure_ascii=False).casefold()

    assert "mail.google.com" not in serialized
    assert "gmail message id:" not in serialized
    assert graph["sources"][0]["requirements"][0]["evidence"] == ""
    assert graph["sources"][0]["requirements"][0]["description"] == ""
    assert graph["sources"][0]["requirements"][1]["evidence"] == "Python is preferred."


def test_sync_vacancies_gmail_privacy_does_not_use_jira_email_text(tmp_path, monkeypatch):
    captured_text = []
    original_extractor = sync_vacancies.extract_requirements_rule_based

    def capture_extractor(text, *args, **kwargs):
        captured_text.append(text)
        return original_extractor(text, *args, **kwargs)

    monkeypatch.setattr(sync_vacancies, "extract_requirements_rule_based", capture_extractor)
    private_jira_description = (
        "Job details copied from an email: Gmail message ID: private-message-id. "
        "Python and Playwright are required. https://mail.google.com/mail/u/0/#all/private-thread "
        "Public posting: https://jobs.example.com/qa/123"
    )
    jira_issue = {
        "key": "JA-900",
        "fields": {
            "summary": "Example Co — QA Automation Engineer",
            "description": {
                "type": "doc",
                "version": 1,
                "content": [{"type": "paragraph", "content": [{"type": "text", "text": private_jira_description}]}],
            },
            "labels": [],
            "comment": {"comments": []},
        },
    }
    output_vacancies = tmp_path / "vacancies.json"
    output_graph = tmp_path / "graph.json"

    sync_vacancies.sync_vacancies(
        jira_issues=[jira_issue],
        seen_db_path=tmp_path / "jobs_seen.db",
        archive_path=tmp_path / "job_descriptions.db",
        output_vacancies=output_vacancies,
        output_graph=output_graph,
        build=True,
    )

    assert captured_text == [""]
    for output_path in (output_vacancies, output_graph):
        serialized = output_path.read_text(encoding="utf-8").casefold()
        assert "mail.google.com" not in serialized
        assert "gmail message id:" not in serialized
    graph = json.loads(output_graph.read_text(encoding="utf-8"))
    assert graph["sources"][0]["requirements"] == []


def test_public_graph_privacy_snapshot_has_no_gmail_thread_references():
    graph = json.loads((KB_DIR / "data" / "graph.json").read_text(encoding="utf-8"))
    serialized = json.dumps(graph, ensure_ascii=False).casefold()

    assert "mail.google.com" not in serialized
    assert "gmail message id:" not in serialized


def test_build_graph_dedupes_duplicate_requirements_within_single_source():
    payload = {
        "meta": {"generatedAt": "2026-12-01"},
        "sources": [
            {
                "id": "padsplit-ja141-ja32",
                "jiraKey": "JA-141",
                "jiraUrl": "https://pegasovich.atlassian.net/browse/JA-141",
                "company": "PadSplit",
                "title": "QA Engineer",
                "url": "https://jobicy.com/jobs/154874?utm_source=test",
                "requirements": [
                    {
                        "id": "communication",
                        "name": "Коммуникация",
                        "category": "collaboration",
                        "level": "mentioned",
                        "evidence": "",
                    },
                    {
                        "id": "communication",
                        "name": "Коммуникация",
                        "category": "collaboration",
                        "level": "required",
                        "evidence": "Strong written and verbal communication required.",
                    },
                ],
            }
        ],
    }

    graph = build_graph.build_graph(payload)
    assert len(graph["sources"]) == 1
    assert len(graph["sources"][0]["requirements"]) == 1
    skill = graph["skills"][0]
    assert skill["sourceCount"] == 1
    assert skill["requiredCount"] == 1
    assert skill["mentionedCount"] == 0
    assert len(skill["sources"]) == 1
    assert skill["sources"][0]["evidence"] == "Strong written and verbal communication required."


def test_skill_taxonomy_normalization_and_rule_based_extraction():
    text = """
    Requirements:
    - 5+ years of experience in test automation with Playwright and Python.
    - Strong API testing (REST API, Swagger / OpenAPI, Postman) and SQL skills.
    Nice to have:
    - Experience with Docker and Kubernetes (k8s).
    About us:
    We use GitHub Actions in our workflow.
    """
    reqs = skill_taxonomy.extract_requirements_rule_based(text, title="Senior QA Automation Engineer")
    by_id = {item["id"]: item for item in reqs}

    assert by_id["playwright"]["level"] == "required"
    assert by_id["python"]["level"] == "required"
    assert by_id["openapi"]["level"] == "required"
    assert by_id["docker"]["level"] == "preferred"
    assert by_id["kubernetes"]["level"] == "preferred"
    assert by_id["github_actions"]["level"] == "mentioned"
    assert "Swagger" in by_id["openapi"]["evidence"]

    alias_norm = skill_taxonomy.normalize_requirement_item(
        {"id": "swagger", "name": "Swagger", "category": "api_data", "level": "required", "evidence": "Swagger docs"}
    )
    assert alias_norm["id"] == "openapi"
    assert alias_norm["name"] == "OpenAPI / Swagger"


def test_skill_taxonomy_gemini_extraction_and_fallback(monkeypatch):
    class FakeResp:
        def __init__(self, payload: dict):
            self._buf = BytesIO(json.dumps(payload).encode("utf-8"))

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            return self._buf.read()

    gemini_payload = {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {
                            "text": json.dumps(
                                [
                                    {
                                        "id": "k8s",
                                        "name": "K8s",
                                        "category": "delivery",
                                        "level": "preferred",
                                        "evidence": "Nice to have: Kubernetes",
                                    }
                                ]
                            )
                        }
                    ]
                }
            }
        ]
    }
    monkeypatch.setattr(skill_taxonomy.urllib.request, "urlopen", lambda req, timeout=35: FakeResp(gemini_payload))
    reqs = skill_taxonomy.extract_requirements_with_gemini(
        "SDET", "Acme", "Nice to have: Kubernetes", api_key="fake-key"
    )
    assert len(reqs) == 1
    assert reqs[0]["id"] == "kubernetes"
    assert reqs[0]["level"] == "preferred"

    def fail_urlopen(req, timeout=35):
        raise TimeoutError("timeout")

    monkeypatch.setattr(skill_taxonomy.urllib.request, "urlopen", fail_urlopen)
    fallback = skill_taxonomy.extract_requirements_with_gemini(
        "SDET", "Acme", "Requirements:\n- Playwright and SQL", api_key="fake-key"
    )
    ids = {r["id"] for r in fallback}
    assert {"playwright", "sql"}.issubset(ids)


def test_sync_vacancies_end_to_end_with_jira_db_and_telegram(tmp_path):
    seen_db_path = tmp_path / "jobs_seen.db"
    db = JobDatabase(str(seen_db_path))
    job_acme = {
        "id": "gh_acme_1",
        "title": "Senior QA Automation Engineer",
        "company": "Acme Cloud",
        "location": "Remote Europe",
        "url": "https://job-boards.greenhouse.io/acme/jobs/101?utm_source=tracker",
        "posted_date": "2026-11-28",
        "keyword": "QA Automation",
    }
    db.add_job(job_acme)
    db.mark_delivered(job_acme, "Full description")

    archive_path = tmp_path / "job_descriptions.db"
    archive = JobDescriptionArchive(archive_path)
    archive.save_job(
        {**job_acme, "source": "Greenhouse"},
        description="Requirements:\n- Playwright, TypeScript, REST API testing\nNice to have:\n- Docker",
        archived_from="tracker",
    )

    # Also seed a LinkedIn vacancy via Telegram export
    tg_export = tmp_path / "result.json"
    tg_export.write_text(
        json.dumps(
            {
                "messages": [
                    {
                        "id": 10,
                        "type": "message",
                        "date": "2026-11-29T09:00:00",
                        "text": [
                            "🎯 Middle SDET\n\n🔵 Источник: LinkedIn\n🏢 Компания: BetaSoft\n📍 Локация: Ireland (Remote)\n"
                            "🏡 Формат: Remote (Удалёнка)\n\n📝 Выжимка:\nPython, pytest, CI/CD, SQL\n\n🔗 ",
                            {
                                "type": "text_link",
                                "text": "Открыть вакансию на LinkedIn",
                                "href": "https://www.linkedin.com/jobs/view/middle-sdet-at-betasoft-4499001122/",
                            },
                        ],
                    }
                ]
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    jira_issues = [
        # Matched via company + role against jobs_seen.db + archive
        {
            "key": "JA-10",
            "fields": {
                "summary": "Acme Cloud — Senior QA Automation Engineer",
                "description": None,
                "labels": [],
                "comment": {"comments": []},
            },
        },
        # Second Jira card pointing directly to the same Acme URL -> merges into jiraRefs
        {
            "key": "JA-11",
            "fields": {
                "summary": "Acme Cloud — QA Automation",
                "description": {
                    "type": "doc",
                    "version": 1,
                    "content": [
                        {
                            "type": "paragraph",
                            "content": [
                                {"type": "text", "text": "Posting: https://job-boards.greenhouse.io/acme/jobs/101"}
                            ],
                        }
                    ],
                },
                "labels": [],
                "comment": {"comments": []},
            },
        },
        # Matched against Telegram export via URL
        {
            "key": "JA-12",
            "fields": {
                "summary": "BetaSoft — Middle SDET (29 Nov 2026)",
                "description": None,
                "labels": ["email-needs-review"],
                "comment": {"comments": []},
            },
        },
        # Recruiter message card without job URL -> skipped
        {
            "key": "JA-13",
            "fields": {
                "summary": "Gamma — QA (LinkedIn: Jane Doe)",
                "description": None,
                "labels": ["linkedin-message"],
                "comment": {"comments": []},
            },
        },
        # Non-QA card -> skipped
        {
            "key": "JA-14",
            "fields": {
                "summary": "Delta — Pharma Manufacturing Quality Specialist",
                "description": None,
                "labels": [],
                "comment": {"comments": []},
            },
        },
    ]

    vacancies_out = tmp_path / "vacancies.json"
    graph_out = tmp_path / "graph.json"

    # Pre-seed a manual dedupeKey to confirm merge preserves curated keys
    vacancies_out.write_text(
        json.dumps(
            {
                "sources": [
                    {
                        "id": "acme-existing",
                        "company": "Acme Cloud",
                        "title": "Senior QA Automation Engineer",
                        "url": "https://job-boards.greenhouse.io/acme/jobs/101",
                        "dedupeKey": "acme-curated-key",
                        "requirements": [],
                    }
                ]
            }
        ),
        encoding="utf-8",
    )

    result = sync_vacancies.sync_vacancies(
        jira_issues=jira_issues,
        seen_db_path=seen_db_path,
        archive_path=archive_path,
        telegram_exports=[tg_export],
        output_vacancies=vacancies_out,
        output_graph=graph_out,
        build=True,
    )

    assert result["stats"]["skipped_messages"] == 1
    assert result["stats"]["skipped_non_qa"] == 1
    assert result["stats"]["qa_candidates"] == 3
    assert result["stats"]["matched_jira_cards"] == 3
    assert result["vacancies_count"] == 2

    vacancies_data = json.loads(vacancies_out.read_text(encoding="utf-8"))
    by_url = {s["url"]: s for s in vacancies_data["sources"]}
    acme_entry = by_url["https://job-boards.greenhouse.io/acme/jobs/101"]
    assert [r["key"] for r in acme_entry["jiraRefs"]] == ["JA-10", "JA-11"]
    assert acme_entry["dedupeKey"] == "acme-curated-key"
    assert acme_entry["roleType"] == "QA Automation"
    assert acme_entry["sourceType"] == "Greenhouse"
    assert {"playwright", "typescript", "api_testing", "docker"}.issubset(
        {r["id"] for r in acme_entry["requirements"]}
    )

    beta_entry = by_url["https://www.linkedin.com/jobs/view/middle-sdet-at-betasoft-4499001122"]
    assert beta_entry["jiraKey"] == "JA-12"
    assert beta_entry["roleType"] == "SDET"
    assert {"python", "pytest", "ci_cd", "sql"}.issubset({r["id"] for r in beta_entry["requirements"]})

    graph_data = json.loads(graph_out.read_text(encoding="utf-8"))
    assert graph_data["meta"]["vacancyCount"] == 2
    assert graph_data["meta"]["requirementCount"] >= 8


def test_sync_vacancies_seeds_from_existing_graph_and_skips_noop_rewrite(tmp_path):
    seen_db_path = tmp_path / "jobs_seen.db"
    db = JobDatabase(str(seen_db_path))
    job_curated = {
        "id": "dou_curated_1",
        "title": "Manual QA Engineer",
        "company": "CuratedTech",
        "location": "Remote",
        "url": "https://jobs.dou.ua/companies/curatedtech/vacancies/500",
        "posted_date": "2026-11-20",
        "keyword": "Manual QA",
    }
    db.add_job(job_curated)

    # Simulate Actions runner where vacancies.json does not exist, only tracked graph.json exists
    vacancies_out = tmp_path / "vacancies.json"
    graph_out = tmp_path / "graph.json"
    archive_path = tmp_path / "job_descriptions.db"

    seed_source = {
        "id": "curatedtech-ja50",
        "jiraKey": "JA-50",
        "jiraUrl": "https://pegasovich.atlassian.net/browse/JA-50",
        "jiraRefs": [{"key": "JA-50", "url": "https://pegasovich.atlassian.net/browse/JA-50"}],
        "company": "CuratedTech",
        "title": "Manual QA Engineer",
        "url": "https://jobs.dou.ua/companies/curatedtech/vacancies/500",
        "sourceLinks": [
            {"url": "https://jobs.dou.ua/companies/curatedtech/vacancies/500", "label": "DOU"},
            {"url": "https://djinni.co/jobs/500-manual-qa", "label": "Djinni"},
        ],
        "dedupeKey": "curatedtech-manual-qa",
        "location": "Remote",
        "roleType": "Manual QA",
        "sourceType": "DOU",
        "requirements": [
            {
                "id": "manual_testing",
                "name": "Ручное тестирование",
                "category": "testing",
                "level": "required",
                "evidence": "Curated manual testing evidence.",
                "description": "",
            },
            {
                "id": "sql",
                "name": "SQL",
                "category": "api_data",
                "level": "preferred",
                "evidence": "Curated SQL evidence.",
                "description": "",
            },
        ],
    }
    seed_graph = build_graph.build_graph(
        {
            "meta": {"generatedAt": "2026-11-25", "coverageNote": "Original snapshot"},
            "sources": [seed_source],
        }
    )
    graph_out.write_text(json.dumps(seed_graph, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # Jira card matches the secondary Djinni link and has NO archived text on the runner
    jira_issues = [
        {
            "key": "JA-50",
            "fields": {
                "summary": "CuratedTech — Manual QA Engineer",
                "description": {
                    "type": "doc",
                    "version": 1,
                    "content": [
                        {
                            "type": "paragraph",
                            "content": [{"type": "text", "text": "https://djinni.co/jobs/500-manual-qa"}],
                        }
                    ],
                },
                "labels": [],
                "comment": {"comments": []},
            },
        }
    ]

    result = sync_vacancies.sync_vacancies(
        jira_issues=jira_issues,
        seen_db_path=seen_db_path,
        archive_path=archive_path,
        output_vacancies=vacancies_out,
        output_graph=graph_out,
        build=True,
    )

    # Curated requirements, dedupeKey, and meta must remain intact (no spurious diff)
    assert result["graph_changed"] is False
    after_graph = json.loads(graph_out.read_text(encoding="utf-8"))
    assert after_graph["meta"]["generatedAt"] == "2026-11-25"
    assert after_graph["meta"]["coverageNote"] == "Original snapshot"
    assert len(after_graph["sources"]) == 1
    assert after_graph["sources"][0]["dedupeKey"] == "curatedtech-manual-qa"
    assert len(after_graph["sources"][0]["requirements"]) == 2


def test_coverage_note_counts_inherited_and_new_qa_cards_and_backfills_linkedin(monkeypatch, tmp_path):
    seen_db_path = tmp_path / "jobs_seen.db"
    archive_path = tmp_path / "job_descriptions.db"
    vacancies_out = tmp_path / "vacancies.json"
    graph_out = tmp_path / "graph.json"

    # Seed 1 inherited vacancy (JA-1) and 1 low-requirement LinkedIn vacancy (JA-2)
    seed_sources = [
        {
            "id": "oldcorp-ja1",
            "jiraKey": "JA-1",
            "jiraUrl": "https://pegasovich.atlassian.net/browse/JA-1",
            "jiraRefs": [{"key": "JA-1", "url": "https://pegasovich.atlassian.net/browse/JA-1"}],
            "company": "OldCorp",
            "title": "QA Engineer",
            "url": "https://jobs.dou.ua/companies/oldcorp/vacancies/1",
            "sourceLinks": [{"url": "https://jobs.dou.ua/companies/oldcorp/vacancies/1", "label": "DOU"}],
            "dedupeKey": "",
            "location": "Remote",
            "roleType": "QA Engineer",
            "sourceType": "DOU",
            "requirements": [
                {"id": "manual_testing", "name": "Ручное тестирование", "category": "testing", "level": "required", "evidence": "Manual", "description": ""},
                {"id": "sql", "name": "SQL", "category": "api_data", "level": "required", "evidence": "SQL", "description": ""},
                {"id": "api_testing", "name": "Тестирование API", "category": "api_data", "level": "required", "evidence": "API", "description": ""},
            ],
        },
        {
            "id": "linkcorp-ja2",
            "jiraKey": "JA-2",
            "jiraUrl": "https://pegasovich.atlassian.net/browse/JA-2",
            "jiraRefs": [{"key": "JA-2", "url": "https://pegasovich.atlassian.net/browse/JA-2"}],
            "company": "LinkCorp",
            "title": "SDET",
            "url": "https://www.linkedin.com/jobs/view/sdet-at-linkcorp-4499887766",
            "sourceLinks": [{"url": "https://www.linkedin.com/jobs/view/sdet-at-linkcorp-4499887766", "label": "LinkedIn"}],
            "dedupeKey": "",
            "location": "Remote",
            "roleType": "SDET",
            "sourceType": "LinkedIn",
            "requirements": [],
        },
    ]
    seed_graph = build_graph.build_graph({"meta": {"generatedAt": "2026-11-25"}, "sources": seed_sources})
    graph_out.write_text(json.dumps(seed_graph, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # Jira has JA-1 (inherited, no URL match in DB), JA-2 (matched to LinkedIn), and JA-3 (unmatched)
    jira_issues = [
        {"key": "JA-1", "fields": {"summary": "OldCorp — QA Engineer", "description": None, "labels": [], "comment": {"comments": []}}},
        {"key": "JA-2", "fields": {"summary": "LinkCorp — SDET", "description": {"type": "doc", "version": 1, "content": [{"type": "paragraph", "content": [{"type": "text", "text": "https://www.linkedin.com/jobs/view/sdet-at-linkcorp-4499887766"}]}]}, "labels": [], "comment": {"comments": []}}},
        {"key": "JA-3", "fields": {"summary": "MissingCo — QA Automation", "description": None, "labels": [], "comment": {"comments": []}}},
    ]

    sample_li_html = (
        '<div class="show-more-less-html__markup"><h3>Requirements</h3><ul>'
        '<li>Playwright and Python</li><li>REST API testing and Docker</li><li>CI/CD with GitHub Actions</li>'
        '</ul></div>'
    )
    monkeypatch.setattr(
        sync_vacancies.LinkedInJobScraper,
        "_make_request",
        lambda self, url, referer="": sample_li_html,
    )

    result = sync_vacancies.sync_vacancies(
        jira_issues=jira_issues,
        seen_db_path=seen_db_path,
        archive_path=archive_path,
        output_vacancies=vacancies_out,
        output_graph=graph_out,
        build=True,
        fetch_missing=True,
        fetch_linkedin=True,
    )

    assert result["covered_qa_keys_count"] == 2
    assert result["missing_qa_keys"] == ["JA-3"]
    assert result["stats"]["fetched_linkedin_pages"] == 1
    assert result["graph_changed"] is True

    updated = json.loads(graph_out.read_text(encoding="utf-8"))
    assert "covered in graph: 2 of 3 QA cards" in updated["meta"]["coverageNote"]
    assert "unlinked: 1" in updated["meta"]["coverageNote"]
    li_src = [s for s in updated["sources"] if s["jiraKey"] == "JA-2"][0]
    assert {"playwright", "python", "docker", "github_actions"}.issubset({r["id"] for r in li_src["requirements"]})


def test_company_similarity_compares_whole_words_only():
    for jira_company, job_company in (
        ("Integrated Home Care Services", "ICE"),
        ("Vision", "iO"),
        ("Applied", "eD group"),
        ("Consulting", "UL Solutions"),
    ):
        assert sync_vacancies._company_similarity(jira_company, job_company) < 0.7, (jira_company, job_company)
    for jira_company, job_company in (
        ("EPAM", "EPAM Systems"),
        ("8 West", "8 West Consulting"),
        ("Characters Connection LTD", "CHARACTERS CONNECTION"),
        ("Core Will Soft", "CoreWillSoft"),
    ):
        assert sync_vacancies._company_similarity(jira_company, job_company) >= 0.7, (jira_company, job_company)


def test_jira_card_is_not_matched_to_company_name_found_inside_a_word():
    own_url = "https://careers.example.com/jobs/1"
    issue = {
        "key": "JA-123",
        "fields": {
            "summary": "Integrated Home Care Services — Software Development Engineer in Test",
            "description": {"type": "doc", "version": 1, "content": [
                {"type": "paragraph", "content": [{"type": "text", "text": own_url}]},
            ]},
            "comment": {"comments": []},
        },
    }
    other_url = "https://www.linkedin.com/jobs/view/software-development-engineer-in-test-at-ice-4488403869"
    records = {
        other_url: {
            "canonical_url": other_url,
            "company": "ICE",
            "title": "Software Development Engineer in Test",
            "delivered": False,
            "description": "",
            "snippet": "",
        },
    }

    matched, public_urls = sync_vacancies.match_jira_issue_to_record(issue, records, {})

    assert matched is None
    assert public_urls == [own_url]


def test_partly_matching_company_name_needs_a_close_role():
    def match(summary, company, title):
        url = "https://www.linkedin.com/jobs/view/1000000001"
        record = {"canonical_url": url, "company": company, "title": title, "delivered": False, "description": "", "snippet": ""}
        issue = {"key": "JA-279", "fields": {"summary": summary, "description": None, "comment": {"comments": []}}}
        return sync_vacancies.match_jira_issue_to_record(issue, {url: record}, {})[0]

    # "Hire" is a whole word of "Hire'in Solutions", but this is another company's job.
    assert match("Hire — Software Test Engineer", "Hire'in Solutions", "Automation Test Engineer/SDET") is None
    assert match("EPAM", "EPAM Systems", "QA Engineer") is None

    assert match("EPAM — QA Engineer", "EPAM Systems", "Senior QA Engineer") is not None
    assert match("Hire'in Solutions — Software Test Engineer", "Hire'in Solutions", "Automation Test Engineer/SDET") is not None


def test_skill_guides_cover_taxonomy_and_graph_skills():
    import subprocess

    guides_path = KB_DIR / "skill_guides.js"
    app_path = KB_DIR / "app.js"
    assert guides_path.exists()
    assert app_path.exists()

    # Syntax-check both JS files via Node
    for js_file in (guides_path, app_path):
        check = subprocess.run(["node", "--check", str(js_file)], capture_output=True, text=True, check=False)
        assert check.returncode == 0, f"JS syntax error in {js_file.name}: {check.stderr}"

    # Evaluate skill_guides.js inside a minimal vm sandbox and export as JSON
    script = (
        "const fs=require('fs'), vm=require('vm');"
        "const ctx={window:{}};"
        f"vm.runInNewContext(fs.readFileSync({json.dumps(str(guides_path))},'utf8'), ctx);"
        "process.stdout.write(JSON.stringify(ctx.window.QA_SKILL_GUIDES));"
    )
    res = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
    guides = json.loads(res.stdout)

    serialized = res.stdout.casefold()
    assert "mail.google.com" not in serialized
    assert "gmail message id:" not in serialized

    spec_ids = {spec.id for spec in skill_taxonomy.SKILL_SPECS}
    missing_specs = sorted(spec_ids - set(guides.keys()))
    assert not missing_specs, f"Missing guides for taxonomy skills: {missing_specs}"

    graph = json.loads((KB_DIR / "data" / "graph.json").read_text(encoding="utf-8"))
    graph_ids = {skill["id"] for skill in graph["skills"]}
    missing_graph = sorted(graph_ids - set(guides.keys()))
    assert not missing_graph, f"Missing guides for graph skills: {missing_graph}"

    for skill_id, guide in guides.items():
        assert isinstance(guide.get("summary"), str) and guide["summary"].strip(), f"Empty summary for {skill_id}"
        assert isinstance(guide.get("mustKnow"), list) and guide["mustKnow"], f"Empty mustKnow for {skill_id}"
        assert isinstance(guide.get("nextLevel"), list) and guide["nextLevel"], f"Empty nextLevel for {skill_id}"
        assert isinstance(guide.get("practice"), list) and guide["practice"], f"Empty practice for {skill_id}"
        for resource in guide.get("resources", []):
            assert resource["url"].startswith("https://"), f"Unsafe resource URL in {skill_id}: {resource['url']}"


def _jira_issue(key, summary, url=""):
    content = [{"type": "paragraph", "content": [{"type": "text", "text": url}]}] if url else []
    return {
        "key": key,
        "fields": {
            "summary": summary,
            "description": {"type": "doc", "version": 1, "content": content},
            "labels": [],
            "comment": {"comments": []},
        },
    }


def _graph_source(key, company, url, title="Software Development Engineer in Test", requirement_ids=()):
    jira_url = f"https://pegasovich.atlassian.net/browse/{key}"
    return {
        "id": f"{company.casefold().replace(' ', '-')}-{key.casefold()}",
        "jiraKey": key,
        "jiraUrl": jira_url,
        "jiraRefs": [{"key": key, "url": jira_url}],
        "company": company,
        "title": title,
        "url": url,
        "sourceLinks": [{"url": url, "label": "LinkedIn"}],
        "dedupeKey": "",
        "location": "Remote",
        "roleType": "SDET",
        "sourceType": "LinkedIn",
        "requirements": [
            {"id": rid, "name": rid, "category": "testing", "level": "required", "evidence": rid, "description": ""}
            for rid in requirement_ids
        ],
    }


def _linkedin_url(job_id):
    return f"https://www.linkedin.com/jobs/view/sdet-{job_id}"


def _linkedin_job(job_id, company, title):
    return {
        "id": job_id, "title": title, "company": company, "location": "Remote",
        "url": _linkedin_url(job_id), "posted_date": "2026-12-20", "keyword": "SDET",
    }


def test_sync_removes_vacancies_attached_to_another_employers_card(tmp_path):
    seen_db_path = tmp_path / "jobs_seen.db"
    graph_out = tmp_path / "graph.json"
    title = "Software Development Engineer in Test"
    JobDatabase(str(seen_db_path)).add_job(_linkedin_job("4488403869", "ICE", title))

    seed_sources = [
        _graph_source("JA-1", "ICE", _linkedin_url("4488403869")),
        _graph_source("JA-2", "Recruiter Client", _linkedin_url("4488403870")),
        _graph_source("JA-3", "Curated Corp", _linkedin_url("4488403871"), requirement_ids=("sql", "python", "docker")),
        _graph_source("JA-4", "Deleted Card Corp", _linkedin_url("4488403872")),
        _graph_source("JA-5", "Reversed Corp", _linkedin_url("4488403873")),
    ]
    graph_out.write_text(
        json.dumps(build_graph.build_graph({"meta": {"generatedAt": "2026-12-20"}, "sources": seed_sources})),
        encoding="utf-8",
    )

    result = sync_vacancies.sync_vacancies(
        jira_issues=[
            _jira_issue("JA-1", f"Integrated Home Care Services — {title}"),
            _jira_issue("JA-2", f"Some Agency — {title}", _linkedin_url("4488403870")),
            _jira_issue("JA-3", f"Unrelated Name — {title}"),
            _jira_issue("JA-5", f"{title} — Reversed Corp"),
        ],
        seen_db_path=seen_db_path,
        archive_path=tmp_path / "job_descriptions.db",
        output_vacancies=tmp_path / "vacancies.json",
        output_graph=graph_out,
    )

    # Kept: linked by URL, curated requirements, card not returned by Jira, employer named after the role.
    urls = {src["url"] for src in json.loads(graph_out.read_text(encoding="utf-8"))["sources"]}
    assert urls == {_linkedin_url(job_id) for job_id in ("4488403870", "4488403871", "4488403872", "4488403873")}
    assert result["removed_companies"] == ["ICE"]


def test_prune_keeps_vacancy_and_drops_only_the_wrong_card():
    source = _graph_source("JA-1", "ICE", _linkedin_url("4488403869"))
    source["jiraRefs"].append({"key": "JA-2", "url": "https://pegasovich.atlassian.net/browse/JA-2"})

    kept, removed = sync_vacancies.prune_mismatched_sources(
        [source], [_jira_issue("JA-1", "Home Services — SDET"), _jira_issue("JA-2", "ICE — SDET")]
    )

    assert removed == []
    assert [ref["key"] for ref in kept[0]["jiraRefs"]] == ["JA-2"]
    assert kept[0]["jiraKey"] == "JA-2"
    assert kept[0]["jiraUrl"].endswith("/JA-2")


def _run_linkedin_sync(tmp_path, companies, **kwargs):
    seen_db_path = tmp_path / "jobs_seen.db"
    db = JobDatabase(str(seen_db_path))
    issues = []
    for index, company in enumerate(companies, start=1):
        db.add_job(_linkedin_job(f"449000000{index}", company, "SDET"))
        issues.append(_jira_issue(f"JA-{index}", f"{company} — SDET", _linkedin_url(f"449000000{index}")))
    return sync_vacancies.sync_vacancies(
        jira_issues=issues,
        seen_db_path=seen_db_path,
        archive_path=tmp_path / "job_descriptions.db",
        output_vacancies=tmp_path / "vacancies.json",
        output_graph=tmp_path / "graph.json",
        fetch_missing=True,
        fetch_linkedin=True,
        **kwargs,
    )


def test_linkedin_fetches_are_capped_and_failed_pages_wait_a_day(monkeypatch, tmp_path):
    requested = []
    monkeypatch.setattr(sync_vacancies.time, "sleep", lambda _seconds: None)
    monkeypatch.setattr(
        sync_vacancies.LinkedInJobScraper,
        "_make_request",
        lambda self, url, referer="": requested.append(url),
    )
    companies = ["Alpha", "Bravo", "Charlie"]

    first = _run_linkedin_sync(tmp_path, companies, max_linkedin_fetches=2)
    assert len(requested) == 2
    assert first["stats"]["failed_fetches"] == 2

    # The next run skips the two pages that just failed and reaches the third one.
    _run_linkedin_sync(tmp_path, companies, max_linkedin_fetches=2)
    assert len(requested) == len(set(requested)) == 3

    _run_linkedin_sync(tmp_path, companies, max_linkedin_fetches=2)
    assert len(requested) == 3


def test_linkedin_rate_limit_stops_the_run_without_counting_as_a_failure(monkeypatch, tmp_path):
    requested = []

    def throttled(self, url, referer=""):
        requested.append(url)
        self.last_hit_rate_limit = True

    monkeypatch.setattr(sync_vacancies.time, "sleep", lambda _seconds: None)
    monkeypatch.setattr(sync_vacancies.LinkedInJobScraper, "_make_request", throttled)

    result = _run_linkedin_sync(tmp_path, ["Alpha", "Bravo"])

    assert len(requested) == 1
    assert result["stats"]["failed_fetches"] == 0
    assert JobDescriptionArchive(tmp_path / "job_descriptions.db").can_retry_fetch(_linkedin_url("4490000001"))


class _FakeJira:
    """In-memory Jira that keeps the comments a sync adds."""

    def __init__(self, monkeypatch, issues):
        self.issues = {issue["key"]: issue for issue in issues}
        self.failing_keys = set()
        self.write_attempts = 0
        jira_sync = sync_vacancies.jira_sync
        monkeypatch.setattr(jira_sync, "jira_client", lambda: ("https://jira.example", {}))
        monkeypatch.setattr(jira_sync, "fetch_jira_issues", lambda *_args: list(self.issues.values()))
        monkeypatch.setattr(jira_sync, "get_issue_comments", lambda _base, _auth, key: self.comments(key))
        monkeypatch.setattr(jira_sync, "jira_json", self.request)

    def comments(self, key):
        return self.issues[key]["fields"]["comment"]["comments"]

    def request(self, _base, _auth, path, *, method="GET", body=None):
        assert method == "POST"
        self.write_attempts += 1
        key = path.split("/")[1]
        if key in self.failing_keys:
            raise sync_vacancies.jira_sync.SafeRequestError("Jira issue comment operation failed")
        self.comments(key).append({"body": body["body"]})
        return {}


_FULL_POSTING = "We need Playwright and Python. " * 40


def _run_text_sync(tmp_path, companies, origins=None, **kwargs):
    """Sync one archived posting per company; `origins` says where each text came from."""
    seen_db_path = tmp_path / "jobs_seen.db"
    db = JobDatabase(str(seen_db_path))
    archive = JobDescriptionArchive(tmp_path / "job_descriptions.db")
    for index, company in enumerate(companies, start=1):
        job = _linkedin_job(f"449000000{index}", company, "SDET")
        db.add_job(job)
        archive.save_job(job, description=_FULL_POSTING, archived_from=(origins or {}).get(company, "tracker"))
    return sync_vacancies.sync_vacancies(
        seen_db_path=seen_db_path,
        archive_path=tmp_path / "job_descriptions.db",
        output_vacancies=tmp_path / "vacancies.json",
        output_graph=tmp_path / "graph.json",
        post_descriptions=True,
        **kwargs,
    )["stats"]


def test_full_vacancy_text_is_added_to_the_card_once(monkeypatch, tmp_path):
    jira = _FakeJira(monkeypatch, [
        _jira_issue("JA-1", "Alpha — SDET", _linkedin_url("4490000001")),
        _jira_issue("JA-2", "Bravo — SDET"),
        _jira_issue("JA-3", "Charlie — SDET", _linkedin_url("4490000003")),
    ])
    companies = ["Alpha", "Bravo", "Charlie"]
    origins = {"Bravo": "linkedin_fetch", "Charlie": "telegram_export"}

    assert _run_text_sync(tmp_path, companies, origins)["description_comments_posted"] == 2

    linked = sync_vacancies.jira_sync.adf_to_text(jira.comments("JA-1")[0]["body"])
    assert linked.startswith(sync_vacancies.jira_sync.VACANCY_TEXT_MARKER)
    assert linked.count("We need Playwright and Python.") == 40
    assert "Check that it is the same job" not in linked
    # This card has no link, so the reader is told that the match is by name.
    assert "Check that it is the same job" in sync_vacancies.jira_sync.adf_to_text(jira.comments("JA-2")[0]["body"])
    # A Telegram export holds only a summary, not the full posting.
    assert jira.comments("JA-3") == []

    assert _run_text_sync(tmp_path, companies, origins)["description_comments_posted"] == 0
    assert len(jira.comments("JA-1")) == len(jira.comments("JA-2")) == 1


def test_vacancy_text_comments_are_capped_and_survive_a_failing_card(monkeypatch, tmp_path):
    companies = ["Alpha", "Bravo", "Charlie"]
    jira = _FakeJira(monkeypatch, [
        _jira_issue(f"JA-{i}", f"{name} — SDET", _linkedin_url(f"449000000{i}"))
        for i, name in enumerate(companies, start=1)
    ])
    jira.failing_keys = {"JA-1"}

    stats = _run_text_sync(tmp_path, companies, max_description_comments=2)

    assert (stats["description_comments_posted"], stats["description_comments_failed"]) == (1, 1)
    assert (tmp_path / "graph.json").exists()


def test_vacancy_text_comments_stop_when_jira_keeps_failing(monkeypatch, tmp_path):
    companies = ["Alpha", "Bravo", "Charlie", "Delta", "Echo"]
    jira = _FakeJira(monkeypatch, [
        _jira_issue(f"JA-{i}", f"{name} — SDET", _linkedin_url(f"449000000{i}"))
        for i, name in enumerate(companies, start=1)
    ])
    jira.failing_keys = set(jira.issues)

    assert _run_text_sync(tmp_path, companies)["description_comments_failed"] == 3
    assert jira.write_attempts == 3


def test_copied_vacancy_text_does_not_link_the_card_or_affect_email_matching():
    source = _graph_source("JA-1", "ICE", _linkedin_url("4488403869"))
    issue = _jira_issue("JA-1", "Home Services — SDET")
    text = "See also https://careers.example.com/jobs/other for Selenium roles."
    issue["fields"]["comment"]["comments"].append({"body": sync_vacancies.build_vacancy_comment(source, text, False)})

    assert sync_vacancies.extract_public_urls_from_jira_issue(issue) == []
    assert "Selenium" not in sync_vacancies.jira_sync.issue_text(issue)
    # A wrongly attached vacancy can still be removed after its text was copied.
    assert sync_vacancies.prune_mismatched_sources([source], [issue]) == ([], ["ICE"])


def test_long_vacancy_text_fits_the_jira_comment_limit():
    source = _graph_source("JA-1", "ICE", _linkedin_url("4488403869"))
    body = sync_vacancies.build_vacancy_comment(source, "Requirement sentence number one. " * 2000, True)
    rendered = sync_vacancies.jira_sync.adf_to_text(body)

    assert len(rendered) < 32_767
    assert "The text is cut here" in rendered
    assert max(len(line) for line in rendered.splitlines()) <= sync_vacancies.VACANCY_PARAGRAPH_CHARS + 50


def test_reading_a_posting_keeps_reviewed_requirements(monkeypatch, tmp_path):
    source = _graph_source("JA-1", "Alpha", _linkedin_url("4490000001"), title="SDET", requirement_ids=("murex", "sql"))
    graph_out = tmp_path / "graph.json"
    graph_out.write_text(
        json.dumps(build_graph.build_graph({"meta": {"generatedAt": "2026-12-20"}, "sources": [source]})),
        encoding="utf-8",
    )
    posting = "<li>Playwright and Python</li><li>SQL and Docker</li><li>REST API testing</li>"
    monkeypatch.setattr(
        sync_vacancies.LinkedInJobScraper,
        "_make_request",
        lambda self, url, referer="": f'<div class="show-more-less-html__markup"><ul>{posting}</ul></div>',
    )

    _run_linkedin_sync(tmp_path, ["Alpha"])

    requirements = json.loads(graph_out.read_text(encoding="utf-8"))["sources"][0]["requirements"]
    ids = [requirement["id"] for requirement in requirements]
    assert {"murex", "sql", "playwright", "python"} <= set(ids)
    assert len(ids) == len(set(ids))
