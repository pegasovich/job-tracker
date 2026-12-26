"""Rule-based 0-100 job match scorer grounded in the candidate's verified profile."""

from __future__ import annotations

import datetime
import importlib.util
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# Grounded in DEFAULT_RESUME_PROFILE (chrome-extension/background.js) plus skills the
# candidate confirmed directly. Do not add tools or domains that are not verified.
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
        # Confirmed by the candidate on 2026-12-23
        "git",
        "defect_management",
        "exploratory_testing",
        "integration_testing",
        "test_documentation",
        "test_strategy",
    }
)

# Soft skills appear in almost every posting, and business domains describe the employer rather than the work.
NEUTRAL_SKILL_IDS = frozenset(
    {
        "communication",
        "ownership",
        "payments_domain",
        "b2b_saas",
        "gaming_domain",
        "healthcare",
        "retail_ecommerce",
        "regulatory_compliance",
    }
)

# Main stack languages: requiring only ones the candidate lacks is a real mismatch.
_PROGRAMMING_LANGUAGE_IDS = frozenset(
    {"python", "java", "javascript", "typescript", "csharp", "dotnet", "kotlin", "go", "swift"}
)
OPTIONAL_SKILL_WEIGHT = 0.25
# Neutral evidence added to every posting, so one or two matches do not look like a perfect fit.
NEUTRAL_EVIDENCE_WEIGHT = 1
APPLY_THRESHOLD = 70

# Scrapers flatten descriptions to one line, so section headings are found inside the text.
# A match counts as a heading only when it is capitalized or followed by a colon.
_SECTION_HEADING_RE = re.compile(
    r"(?P<optional>\b(?:nice[- ]to[- ]haves?|good[- ]to[- ]have|bonus\s+(?:points|skills)|"
    r"(?:preferred|desirable|desired|optional|additional)\s+(?:skills|qualifications|experience|requirements)|"
    r"(?:would|will)\s+be\s+(?:a\s+)?plus|буде\s+(?:перевагою|плюсом)|будет\s+(?:преимуществом|плюсом)|"
    r"бажано|желательно)\b)"
    r"|(?P<core>\b(?:(?:key\s+|minimum\s+|basic\s+|job\s+)?(?:requirements|qualifications|responsibilities)"
    r"(?!\s+(?:analysis|gathering|engineering|management|traceability|review))|"
    r"must[- ]haves?|required\s+(?:skills|qualifications|experience)|"
    r"what\s+you(?:['’]ll|\s+will)?\s+(?:do|need|bring)|your\s+(?:profile|role)|about\s+(?:you|us|the\s+\w+)|"
    r"who\s+you\s+are|(?:what\s+)?we\s+offer|benefits|perks|compensation|how\s+to\s+apply|"
    r"вимоги|требования|обов['’]язки|обязанности|(?:основні\s+|основные\s+)?(?:задачі|задачи)|(?:ми\s+)?пропонуємо|(?:мы\s+)?предлагаем|умови|условия)\b)",
    re.IGNORECASE,
)

# "Docker and Kafka are a plus": only the words just before the marker are optional. A capitalized
# "Experience", "Knowledge", etc. starts the next bullet in a flattened list, so do not reach past it.
_INLINE_OPTIONAL_RE = re.compile(
    r"(?:(?!\s(?-i:Experience|Knowledge|Strong|Solid|Proven|Familiarity|Understanding|Ability|Hands|Proficien|Good)"
    r")[^.;:!?\n•·]){0,60}\b(?:(?:an?|big|strong|huge|definite)\s+(?:plus|bonus|advantage)|nice[- ]to[- ]have|"
    r"preferred|desirable|optional|beneficial|(?:буде|будет)\s+(?:плюсом|перевагою|преимуществом))\b",
    re.IGNORECASE,
)

