"""Canonical QA/SDET skill taxonomy, alias normalization, and requirement extraction."""

from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any

CATEGORIES = (
    "testing",
    "automation",
    "languages",
    "api_data",
    "delivery",
    "domains",
    "collaboration",
    "other",
)

LEVEL_RANK = {"mentioned": 0, "preferred": 1, "required": 2}


@dataclass(frozen=True)
class SkillSpec:
    id: str
    name: str
    category: str
    patterns: tuple[str, ...] = ()
    description: str = ""


# Canonical skill catalog aligned with QA Skills Atlas categories and IDs.
SKILL_SPECS: tuple[SkillSpec, ...] = (
    # --- Testing ---
    SkillSpec("manual_testing", "Ручное тестирование", "testing", (r"\bmanual\s+testing\b", r"\bmanual\s+qa\b", r"\bручн\w+\s+тестирован\w*")),
    SkillSpec("functional_testing", "Функциональное тестирование", "testing", (r"\bfunctional\s+testing\b", r"\bfunctional\s+tests?\b", r"\bфункциональн\w+\s+тестирован\w*")),
    SkillSpec("regression_testing", "Регрессионное тестирование", "testing", (r"\bregression\s+testing\b", r"\bregression\s+suites?\b", r"\bрегрессион\w+\s+тестирован\w*")),
    SkillSpec("integration_testing", "Интеграционное тестирование", "testing", (r"\bintegration\s+testing\b", r"\bintegration\s+tests?\b", r"\bинтеграцион\w+\s+тестирован\w*")),
    SkillSpec("e2e_testing", "End-to-end тестирование", "testing", (r"\bend[- ]to[- ]end\s+test(?:ing|s)?\b", r"\be2e\s+test(?:ing|s)?\b")),
    SkillSpec("smoke_testing", "Smoke-тестирование", "testing", (r"\bsmoke\s+test(?:ing|s)?\b", r"\bsanity\s+test(?:ing|s)?\b")),
    SkillSpec("exploratory_testing", "Исследовательское тестирование", "testing", (r"\bexploratory\s+test(?:ing|s)?\b", r"\bисследовател\w+\s+тестирован\w*")),
    SkillSpec("uat", "UAT", "testing", (r"\buat\b", r"\buser\s+acceptance\s+testing\b")),
    SkillSpec("system_testing", "Системное тестирование", "testing", (r"\bsystem\s+testing\b", r"\bsystem\s+integration\s+testing\b")),
    SkillSpec("ui_testing", "UI-тестирование", "testing", (r"\bui\s+testing\b", r"\bgui\s+testing\b", r"\bfrontend\s+testing\b")),
    SkillSpec("web_testing", "Тестирование веб-приложений", "testing", (r"\bweb\s+(?:app(?:lication)?s?\s+)?testing\b", r"\bweb-based\s+applications?\b")),
    SkillSpec("mobile_testing", "Тестирование iOS и Android", "testing", (r"\bmobile\s+test(?:ing|s)?\b", r"\bios\s+(?:and|&|/)\s+android\b")),
    SkillSpec("cross_browser_testing", "Кроссбраузерное тестирование", "testing", (r"\bcross[- ]browser\b", r"\bcross[- ]platform\s+testing\b")),
    SkillSpec("responsive_testing", "Тестирование адаптивной вёрстки", "testing", (r"\bresponsive\s+(?:design|testing|ui)\b",)),
    SkillSpec("accessibility_wcag", "Доступность и WCAG", "testing", (r"\baccessibility\b", r"\bwcag\b", r"\ba11y\b")),
    SkillSpec("usability_testing", "Usability testing", "testing", (r"\busability\s+testing\b",)),
    SkillSpec("performance_testing", "Тестирование производительности", "testing", (r"\bperformance\s+testing\b", r"\bload\s+testing\b", r"\bstress\s+testing\b")),
    SkillSpec("jmeter", "JMeter", "testing", (r"\bjmeter\b",)),
    SkillSpec("k6", "k6", "testing", (r"\bk6\b",)),
    SkillSpec("gatling", "Gatling", "testing", (r"\bgatling\b",)),
    SkillSpec("security_testing_awareness", "Основы тестирования безопасности", "testing", (r"\bsecurity\s+testing\b", r"\bowasp\b", r"\bvulnerability\s+testing\b")),
    SkillSpec("contract_testing", "Contract testing", "testing", (r"\bcontract\s+testing\b", r"\bpact\b")),
    SkillSpec("test_design", "Тест-дизайн и сценарии", "testing", (r"\btest\s+(?:cases?|scenarios?|design)\b", r"\bтест[- ]?кейс\w*", r"\bтест[- ]?дизайн\w*")),
    SkillSpec("test_planning", "Планирование тестов и покрытие", "testing", (r"\btest\s+plan(?:ning|s)?\b", r"\bпланирован\w+\s+тест\w*")),
    SkillSpec("test_strategy", "Стратегия тестирования", "testing", (r"\btest\s+strateg(?:y|ies)\b", r"\bqa\s+strateg(?:y|ies)\b", r"\bquality\s+strategy\b")),
    SkillSpec("test_documentation", "Тестовая документация", "testing", (r"\btest\s+documentation\b", r"\bchecklists?\b", r"\bтестов\w+\s+документац\w*")),
    SkillSpec("test_coverage", "Тестовое покрытие", "testing", (r"\btest\s+coverage\b", r"\bcode\s+coverage\b")),
    SkillSpec("defect_management", "Дефекты и воспроизведение ошибок", "testing", (r"\bbug\s+(?:reports?|tracking|triage)\b", r"\bdefect\s+(?:management|tracking|reporting)\b", r"\breproduc\w+\s+(?:bugs|issues|defects)\b")),
    SkillSpec("root_cause_analysis", "Анализ первопричин", "testing", (r"\broot[- ]cause\s+analysis\b", r"\brca\b", r"\btroubleshooting\b", r"\bdebugging\b")),
    SkillSpec("test_management_tools", "Bug tracking и test management", "testing", (r"\bjira\b", r"\btest\s+management\b", r"\bbug\s+tracking\b")),
    SkillSpec("testrail", "TestRail", "testing", (r"\btestrail\b",)),
    SkillSpec("xray", "Xray", "testing", (r"\bxray\b",)),
    SkillSpec("zephyr", "Zephyr", "testing", (r"\bzephyr\b",)),
    SkillSpec("qtest", "qTest", "testing", (r"\bqtest\b",)),
    SkillSpec("testomat", "Testomat", "testing", (r"\btestomat(?:\.io)?\b",)),
    SkillSpec("sdlc", "SDLC и методологии тестирования", "testing", (r"\bsdlc\b", r"\bstlc\b", r"\bsoftware\s+development\s+life\s?cycle\b")),
    SkillSpec("bdd", "BDD", "testing", (r"\bbdd\b", r"\bbehavior[- ]driven\b", r"\bgherkin\b")),
    SkillSpec("tdd", "TDD", "testing", (r"\btdd\b", r"\btest[- ]driven\s+development\b")),
    SkillSpec("shift_left", "Shift-left testing", "testing", (r"\bshift[- ]left\b",)),
    SkillSpec("risk_based_testing", "Риск-ориентированное тестирование", "testing", (r"\brisk[- ]based\s+testing\b",)),
    SkillSpec("quality_metrics", "Метрики качества", "testing", (r"\bquality\s+metrics\b", r"\bqa\s+metrics\b", r"\bkpis?\b")),
    SkillSpec("test_reporting", "Отчётность и метрики качества", "testing", (r"\btest\s+report(?:ing|s)?\b", r"\ballure\b")),
    SkillSpec("requirements_analysis", "Анализ требований и спецификаций", "testing", (r"\brequirements?\s+analysis\b", r"\bacceptance\s+criteria\b")),
    SkillSpec("release_validation", "Проверка готовности релиза", "testing", (r"\brelease\s+(?:readiness|validation|sign[- ]off|testing)\b", r"\bgo/no-go\b")),
    SkillSpec("ai_agent_testing", "Тестирование AI-агентов", "testing", (r"\bai\s+agents?\b", r"\bllm\s+agents?\b", r"\bagentic\b")),
    SkillSpec("ai_evaluation", "Оценка качества AI/LLM", "testing", (r"\bllm\s+eval(?:uation)?\b", r"\beval(?:uation)?\s+of\s+(?:ai|llm|models?)\b", r"\brag\b")),

    # --- Automation ---
    SkillSpec("test_automation", "Автоматизация тестирования", "automation", (r"\btest\s+automation\b", r"\bautomated\s+testing\b", r"\bautomated\s+tests?\b", r"\bавтоматизац\w+\s+тестирован\w*")),
    SkillSpec("automation_frameworks", "Фреймворки автоматизации", "automation", (r"\bautomation\s+frameworks?\b", r"\btest\s+frameworks?\b")),
    SkillSpec("playwright", "Playwright", "automation", (r"\bplaywright\b",)),
    SkillSpec("selenium", "Selenium", "automation", (r"\bselenium\b", r"\bwebdriver\b")),
    SkillSpec("cypress", "Cypress", "automation", (r"\bcypress\b",)),
    SkillSpec("pytest", "pytest", "automation", (r"\bpytest\b",)),
    SkillSpec("appium", "Appium", "automation", (r"\bappium\b",)),
    SkillSpec("rest_assured", "RestAssured", "automation", (r"\brest[- ]?assured\b",)),
    SkillSpec("cucumber", "Cucumber", "automation", (r"\bcucumber\b",)),
    SkillSpec("xunit_nunit", "xUnit / NUnit", "automation", (r"\bxunit\b", r"\bnunit\b", r"\bjunit\b")),
    SkillSpec("testng", "TestNG", "automation", (r"\btestng\b",)),
    SkillSpec("robot_framework", "Robot Framework", "automation", (r"\brobot\s+framework\b",)),
    SkillSpec("tosca", "Tricentis Tosca", "automation", (r"\btosca\b",)),
    SkillSpec("maestro", "Maestro mobile automation", "automation", (r"\bmaestro\b",)),
    SkillSpec("browserstack", "BrowserStack", "automation", (r"\bbrowserstack\b", r"\bsauce\s*labs\b")),
    SkillSpec("page_object_model", "Page Object Model", "automation", (r"\bpage\s+object\s+model\b", r"\bpom\b")),
    SkillSpec("ai_testing", "AI-assisted генерация тестов", "automation", (r"\bai[- ]assisted\s+(?:qa|testing)\b", r"\bcopilot\b", r"\bclaude\s+code\b", r"\bcursor\b")),
    SkillSpec("quality_architecture", "Архитектура качества и тестовая платформа", "automation", (r"\btest\s+architecture\b", r"\bquality\s+engineering\b", r"\btest\s+infrastructure\b")),

    # --- Languages ---
    SkillSpec("python", "Python", "languages", (r"\bpython\b",)),
    SkillSpec("java", "Java", "languages", (r"\bjava\b(?!script)",)),
    SkillSpec("javascript", "JavaScript", "languages", (r"\bjavascript\b", r"\bjs\b")),
    SkillSpec("typescript", "TypeScript", "languages", (r"\btypescript\b", r"\bts\b")),
    SkillSpec("csharp", "C#", "languages", (r"\bc#\b", r"\bcsharp\b")),
    SkillSpec("dotnet", ".NET", "languages", (r"(?<!\w)\.net\b", r"\bdotnet\b")),
    SkillSpec("kotlin", "Kotlin", "languages", (r"\bkotlin\b",)),
    SkillSpec("go", "Go", "languages", (r"\bgolang\b", r"\bgo\s+language\b")),
    SkillSpec("nodejs", "Node.js", "languages", (r"\bnode\.?js\b",)),
    SkillSpec("swift", "Swift", "languages", (r"\bswift\b",)),
    SkillSpec("html_css", "HTML и CSS", "languages", (r"\bhtml\b", r"\bcss\b")),

    # --- API & Data ---
    SkillSpec("api_testing", "Тестирование API", "api_data", (r"\bapi\s+testing\b", r"\btesting\s+apis?\b", r"\bbackend\s+apis?\b")),
    SkillSpec("rest", "REST API", "api_data", (r"\brest\s+api\b", r"\brestful\b", r"\brest\b")),
    SkillSpec("graphql", "GraphQL", "api_data", (r"\bgraphql\b",)),
    SkillSpec("postman", "Postman", "api_data", (r"\bpostman\b",)),
    SkillSpec("soapui", "SoapUI", "api_data", (r"\bsoapui\b",)),
    SkillSpec("openapi", "OpenAPI / Swagger", "api_data", (r"\bswagger\b", r"\bopenapi\b")),
    SkillSpec("sql", "SQL", "api_data", (r"\bsql\b",)),
    SkillSpec("postgresql", "PostgreSQL", "api_data", (r"\bpostgres(?:ql)?\b",)),
    SkillSpec("mysql", "MySQL", "api_data", (r"\bmysql\b",)),
    SkillSpec("nosql", "NoSQL", "api_data", (r"\bnosql\b", r"\bmongodb\b", r"\bdynamodb\b", r"\bredis\b")),
    SkillSpec("kafka", "Apache Kafka", "api_data", (r"\bkafka\b",)),
    SkillSpec("rabbitmq", "RabbitMQ", "api_data", (r"\brabbitmq\b",)),
    SkillSpec("json", "JSON", "api_data", (r"\bjson\b",)),
    SkillSpec("xml", "XML", "api_data", (r"\bxml\b",)),
    SkillSpec("http", "HTTP", "api_data", (r"\bhttps?\b", r"\bhttp\s+protocol\b")),
    SkillSpec("browser_devtools", "DevTools браузера", "api_data", (r"\bdevtools\b", r"\bchrome\s+developer\s+tools\b")),
    SkillSpec("microservices", "Микросервисная архитектура", "api_data", (r"\bmicroservices?\b",)),
    SkillSpec("distributed_systems", "Распределённые системы", "api_data", (r"\bdistributed\s+systems?\b",)),
    SkillSpec("backend_testing", "Тестирование backend", "api_data", (r"\bbackend\s+testing\b", r"\bback[- ]end\s+testing\b")),
    SkillSpec("test_data", "Тестовые данные", "api_data", (r"\btest\s+data\b",)),
    SkillSpec("etl_testing", "ETL и тестирование данных", "api_data", (r"\betl\b", r"\bdata\s+warehouse\b")),
    SkillSpec("data_migration", "Миграция и сверка данных", "api_data", (r"\bdata\s+(?:migration|reconciliation)\b",)),
    SkillSpec("oauth_oidc_jwt", "OAuth2, OIDC и JWT", "api_data", (r"\boauth2?\b", r"\boidc\b", r"\bjwt\b")),
    SkillSpec("websockets", "WebSocket и асинхронные API", "api_data", (r"\bwebsockets?\b",)),
    SkillSpec("mcp_integrations", "MCP и интеграции с агентами", "api_data", (r"\bmodel\s+context\s+protocol\b", r"\bmcp\b")),

    # --- Delivery & Infra ---
    SkillSpec("ci_cd", "CI/CD", "delivery", (r"\bci/cd\b", r"\bcontinuous\s+integration\b", r"\bcontinuous\s+delivery\b")),
    SkillSpec("git", "Git", "delivery", (r"\bgit\b(?!hub|lab)",)),
    SkillSpec("github_actions", "GitHub Actions", "delivery", (r"\bgithub\s+actions\b",)),
    SkillSpec("gitlab_ci", "GitLab CI", "delivery", (r"\bgitlab\s*(?:ci|pipelines?)?\b",)),
    SkillSpec("jenkins", "Jenkins", "delivery", (r"\bjenkins\b",)),
    SkillSpec("azure_devops", "Azure DevOps", "delivery", (r"\bazure\s+devops\b", r"\bado\b")),
    SkillSpec("docker", "Docker", "delivery", (r"\bdocker\b", r"\bcontainers?\b")),
    SkillSpec("kubernetes", "Kubernetes", "delivery", (r"\bkubernetes\b", r"\bk8s\b")),
    SkillSpec("aws", "AWS", "delivery", (r"\baws\b", r"\bamazon\s+web\s+services\b")),
    SkillSpec("azure", "Microsoft Azure", "delivery", (r"\bmicrosoft\s+azure\b", r"\bazure\b(?!\s+devops)")),
    SkillSpec("gcp", "Google Cloud Platform", "delivery", (r"\bgcp\b", r"\bgoogle\s+cloud\b")),
    SkillSpec("linux", "Linux", "delivery", (r"\blinux\b", r"\bunix\b", r"\bbash\b")),
    SkillSpec("grafana", "Grafana", "delivery", (r"\bgrafana\b",)),
    SkillSpec("kibana", "Kibana", "delivery", (r"\bkibana\b", r"\belk\b")),
    SkillSpec("sentry", "Sentry", "delivery", (r"\bsentry\b",)),
    SkillSpec("maven", "Maven", "delivery", (r"\bmaven\b", r"\bgradle\b")),
    SkillSpec("terraform", "Terraform", "delivery", (r"\bterraform\b",)),
    SkillSpec("code_review", "Code review", "delivery", (r"\bcode\s+reviews?\b", r"\bpull\s+requests?\b")),

    # --- Domains ---
    SkillSpec("fintech", "FinTech-домен", "domains", (r"\bfintech\b", r"\bfinancial\s+services\b")),
    SkillSpec("banking_domain", "Банковские и финансовые продукты", "domains", (r"\bbanking\b",)),
    SkillSpec("payments_domain", "Платёжные системы и транзакции", "domains", (r"\bpayment\s+(?:systems?|processing|gateways?|flows?)\b",)),
    SkillSpec("b2b_saas", "B2B SaaS", "domains", (r"\bb2b\s+saas\b", r"\bsaas\b")),
    SkillSpec("gaming_domain", "Игровые и iGaming-продукты", "domains", (r"\bigaming\b", r"\bgaming\b", r"\bcasino\b")),
    SkillSpec("healthcare", "Healthcare-домен", "domains", (r"\bhealthcare\b", r"\bhealthtech\b")),
    SkillSpec("retail_ecommerce", "E-commerce и retail systems", "domains", (r"\be-?commerce\b",)),
    SkillSpec("salesforce", "Salesforce", "domains", (r"\bsalesforce\b",)),
    SkillSpec("regulatory_compliance", "Регуляторное соответствие", "domains", (r"\bcompliance\b", r"\bgdpr\b", r"\bpci[- ]dss\b")),

    # --- Collaboration & Languages ---
    SkillSpec("communication", "Коммуникация и сотрудничество", "collaboration", (r"\bcommunication\s+skills?\b", r"\bcross[- ]functional\b", r"\bcollaborat\w+\b")),
    SkillSpec("agile_scrum", "Agile и Scrum", "collaboration", (r"\bagile\b", r"\bscrum\b", r"\bkanban\b")),
    SkillSpec("ownership", "Ownership и самостоятельность", "collaboration", (r"\bownership\b", r"\bself[- ]motivated\b", r"\bautonomous\b")),
    SkillSpec("mentoring", "Наставничество и развитие команды", "collaboration", (r"\bmentor(?:ing|ship)?\b", r"\bcoaching\b")),
    SkillSpec("english_upper_intermediate", "Английский B2+", "collaboration", (r"\b(?:b2|c1|upper[- ]intermediate|fluent\s+english|proficient\s+in\s+english)\b",)),
    SkillSpec("english_intermediate", "Английский B1 / Intermediate", "collaboration", (r"\b(?:b1|intermediate\s+english)\b",)),

    # --- Other ---
    SkillSpec("years_3_plus", "3+ года опыта", "other", (r"\b[34]\+?\s+years?\s+(?:of\s+)?experience\b",)),
    SkillSpec("years_5_plus", "5+ лет опыта", "other", (r"\b[5-9]\+?\s+years?\s+(?:of\s+)?experience\b",)),
    SkillSpec("figma", "Figma и дизайн-макеты", "other", (r"\bfigma\b",)),
)

