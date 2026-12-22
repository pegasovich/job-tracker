"""Rule-based 0-100 job match scorer grounded in the candidate's verified profile."""

from __future__ import annotations

import datetime
import importlib.util
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# Strictly grounded in DEFAULT_RESUME_PROFILE (chrome-extension/background.js).
# Do not add tools or domains that are not verified in the candidate's profile.
CANDIDATE_SKILL_IDS = frozenset(
    {
        # Testing
        "manual_testing",
        "functional_testing",
        "regression_testing",
        "e2e_testing",
        "system_testing",
        "ui_testing",
        "web_testing",
        "mobile_testing",
        "cross_browser_testing",
        "accessibility_wcag",
        "performance_testing",
        "contract_testing",
        "test_design",
        "test_planning",
        "root_cause_analysis",
        "test_management_tools",
        "testrail",
        "bdd",
        # Automation
        "test_automation",
        "automation_frameworks",
        "playwright",
        "selenium",
        "pytest",
        "xunit_nunit",
        "ai_testing",
        # Languages
        "python",
        "csharp",
        "dotnet",
        # API & Data
        "api_testing",
        "rest",
        "graphql",
        "postman",
        "openapi",
        "sql",
        "postgresql",
        "mysql",
        "http",
        "distributed_systems",
        "test_data",
        "data_migration",
        # Delivery
        "ci_cd",
        "github_actions",
        "azure_devops",
        "linux",
        # Domains
        "fintech",
        "banking_domain",
        # Collaboration & Experience
        "agile_scrum",
        "english_upper_intermediate",
        "english_intermediate",
        "years_3_plus",
        "years_5_plus",
    }
)

_CORE_QA_TITLE_RE = re.compile(
    r"\b(?:qa|sdet|qe|sqa|aqa|test\s+automation|automation\s+qa|"
    r"quality\s+assurance|quality\s+engineer|software\s+tester)\b",
    re.IGNORECASE,
)

_CONTRACT_FLAG_RE = re.compile(
    r"\b(?:b2b|business[- ]to[- ]business|contract(?:or)?|freelance|daily\s+rate|day\s+rate)\b",
    re.IGNORECASE,
)

_COMPILED_SPECS_CACHE: List[Tuple[str, str, List[re.Pattern[str]]]] | None = None


def _load_compiled_specs() -> List[Tuple[str, str, List[re.Pattern[str]]]]:
    """Load and compile SKILL_SPECS from knowledge-base/skill_taxonomy.py."""
    global _COMPILED_SPECS_CACHE
    if _COMPILED_SPECS_CACHE is not None:
        return _COMPILED_SPECS_CACHE

    taxonomy_path = Path(__file__).parent / "knowledge-base" / "skill_taxonomy.py"
    module_name = "_job_tracker_skill_taxonomy"
    spec = importlib.util.spec_from_file_location(module_name, taxonomy_path)
    if spec is None or spec.loader is None:
        _COMPILED_SPECS_CACHE = []
        return _COMPILED_SPECS_CACHE

    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)

    compiled: List[Tuple[str, str, List[re.Pattern[str]]]] = []
    for skill in getattr(module, "SKILL_SPECS", ()):
        patterns = [re.compile(pat, re.IGNORECASE) for pat in skill.patterns]
        if patterns:
            compiled.append((skill.id, skill.name, patterns))
    _COMPILED_SPECS_CACHE = compiled
    return _COMPILED_SPECS_CACHE


def _compute_age_days(
    job: Dict[str, Any],
    today: Optional[datetime.date] = None,
) -> Optional[int]:
    """Return posting age in days from posted_age_days or posted_date (YYYY-MM-DD)."""
    raw_age = job.get("posted_age_days")
    if isinstance(raw_age, int) and not isinstance(raw_age, bool) and raw_age >= 0:
        return raw_age

    raw_date = str(job.get("posted_date") or "").strip()[:10]
    if not raw_date:
        return None
    try:
        posted = datetime.date.fromisoformat(raw_date)
    except ValueError:
        return None

    ref_date = today if today is not None else datetime.datetime.now(datetime.timezone.utc).date()
    age = (ref_date - posted).days
    return age if age >= 0 else None


def score_job(
    job: Dict[str, Any],
    description: str = "",
    *,
    today: Optional[datetime.date] = None,
) -> Dict[str, Any]:
    """Compute a deterministic 0-100 relevance score, verdict, and breakdown for a job."""
    title = str(job.get("title") or "")
    desc_text = str(description or job.get("description") or "")
    employment_type = str(job.get("employment_type") or "")
    salary = str(job.get("salary") or "").strip()
    workplace_type = str(job.get("workplace_type") or "").strip().lower()

    analysis_text = f"{title}\n{desc_text}".strip()
    matched_names: List[str] = []
    missing_names: List[str] = []

    if analysis_text:
        for skill_id, skill_name, patterns in _load_compiled_specs():
            if any(pattern.search(analysis_text) for pattern in patterns):
                if skill_id in CANDIDATE_SKILL_IDS:
                    matched_names.append(skill_name)
                else:
                    missing_names.append(skill_name)

    title_bonus = 15 if _CORE_QA_TITLE_RE.search(title) else 5
    salary_bonus = 5 if salary else 0
    remote_bonus = 10 if workplace_type == "remote" else 0

    total_found = len(matched_names) + len(missing_names)
    if total_found > 0:
        raw_score = round(70 * len(matched_names) / total_found) + title_bonus + salary_bonus + remote_bonus
    else:
        raw_score = 35 + title_bonus + salary_bonus + remote_bonus

    flags: List[str] = []
    if workplace_type == "hybrid":
        flags.append("hybrid")
    if _CONTRACT_FLAG_RE.search(f"{title} {employment_type} {salary} {desc_text}"):
        flags.append("B2B/contract")
    if salary:
        flags.append("salary stated")
    if len(desc_text.strip()) < 30:
        flags.append("no description")

    penalty = 0
    if job.get("fake_freshness") is True:
        flags.append("fake freshness")
        penalty += 10
    repost_count = job.get("repost_count")
    if isinstance(repost_count, int) and not isinstance(repost_count, bool) and repost_count >= 3:
        flags.append(f"repost x{repost_count}")
        penalty += 5
    reality_class = str(job.get("reality_class") or "").strip().lower()
    if reality_class == "stale":
        flags.append("stale")
    elif reality_class == "likely-evergreen":
        flags.append("evergreen")
        penalty += 5

    age_days = _compute_age_days(job, today=today)
    if age_days is not None:
        if age_days > 30:
            flags.append(f"old ({age_days}d)")
            penalty += 10
        elif age_days <= 3:
            flags.append("fresh")

    score = max(0, min(100, raw_score - penalty))
    if score >= 70:
        verdict = "Apply"
    elif score >= 45:
        verdict = "Consider"
    else:
        verdict = "Skip"

    return {
        "score": int(score),
        "verdict": verdict,
        "age_days": age_days,
        "matched": matched_names[:5],
        "missing": missing_names[:4],
        "flags": flags,
    }