# A mention of US hours that is not strict enough for the location filter to reject.
_US_HOURS_FLAG_RE = re.compile(
    r"\b(?:hours?|overlap\w*|time\s*zones?|shift)\b[^.;\n]{0,30}"
    r"\b(?:EST|EDT|CST|CDT|PST|PDT|(?:[Ee]astern|[Pp]acific)\s+(?:[Ss]tandard\s+)?[Tt]ime|U\.?S\.?)(?!\w)"
    r"|\b(?:EST|EDT|CST|CDT|PST|PDT|U\.?S\.?)\s+(?:(?:business|working|office|core)\s+)?(?:hours|time\s*zones?|shift|overlap)\b"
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


def _split_core_and_optional(text: str) -> Tuple[str, str]:
    """Split a posting into required text and nice-to-have text."""
    core: List[str] = []
    optional: List[str] = []
    current = core
    position = 0
    for match in _SECTION_HEADING_RE.finditer(text):
        if not (match.group()[0].isupper() or text[match.end():].lstrip().startswith(":")):
            continue
        current.append(text[position:match.start()])
        current = optional if match.group("optional") else core
        position = match.end()
    current.append(text[position:])

    def _move_inline(match: re.Match[str]) -> str:
        optional.append(match.group())
        return "\n"

    core_text = _INLINE_OPTIONAL_RE.sub(_move_inline, "\n".join(core))
    return core_text, "\n".join(optional)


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

    core_text, optional_text = _split_core_and_optional(desc_text)
    core_text = f"{title}\n{core_text}"
    # Required skills come first in both lists, so alerts show the ones that matter.
    matched_core: List[str] = []
    matched_optional: List[str] = []
    missing_core: List[str] = []
    missing_optional: List[str] = []
    core_languages: Dict[str, str] = {}

    for skill_id, skill_name, patterns in _load_compiled_specs():
        if skill_id in NEUTRAL_SKILL_IDS:
            continue
        has_skill = skill_id in CANDIDATE_SKILL_IDS
        if any(pattern.search(core_text) for pattern in patterns):
            (matched_core if has_skill else missing_core).append(skill_name)
            if skill_id in _PROGRAMMING_LANGUAGE_IDS:
                core_languages[skill_id] = skill_name
        elif any(pattern.search(optional_text) for pattern in patterns):
            (matched_optional if has_skill else missing_optional).append(skill_name)
    matched_names = matched_core + matched_optional
    missing_names = missing_core + missing_optional

    title_bonus = 15 if _CORE_QA_TITLE_RE.search(title) else 5
    salary_bonus = 5 if salary else 0
    remote_bonus = 10 if workplace_type == "remote" else 0

    matched_weight = len(matched_core) + OPTIONAL_SKILL_WEIGHT * len(matched_optional)
    total_weight = matched_weight + len(missing_core) + OPTIONAL_SKILL_WEIGHT * len(missing_optional)
    fit = (matched_weight + NEUTRAL_EVIDENCE_WEIGHT / 2) / (total_weight + NEUTRAL_EVIDENCE_WEIGHT)
    raw_score = round(70 * fit) + title_bonus + salary_bonus + remote_bonus

    flags: List[str] = []
    if workplace_type == "hybrid":
        flags.append("hybrid")
    elif workplace_type == "onsite":
        flags.append("on-site")
    if _CONTRACT_FLAG_RE.search(f"{title} {employment_type} {salary} {desc_text}"):
        flags.append("B2B/contract")
    if salary:
        flags.append("salary stated")
    if len(desc_text.strip()) < 30:
        flags.append("no description")

    penalty = 0
    other_stack = bool(core_languages) and not CANDIDATE_SKILL_IDS.intersection(core_languages)
    if other_stack:
        flags.append(f"stack: {'/'.join(core_languages.values())}")
    if _US_HOURS_FLAG_RE.search(desc_text):
        flags.append("US hours")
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
    if other_stack:
        # Worth a look, but never a clear "Apply".
        score = min(score, APPLY_THRESHOLD - 1)
    if score >= APPLY_THRESHOLD:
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