SKILL_BY_ID: dict[str, SkillSpec] = {spec.id: spec for spec in SKILL_SPECS}

# Canonical alias dictionary to prevent fragmented synonyms in the graph.
SKILL_ALIASES: dict[str, str] = {
    "swagger": "openapi",
    "open_api": "openapi",
    "rest_api": "rest",
    "restful_api": "rest",
    "api_test": "api_testing",
    "k8s": "kubernetes",
    "gh_actions": "github_actions",
    "gitlab": "gitlab_ci",
    "c_sharp": "csharp",
    "dot_net": "dotnet",
    "node": "nodejs",
    "node_js": "nodejs",
    "ms_azure": "azure",
    "ado": "azure_devops",
    "playwright_js": "playwright",
    "playwright_ts": "playwright",
    "selenium_webdriver": "selenium",
    "webdriver": "selenium",
    "junit": "xunit_nunit",
    "nunit": "xunit_nunit",
    "xunit": "xunit_nunit",
    "ci": "ci_cd",
    "cd": "ci_cd",
    "cicd": "ci_cd",
    "postgres": "postgresql",
    "mongodb": "nosql",
    "redis": "nosql",
    "scrum": "agile_scrum",
    "agile": "agile_scrum",
    "kanban": "agile_scrum",
    "jira": "test_management_tools",
    "bug_tracking": "test_management_tools",
    "bug_reporting": "defect_management",
    "test_cases": "test_design",
    "test_scenarios": "test_design",
    "load_testing": "performance_testing",
    "automation_scripting": "automation_frameworks",
    "ui_automation": "ui_testing",
    "cross_functional_communication": "communication",
    "stakeholder_communication": "communication",
    "data_reconciliation": "data_migration",
    "finance_regulatory_reporting": "regulatory_reporting",
    "acceptance_criteria": "requirements_analysis",
    "unix": "linux",
    "bash": "linux",
    "oauth": "oauth_oidc_jwt",
    "oauth2": "oauth_oidc_jwt",
    "jwt": "oauth_oidc_jwt",
    "llm_evaluation": "ai_evaluation",
    "rag_testing": "ai_evaluation",
}

