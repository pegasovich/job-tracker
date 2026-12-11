"""Build the private, source-linked requirements graph from vacancy JSON."""

from __future__ import annotations

import argparse
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit


ROOT = Path(__file__).resolve().parent
DEFAULT_INPUT = ROOT / "data" / "vacancies.json"
DEFAULT_OUTPUT = ROOT / "data" / "graph.json"
LEVELS = {"required", "preferred", "mentioned"}
LEVEL_RANK = {"mentioned": 0, "preferred": 1, "required": 2}
TRACKING_PARAMS = {"fbclid", "gclid", "mc_cid", "mc_eid"}
_PRIVATE_GMAIL_TEXT_RE = re.compile(r"mail\.google\.com|\bGmail\s+message\s+ID\s*:", re.IGNORECASE)


def _sanitize_public_value(value):
    """Remove Gmail thread references and message-ID markers at the public graph boundary."""
    if isinstance(value, dict):
        return {key: _sanitize_public_value(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_sanitize_public_value(item) for item in value]
    if isinstance(value, str) and _PRIVATE_GMAIL_TEXT_RE.search(value):
        return ""
    return value


def canonical_url(value: str) -> str:
    parts = urlsplit(str(value or "").strip())
    if parts.scheme not in {"http", "https"} or not parts.netloc:
        return ""
    host = (parts.hostname or "").casefold()
    if host == "mail.google.com" or host.endswith(".google.com") or host.endswith(".atlassian.net"):
        return ""
    query = [(key, val) for key, val in parse_qsl(parts.query, keep_blank_values=True)
             if not key.casefold().startswith("utm_") and key.casefold() not in TRACKING_PARAMS]
    path = parts.path.rstrip("/") or "/"
    return urlunsplit((parts.scheme.casefold(), parts.netloc.casefold(), path, urlencode(query), ""))


def normalized_requirement(item: dict) -> dict:
    required = ("id", "name", "category")
    missing = [key for key in required if not str(item.get(key, "")).strip()]
    if missing:
        raise ValueError(f"Requirement is missing: {', '.join(missing)}")
    level = str(item.get("level", "mentioned")).casefold()
    if level not in LEVELS:
        level = "mentioned"
    return {
        "id": str(item["id"]).strip(),
        "name": str(item["name"]).strip(),
        "category": str(item["category"]).strip(),
        "level": level,
        "evidence": str(item.get("evidence", "")).strip(),
        "description": str(item.get("description", "")).strip(),
    }


def _merge_requirements(existing_list: list[dict], incoming_list: list[dict]) -> list[dict]:
    """Deduplicate requirements by id, keeping the highest priority level and non-empty evidence."""
    merged: list[dict] = []
    by_id: dict[str, dict] = {}
    for item in (*existing_list, *incoming_list):
        current = by_id.get(item["id"])
        if current is None:
            copy_item = dict(item)
            merged.append(copy_item)
            by_id[item["id"]] = copy_item
            continue
        if LEVEL_RANK[item["level"]] > LEVEL_RANK[current["level"]]:
            current["level"] = item["level"]
            if item["evidence"]:
                current["evidence"] = item["evidence"]
        elif not current["evidence"] and item["evidence"]:
            current["evidence"] = item["evidence"]
        if not current["description"] and item["description"]:
            current["description"] = item["description"]
    return merged


def normalize_source(source: dict) -> dict:
    raw_links = source.get("sourceLinks", [])
    raw_links = raw_links if isinstance(raw_links, list) else []
    raw_links = [*raw_links, {"url": source.get("url", ""), "label": source.get("sourceType", "vacancy")}]
    source_links_by_url: dict[str, dict[str, str]] = {}
    for raw_link in raw_links:
        if isinstance(raw_link, str):
            raw_link = {"url": raw_link}
        if not isinstance(raw_link, dict):
            continue
        link = canonical_url(raw_link.get("url", ""))
        if link:
            source_links_by_url.setdefault(link, {
                "url": link,
                "label": str(raw_link.get("label", "")).strip() or str(source.get("sourceType", "vacancy")).strip(),
            })
    source_links = list(source_links_by_url.values())
    url = canonical_url(source.get("url", "")) or (source_links[0]["url"] if source_links else "")
    if not url:
        raise ValueError(f"Vacancy {source.get('id', '(unknown)')} has no safe public http(s) URL")
    required = ("id", "company", "title")
    missing = [key for key in required if not str(source.get(key, "")).strip()]
    if missing:
        raise ValueError(f"Vacancy is missing: {', '.join(missing)}")
    requirements = _merge_requirements([], [normalized_requirement(item) for item in source.get("requirements", [])])
    raw_jira_refs = list(source.get("jiraRefs", [])) if isinstance(source.get("jiraRefs", []), list) else []
    jira_keys = source.get("jiraKeys", [])
    if isinstance(jira_keys, list):
        raw_jira_refs.extend({"key": key} for key in jira_keys if key)
    if source.get("jiraKey") or source.get("jiraUrl"):
        raw_jira_refs.insert(0, {"key": source.get("jiraKey", ""), "url": source.get("jiraUrl", "")})
    refs_by_key: dict[str, dict[str, str]] = {}
    for ref in raw_jira_refs:
        if not isinstance(ref, dict):
            continue
        key = str(ref.get("key", "")).strip()
        link = str(ref.get("url", "")).strip()
        if link and not link.startswith("https://"):
            link = ""
        if key or link:
            refs_by_key[key or link] = {"key": key, "url": link}
    jira_refs = sorted(refs_by_key.values(), key=lambda item: item["key"].casefold())
    jira_key = next((item["key"] for item in jira_refs if item["key"]), "")
    jira_url = next((item["url"] for item in jira_refs if item["url"]), "")
    return {
        "id": str(source["id"]).strip(),
        "jiraKey": jira_key,
        "jiraUrl": jira_url,
        "jiraRefs": jira_refs,
        "company": str(source["company"]).strip(),
        "title": str(source["title"]).strip(),
        "url": url,
        "sourceLinks": source_links,
        "dedupeKey": str(source.get("dedupeKey", "")).strip(),
        "location": str(source.get("location", "")).strip(),
        "roleType": str(source.get("roleType", "")).strip(),
        "sourceType": str(source.get("sourceType", "vacancy")).strip(),
        "requirements": requirements,
    }


def merge_duplicate_sources(sources: list[dict]) -> list[dict]:
    groups: dict[str, dict] = {}
    merged: list[dict] = []
    for source in sources:
        identity = source.get("dedupeKey") or source["url"]
        current = groups.get(identity) or groups.get(source["url"])
        if current is None:
            current = source
            merged.append(current)
        else:
            source_links_by_url = {item["url"]: item for item in current.get("sourceLinks", [])}
            for item in source.get("sourceLinks", []):
                source_links_by_url.setdefault(item["url"], item)
            current["sourceLinks"] = list(source_links_by_url.values())
            refs_by_key: dict[str, dict[str, str]] = {}
            for item in (*current.get("jiraRefs", []), *source.get("jiraRefs", [])):
                key = item.get("key") or item.get("url")
                if not key:
                    continue
                previous = refs_by_key.get(key, {"key": item.get("key", ""), "url": ""})
                if item.get("url"):
                    previous["url"] = item["url"]
                refs_by_key[key] = previous
            current["jiraRefs"] = sorted(refs_by_key.values(), key=lambda item: item["key"].casefold())
            current["jiraKeys"] = [item["key"] for item in current["jiraRefs"] if item["key"]]
            if current["jiraKeys"]:
                current["jiraKey"] = current["jiraKeys"][0]
            first_jira_url = next((item["url"] for item in current["jiraRefs"] if item["url"]), "")
            if first_jira_url:
                current["jiraUrl"] = first_jira_url
            current["requirements"] = _merge_requirements(current["requirements"], source["requirements"])
        groups[identity] = current
        groups[source["url"]] = current
    return merged


def build_graph(payload: dict) -> dict:
    sources = merge_duplicate_sources([normalize_source(item) for item in payload.get("sources", [])])
    aggregate: dict[str, dict] = {}
    for source in sources:
        for requirement in source["requirements"]:
            skill = aggregate.setdefault(requirement["id"], {
                "id": requirement["id"],
                "name": requirement["name"],
                "category": requirement["category"],
                "description": requirement["description"],
                "sources": [],
            })
            if not skill["description"] and requirement["description"]:
                skill["description"] = requirement["description"]
            skill["sources"].append({
                "id": source["id"],
                "jiraKey": source["jiraKey"],
                "level": requirement["level"],
                "evidence": requirement["evidence"],
            })

    skills = []
    for skill in aggregate.values():
        skill["sourceCount"] = len({item["id"] for item in skill["sources"]})
        skill["requiredCount"] = sum(item["level"] == "required" for item in skill["sources"])
        skill["preferredCount"] = sum(item["level"] == "preferred" for item in skill["sources"])
        skill["mentionedCount"] = sum(item["level"] == "mentioned" for item in skill["sources"])
        skills.append(skill)
    skills.sort(key=lambda item: (-item["sourceCount"], item["name"].casefold()))

    generated = str(payload.get("meta", {}).get("generatedAt", "")).strip()
    if not generated:
        generated = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    graph = {
        "meta": {
            "generatedAt": generated,
            "vacancyCount": len(sources),
            "requirementCount": len(skills),
            "coverageNote": str(payload.get("meta", {}).get("coverageNote", "")),
        },
        "sources": sources,
        "skills": skills,
    }
    return _sanitize_public_value(graph)


def main() -> int:
    parser = argparse.ArgumentParser(description="Aggregate source-linked vacancy requirements into a local graph.")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT, help="Private vacancies JSON path")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="Generated graph JSON path")
    args = parser.parse_args()
    payload = json.loads(args.input.read_text(encoding="utf-8"))
    graph = build_graph(payload)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(graph, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Built {len(graph['skills'])} requirements from {len(graph['sources'])} unique vacancy URLs.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
