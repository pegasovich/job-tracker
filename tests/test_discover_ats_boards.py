"""Unit tests for the manual discover_ats_boards CLI helper."""

import json

import discover_ats_boards as dab

SAMPLE_CSV = """company_slug,board_slug,board_url,monitor_type,monitor_config,scraper_type,scraper_config
0x,0x-ashby,https://jobs.ashbyhq.com/0x,ashby,"{""token"": ""0x""}",skip,
stripe,stripe-gh,https://job-boards.greenhouse.io/stripe,greenhouse,"{""token"": ""stripe""}",skip,
acme-gh,acme-gh,https://job-boards.greenhouse.io/acme-qa,greenhouse,"{""token"": ""acme-qa""}",skip,
acme-dup,acme-dup,https://job-boards.greenhouse.io/acme-qa,greenhouse,"{""token"": ""ACME-QA""}",skip,
bad-json,bad-json,https://example.com,lever,"{not-valid-json",skip,
empty-tok,empty-tok,https://example.com,workable,"{}",skip,
pin-co,pin-co,https://pin.pinpointhq.com,pinpoint,"{""slug"": ""pin-co""}",skip,
gem-co,gem-co,https://jobs.gem.com/gem-co,gem,"{""token"": ""gem-co""}",skip,
rec-co,rec-co,https://rec.recruitee.com,recruitee,"{""slug"": ""rec-co""}",skip,
beta-sr,beta-sr,https://careers.smartrecruiters.com/BetaCorp,smartrecruiters,"{""slug"": ""BetaCorp""}",skip,
gamma-lv,gamma-lv,https://jobs.lever.co/gamma,lever,"{""token"": ""gamma""}",skip,
"""


def test_parse_board_candidates_filters_existing_invalid_and_unsupported():
    existing = {
        "greenhouse": {"stripe"},
        "lever": set(),
        "ashby": set(),
        "workable": set(),
        "smartrecruiters": set(),
    }
    candidates = dab.parse_board_candidates(SAMPLE_CSV, existing_by_ats=existing)
    pairs = [(c["ats"], c["token"]) for c in candidates]

    assert pairs == [
        ("ashby", "0x"),
        ("greenhouse", "acme-qa"),
        ("smartrecruiters", "BetaCorp"),
        ("lever", "gamma"),
    ]


def test_probe_candidates_respects_limit_handles_errors_and_filters_jobs():
    candidates = [
        {"ats": "ashby", "token": "broken", "company_slug": "broken", "board_url": ""},
        {"ats": "greenhouse", "token": "good-co", "company_slug": "good-co", "board_url": "https://example.com/good"},
        {"ats": "lever", "token": "us-only-co", "company_slug": "us-only-co", "board_url": ""},
        {"ats": "workable", "token": "beyond-limit", "company_slug": "beyond-limit", "board_url": ""},
    ]
    probed = []

    def fake_probe(ats, token):
        probed.append((ats, token))
        if token == "broken":
            raise RuntimeError("HTTP 500")
        if token == "good-co":
            return [
                {"title": "Senior QA Automation Engineer", "location": "Remote Europe"},
                {"title": "Backend Engineer", "location": "Remote Europe"},
                {"title": "QA Engineer", "location": "Remote US"},
            ]
        if token == "us-only-co":
            return [{"title": "SDET", "location": "San Francisco, CA"}]
        return [{"title": "SDET", "location": "Remote Ireland"}]

    verified = dab.probe_candidates(candidates, probe_limit=3, probe_fn=fake_probe)

    assert probed == [
        ("ashby", "broken"),
        ("greenhouse", "good-co"),
        ("lever", "us-only-co"),
    ]
    assert len(verified) == 1
    assert verified[0]["token"] == "good-co"
    assert verified[0]["qa_jobs_found"] == 1
    assert verified[0]["sample_titles"] == ["Senior QA Automation Engineer"]


def test_main_reads_local_csv_and_writes_output_json(tmp_path, monkeypatch):
    csv_file = tmp_path / "boards.csv"
    csv_file.write_text(SAMPLE_CSV, encoding="utf-8")
    out_file = tmp_path / "verified.json"

    monkeypatch.setattr(
        dab,
        "get_existing_company_slugs",
        lambda: {a: set() for a in dab.SUPPORTED_ATS},
    )
    monkeypatch.setattr(
        dab,
        "_default_probe_candidate",
        lambda ats, token: [{"title": "QA Engineer", "location": "Remote Europe"}] if token == "acme-qa" else [],
    )

    rc = dab.main(["--input", str(csv_file), "--probe-limit", "5", "--output", str(out_file)])
    assert rc == 0
    data = json.loads(out_file.read_text(encoding="utf-8"))
    assert len(data) == 1
    assert data[0]["ats"] == "greenhouse"
    assert data[0]["token"] == "acme-qa"