_REQUIRED_SECTION_RE = re.compile(
    r"^(?:requirements?|must\s+have|qualifications?|skills?\s+required|your\s+profile|"
    r"what\s+you\s+bring|what\s+we\s+are\s+looking\s+for|responsibilities|what\s+you['’]ll\s+do|"
    r"требования|обов['’]?язково|вимоги)\b",
    re.IGNORECASE,
)
_PREFERRED_SECTION_RE = re.compile(
    r"^(?:nice\s+to\s+have|preferred|bonus|plus|good\s+to\s+have|desirable|advantage|"
    r"желательно|буде\s+плюсом|додатково)\b",
    re.IGNORECASE,
)
_MENTIONED_SECTION_RE = re.compile(
    r"^(?:about\s+us|about\s+the\s+company|benefits|what\s+we\s+offer|perks|compensation)\b",
    re.IGNORECASE,
)
_INLINE_PREFERRED_RE = re.compile(
    r"\b(?:nice\s+to\s+have|preferred|bonus|plus|optional|desirable|advantage|желательно|плюсом)\b",
    re.IGNORECASE,
)
_INLINE_REQUIRED_RE = re.compile(
    r"\b(?:must\s+have|required|mandatory|essential|proven\s+experience|strong\s+knowledge|обязательно|обов['’]?язково)\b",
    re.IGNORECASE,
)


def canonicalize_skill_id(raw_id: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", str(raw_id or "").strip().casefold()).strip("_")
    return SKILL_ALIASES.get(slug, slug)


def normalize_requirement_item(item: dict[str, Any]) -> dict[str, str]:
    """Normalize a raw extracted requirement dictionary against the canonical taxonomy."""
    canon_id = canonicalize_skill_id(item.get("id", "") or item.get("name", ""))
    if not canon_id:
        raise ValueError("Requirement must have a non-empty id or name")
    spec = SKILL_BY_ID.get(canon_id)
    category = str(item.get("category", "")).strip().casefold()
    if spec is not None:
        name = spec.name
        category = spec.category
    else:
        name = str(item.get("name", "")).strip() or canon_id.replace("_", " ").title()
        if category not in CATEGORIES:
            category = "other"

    level = str(item.get("level", "mentioned")).strip().casefold()
    if level not in LEVEL_RANK:
        level = "mentioned"

    evidence = re.sub(r"\s+", " ", str(item.get("evidence", "") or "")).strip()
    if len(evidence) > 260:
        evidence = evidence[:257].rstrip() + "..."
    return {
        "id": canon_id,
        "name": name,
        "category": category,
        "level": level,
        "evidence": evidence,
        "description": str(item.get("description", "") or "").strip(),
    }


def _dedupe_requirements(items: list[dict[str, str]]) -> list[dict[str, str]]:
    by_id: dict[str, dict[str, str]] = {}
    ordered: list[dict[str, str]] = []
    for item in items:
        existing = by_id.get(item["id"])
        if existing is None:
            copy_item = dict(item)
            by_id[item["id"]] = copy_item
            ordered.append(copy_item)
        else:
            if LEVEL_RANK[item["level"]] > LEVEL_RANK[existing["level"]]:
                existing["level"] = item["level"]
                if item["evidence"]:
                    existing["evidence"] = item["evidence"]
            elif not existing["evidence"] and item["evidence"]:
                existing["evidence"] = item["evidence"]
    return ordered


def _split_evidence_units(text: str) -> list[tuple[str, str]]:
    """Return (section_level, line_text) pairs parsed from job description text."""
    units: list[tuple[str, str]] = []
    current_level = "mentioned"
    for raw_line in str(text or "").replace("\r\n", "\n").split("\n"):
        line = re.sub(r"^[\s•*\-–—\u2022]+", "", raw_line).strip()
        if not line:
            continue
        header_candidate = line.rstrip(":")
        if len(header_candidate) <= 70:
            if _PREFERRED_SECTION_RE.search(header_candidate):
                current_level = "preferred"
                continue
            if _REQUIRED_SECTION_RE.search(header_candidate):
                current_level = "required"
                continue
            if _MENTIONED_SECTION_RE.search(header_candidate):
                current_level = "mentioned"
                continue
        # Split long paragraphs into sentence-sized evidence units
        if len(line) > 240:
            for sentence in re.split(r"(?<=[.!?])\s+", line):
                sentence = sentence.strip()
                if sentence:
                    units.append((current_level, sentence))
        else:
            units.append((current_level, line))
    return units


def extract_requirements_rule_based(text: str, title: str = "") -> list[dict[str, str]]:
    """Deterministically extract canonical QA requirements and factual evidence lines."""
    units = _split_evidence_units(text)
    if title.strip():
        units.insert(0, ("required", title.strip()))

    compiled: list[tuple[SkillSpec, list[re.Pattern[str]]]] = [
        (spec, [re.compile(pat, re.IGNORECASE) for pat in spec.patterns])
        for spec in SKILL_SPECS
        if spec.patterns
    ]

    extracted: list[dict[str, str]] = []
    for section_level, unit in units:
        line_level = section_level
        if _INLINE_PREFERRED_RE.search(unit):
            line_level = "preferred"
        elif _INLINE_REQUIRED_RE.search(unit):
            line_level = "required"

        for spec, regexes in compiled:
            if any(rx.search(unit) for rx in regexes):
                evidence = unit if len(unit) <= 220 else unit[:217].rstrip() + "..."
                extracted.append(
                    normalize_requirement_item(
                        {
                            "id": spec.id,
                            "name": spec.name,
                            "category": spec.category,
                            "level": line_level,
                            "evidence": evidence,
                        }
                    )
                )

    return _dedupe_requirements(extracted)


def build_gemini_extraction_prompt(title: str, company: str, text: str) -> str:
    """Build the single canonical prompt for extracting normalized QA requirements."""
    catalog_lines = ", ".join(f"{s.id} ({s.category})" for s in SKILL_SPECS)
    clipped_text = str(text or "")[:12000]
    return (
        "You extract structured QA/SDET job requirements strictly from the provided vacancy text.\n"
        "Rules:\n"
        "1. Only report skills, tools, languages, testing practices, or domain requirements explicitly stated in the text.\n"
        "2. Do NOT infer or invent unmentioned requirements.\n"
        "3. Prefer matching IDs from this canonical catalog (id (category)): "
        f"{catalog_lines}.\n"
        "4. Valid categories are ONLY: testing, automation, languages, api_data, delivery, domains, collaboration, other.\n"
        "5. Valid levels are ONLY: required, preferred, mentioned (use mentioned when priority is unclear).\n"
        "6. For evidence, provide a short factual paraphrase or quote from the posting (max 180 chars).\n"
        "7. Return ONLY a valid JSON array of objects with keys: id, name, category, level, evidence.\n\n"
        f"Company: {company}\n"
        f"Title: {title}\n"
        f"Posting text:\n{clipped_text}"
    )


def _strip_json_fences(raw: str) -> str:
    cleaned = raw.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    return cleaned.strip()


def extract_requirements_with_gemini(
    title: str,
    company: str,
    text: str,
    api_key: str,
    model: str = "gemini-2.5-flash",
    timeout: int = 35,
) -> list[dict[str, str]]:
    """Extract requirements via Gemini API using the canonical prompt, falling back on error."""
    if not api_key or not text.strip():
        return extract_requirements_rule_based(text, title=title)

    prompt = build_gemini_extraction_prompt(title, company, text)
    endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    payload = json.dumps(
        {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.1, "responseMimeType": "application/json"},
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        endpoint,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "x-goog-api-key": api_key,
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        candidates = data.get("candidates") or []
        parts = candidates[0].get("content", {}).get("parts", []) if candidates else []
        raw_text = "".join(str(p.get("text", "")) for p in parts)
        parsed = json.loads(_strip_json_fences(raw_text))
        if not isinstance(parsed, list):
            return extract_requirements_rule_based(text, title=title)
        normalized: list[dict[str, str]] = []
        for item in parsed:
            if not isinstance(item, dict):
                continue
            try:
                normalized.append(normalize_requirement_item(item))
            except ValueError:
                continue
        return _dedupe_requirements(normalized) or extract_requirements_rule_based(text, title=title)
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, IndexError, KeyError, ValueError):
        return extract_requirements_rule_based(text, title=title)


def infer_role_type(title: str) -> str:
    """Classify a QA/SDET job title into a concise normalized roleType label."""
    low = (title or "").casefold()
    if "sdet" in low or "software engineer in test" in low or "software development engineer in test" in low:
        return "SDET"
    if "lead" in low and ("qa" in low or "quality" in low or "test" in low):
        return "QA Lead"
    if "performance" in low:
        return "Performance QA"
    if "mobile" in low:
        return "Mobile QA"
    if "automation" in low or "automated" in low:
        return "QA Automation"
    if "manual" in low:
        return "Manual QA"
    if "quality engineer" in low:
        return "Quality Engineering"
    if "qa" in low or "test" in low:
        return "QA Engineer"
    return "QA Engineer"


def infer_source_type(url: str, source_hint: str = "") -> str:
    """Determine human-readable sourceType from source metadata or canonical URL host."""
    hint = (source_hint or "").strip()
    if hint:
        low_hint = hint.casefold()
        for label in (
            "LinkedIn", "Djinni", "DOU", "Greenhouse", "Lever", "Ashby",
            "Workable", "SmartRecruiters", "Himalayas", "Jobicy", "Remotive",
            "WeWorkRemotely", "Remote OK", "Arbeitnow", "TechJobs.ie",
            "WorkRemotely.eu", "Working Nomads", "Reperio", "RealTime", "Archer",
        ):
            if label.casefold() in low_hint:
                return label

    low_url = (url or "").casefold()
    host_map = (
        ("linkedin.com", "LinkedIn"),
        ("djinni.co", "Djinni"),
        ("jobs.dou.ua", "DOU"),
        ("dou.ua", "DOU"),
        ("greenhouse.io", "Greenhouse"),
        ("lever.co", "Lever"),
        ("ashbyhq.com", "Ashby"),
        ("workable.com", "Workable"),
        ("smartrecruiters.com", "SmartRecruiters"),
        ("himalayas.app", "Himalayas"),
        ("jobicy.com", "Jobicy"),
        ("remotive.com", "Remotive"),
        ("weworkremotely.com", "WeWorkRemotely"),
        ("remoteok.com", "Remote OK"),
        ("arbeitnow.com", "Arbeitnow"),
        ("techjobs.ie", "TechJobs.ie"),
        ("workremotely.eu", "WorkRemotely.eu"),
        ("workingnomads.com", "Working Nomads"),
        ("reperiohumancapital.com", "Reperio"),
        ("realtime.jobs", "RealTime"),
        ("archer.ie", "Archer"),
        ("indeed.", "Indeed"),
    )
    for token, label in host_map:
        if token in low_url:
            return label
    return hint or "vacancy"
