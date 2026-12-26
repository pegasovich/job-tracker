"""
Configuration settings for Ireland Remote QA/SDET Job Tracker.
"""

import os
import re
from pathlib import Path

# Load from .env if present
env_path = Path(__file__).parent / ".env"
if env_path.exists():
    try:
        from dotenv import load_dotenv
        load_dotenv(dotenv_path=env_path)
    except ImportError:
        pass

# Telegram configuration
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "").strip()

# Target Search Settings (Ireland plus broad regions open to Irish candidates)
TARGET_LOCATIONS = [
    "Ireland",
    "Europe",
    "Worldwide",
]
# Region order for the single LinkedIn search made per run: Ireland 3, Europe 2, Worldwide 1 of every 6 runs
LINKEDIN_REGION_SCHEDULE = ["Ireland", "Europe", "Ireland", "Worldwide", "Ireland", "Europe"]
REMOTE_ONLY = True  # LinkedIn filter f_WT=2

# LinkedIn Search Time & Sort Settings
LINKEDIN_TIME_FILTER = os.getenv("LINKEDIN_TIME_FILTER", "r86400").strip() or None  # r86400 = Past 24 hours, r604800 = Past 7 days
LINKEDIN_SORT_BY = "DD"          # DD = Most recent (date descending), None = Most relevant
LINKEDIN_SEARCH_LIMIT = int(os.getenv("LINKEDIN_SEARCH_LIMIT", "20"))
LINKEDIN_MAX_PAGES = int(os.getenv("LINKEDIN_MAX_PAGES", "2"))
LINKEDIN_MAX_DETAIL_FETCHES = int(os.getenv("LINKEDIN_MAX_DETAIL_FETCHES", "8"))
LINKEDIN_MAX_RETRIES = int(os.getenv("LINKEDIN_MAX_RETRIES", "1"))
LINKEDIN_RETRY_BASE_WAIT = float(os.getenv("LINKEDIN_RETRY_BASE_WAIT", "10.0"))

# Strict Remote Filters
ALLOW_ONSITE = False
ALLOW_HYBRID = False  # Global hybrid: False = block by default, allowed only for nearby locations

# Allowed locations for hybrid roles (reasonable commute from Cahersiveen, Co. Kerry)
HYBRID_ALLOWED_LOCATIONS = [
    "kerry",
    "county kerry",
    "co. kerry",
    "co kerry",
    "caherciveen",
    "cahirciveen",
    "cahirsiveen",
    "killarney",
    "tralee",
    "kenmare",
    "killorglin",
    "dingle",
    "listowel",
    "castleisland",
    "milltown",
    "iveragh",
    "ring of kerry",
]

# Towns where fully on-site roles are accepted even with ALLOW_ONSITE = False
ONSITE_ALLOWED_TOWNS = ["Tralee", "Killarney"]
_COUNTY_KERRY_ONLY_RE = re.compile(r"^(?:(?:county|co\.?)\s+)?kerry(?:,\s*ireland)?$", re.IGNORECASE)

# Kerry has many pharma and factory employers whose "Quality" roles are not software QA.
_QUALITY_TITLE_RE = re.compile(r"\b(?:quality|qa|qc|validation|qualified\s+person)\b", re.IGNORECASE)
_PLANT_QUALITY_RE = re.compile(
    r"\bc?g[mdl]p\b|\bgxp\b|\bhaccp\b|\bbatch\s+(?:release|records?)\b|\bqualified\s+person\b"
    r"|\bsix\s+sigma\b|\biso\s*(?:13485|22000)\b|\bfood\s+safety\b"
    r"|\b(?:pharmaceutical|medical\s+devices?|food)\s+(?:manufactur\w+|production)\b"
    r"|\bmanufacturing\s+(?:site|plant|facility|activities|operations)\b",
    re.IGNORECASE,
)
_SOFTWARE_TESTING_RE = re.compile(
    r"\bsdet\b|\bsoftware\s+(?:test\w*|qa|quality|development)\b|\btest\s+automation\b|\bautomated\s+test\w*\b"
    r"|\b(?:selenium|playwright|cypress|appium|postman|jmeter|testrail)\b|\bapi\s+test\w*\b",
    re.IGNORECASE,
)


def local_onsite_town(location: str, text: str = "") -> str:
    """Return the allowed on-site town for a job, or "" when it is somewhere else.

    *text* (title and description) counts only when the location names the county without a town.
    """
    source = text if _COUNTY_KERRY_ONLY_RE.match((location or "").strip()) else location
    for town in ONSITE_ALLOWED_TOWNS:
        if re.search(rf"\b{re.escape(town)}\b", source or "", re.IGNORECASE):
            return town
    return ""


_SOFTWARE_QA_TITLE_RE = re.compile(
    r"\b(?:a?qa|sqa|qe|sdet|software|automation|engineer(?:s|ing)?|test\w*)\b", re.IGNORECASE
)
_SOFTWARE_QA_DESC_RE = re.compile(
    r"\b(?:test\s+(?:cases?|plans?|suites?|scenarios?|scripts?|runs?|coverage|strategy)|bug\s+reports?"
    r"|defect\s+track\w*|regression\s+test\w*|manual\s+test\w*|functional\s+test\w*"
    r"|integration\s+test\w*|end[-\s]to[-\s]end\s+test\w*|e2e\s+test\w*|ui\s+test\w*"
    r"|mobile\s+(?:app\s+)?test\w*|web\s+(?:app(?:lication)?\s+)?test\w*|smoke\s+test\w*)\b"
    r"|тестуванн|тест[-\s]?кейс|баг[-\s]?репорт",
    re.IGNORECASE,
)


def is_quality_role_outside_software(title: str, description: str) -> bool:
    """Return True for quality-word titles such as "VIP Quality Specialist" or
    "Quality Control (Affiliate/Support)" whose text never mentions software testing.

    Applies only when *title* contains a quality keyword (leaving adjacent IT Support /
    Integration roles alone) and returns False when *description* is empty.
    """
    if not (description or "").strip():
        return False
    return bool(
        _QUALITY_TITLE_RE.search(title or "")
        and not _SOFTWARE_QA_TITLE_RE.search(title or "")
        and not _SOFTWARE_TESTING_RE.search(description or "")
        and not _SOFTWARE_QA_DESC_RE.search(description or "")
    )


def is_plant_quality_role(title: str, description: str = "") -> bool:
    """Return True for pharma, food or factory quality roles that show no software testing."""
    text = f"{title or ''} {description or ''}"
    return bool(
        _QUALITY_TITLE_RE.search(title or "")
        and _PLANT_QUALITY_RE.search(text)
        and not _SOFTWARE_TESTING_RE.search(text)
    )


# Dedicated hourly LinkedIn pass for Co. Kerry on-site, hybrid and remote roles (f_WT=1,2,3).
# A "County Kerry" search returned only Co. Cork cards (checked 2026-12-23), so search around Killarney:
# 25 miles covers Tralee and Killorglin but not Cork city.
# Runs after the main remote rotation and skips if the main pass hit 429.
ENABLE_LINKEDIN_KERRY_HYBRID = True
LINKEDIN_KERRY_LOCATION = "Killarney, County Kerry, Ireland"
LINKEDIN_KERRY_DISTANCE_MILES = 25
LINKEDIN_KERRY_KEYWORDS = [
    '("QA" OR "Test" OR "Support" OR "UAT" OR "Security")',
]
LINKEDIN_KERRY_TIME_FILTER = "r604800"  # Past 7 days (low local posting volume)
LINKEDIN_KERRY_POLL_INTERVAL_SECONDS = 3600
LINKEDIN_KERRY_LIMIT = 15
LINKEDIN_KERRY_MAX_PAGES = 1
LINKEDIN_KERRY_MAX_DETAIL_FETCHES = 5

# Geo & Region Filters for LinkedIn (кандидат в Ирландии / ЕС)
ENABLE_LINKEDIN_GEO_FILTER = True

# Disallowed countries/regions in job location (e.g. Argentina, Brazil, India, USA)
# Even if marked "Remote", these are domestic remote roles for local residents
LINKEDIN_BLOCKED_LOCATIONS = [
    # Latin America
    "argentina", "brazil", "brasil", "colombia", "mexico", "chile", "peru",
    "uruguay", "paraguay", "venezuela", "ecuador", "bolivia", "costa rica",
    "panama", "guatemala", "el salvador", "honduras", "nicaragua",
    "latam", "latin america", "south america",
    # North America (domestic US/Canada roles)
    "north america", "united states", r"\busa\b", r"\bu\.s\.a?\b", r"\bu\.?s\.?\b", "canada",
    r"\bremote\s*[-–,(/]\s*u\.?s\.?\b",
    r"\bu\.?s\.?\s*[-–,)/]\s*remote\b",
    r"\bus\s+only\b",
    r"\bdomestic\s+u\.?s\.?\b",
    "california", "texas", "new york", "florida", "washington", "colorado", "massachusetts", "illinois",
    "alabama", "alaska", "arizona", "arkansas", "connecticut", "delaware", "georgia", "hawaii",
    "idaho", "indiana", "iowa", "kansas", "kentucky", "louisiana", "maine", "maryland",
    "michigan", "minnesota", "mississippi", "missouri", "montana", "nebraska", "nevada",
    "new hampshire", "new jersey", "new mexico", "north carolina", "north dakota", "ohio",
    "oklahoma", "oregon", "pennsylvania", "rhode island", "south carolina", "south dakota",
    "tennessee", "utah", "vermont", "virginia", "west virginia", "wisconsin", "wyoming",
    # Asia & Pacific
    "india", "pakistan", "bangladesh", "philippines", "vietnam", "indonesia",
    "malaysia", "singapore", "thailand", "china", "japan", "korea", "taiwan",
    "hong kong", "sri lanka", "nepal", "australia", "new zealand", "apac", "asia",
    # Africa
    "nigeria", "kenya", "south africa", "egypt", "ghana", "morocco", "uganda",
    # Middle East
    r"\buae\b", "united arab emirates", "dubai", "saudi arabia", "qatar", "israel", "turkey", "türkiye",
]

# Country codes outside Ireland/EU that represent domestic non-Irish markets in ATS feeds
BLOCKED_DOMESTIC_COUNTRY_CODES = {
    "us", "ca", "in", "br", "mx", "ar", "co", "cl", "pe",
    "au", "nz", "ph", "pk", "bd", "vn", "id", "my", "sg",
    "th", "cn", "jp", "kr", "tw", "hk", "za", "ng", "ke", "eg",
    "ae", "sa", "qa", "il", "tr", "gb", "uk", "kz",
}

# Country names that make a role ineligible when they are named as its only location.
# "us" is left out because lowercased text also contains the pronoun ("About us").
FOREIGN_COUNTRY_NAMES = (
    r'(?:germany|netherlands|romania|united\s+kingdom|uk|great\s+britain|england|scotland|wales|northern\s+ireland'
    r'|poland|france|spain|italy|portugal|sweden|denmark|norway|finland|iceland|austria|switzerland|belgium|luxembourg'
    r'|czechia|czech\s+republic|hungary|bulgaria|croatia|greece|slovakia|slovenia|estonia|latvia|lithuania|cyprus|malta'
    r'|serbia|bosnia|montenegro|albania|north\s+macedonia|moldova|ukraine|georgia|armenia|azerbaijan|kazakhstan'
    r'|usa|united\s+states|canada|mexico|brazil|argentina|colombia|chile|peru|latam|latin\s+america|north\s+america'
    r'|south\s+america|india|pakistan|philippines|vietnam|indonesia|malaysia|singapore|china|japan|australia'
    r'|new\s+zealand|apac|israel|turkey|türkiye|united\s+arab\s+emirates|uae|egypt|morocco|nigeria|kenya|south\s+africa)'
)

# Placed right after "based in", "located in" and similar: skips the block when the place is Ireland,
# an Irish city, Europe, the EU/EEA/EMEA, or a list such as "the UK or Ireland".
_ELIGIBLE_REGION = r'(?:europe|european\s+(?:union|economic\s+area|country|countries)|eu|eea|emea)\b'
_PLACE_LIST = r'[a-z\s,/&()-]{0,120}?'
ELIGIBLE_PLACE_GUARD = (
    r'(?!(?:(?:the|an?|any)\s+)?(?:(?:republic\s+of\s+)?ireland\b|(?:dublin|cork|galway|limerick|waterford|kerry)\b|'
    + _ELIGIBLE_REGION + r')'
    r'|' + _PLACE_LIST + r'(?:[,/&]|\bor\b|\band\b)\s*(?:the\s+)?(?:republic\s+of\s+)?ireland\b'
    r'|' + _PLACE_LIST + r'(?:/|\bor\b)\s*(?:(?:anywhere|elsewhere)\s+(?:else\s+)?in\s+)?(?:the\s+)?' + _ELIGIBLE_REGION
    + r'|(?:the\s+)?(?:uk|united\s+kingdom)\s*(?:and|&)\s*(?:the\s+)?' + _ELIGIBLE_REGION + r')'
)
_WIDER_SCOPE = (
    r'(?:ireland|dublin|cork|galway|limerick|waterford|kerry|europe|european\s+(?:union|economic\s+area)|eu|eea|emea'
    r'|worldwide|global|anywhere)'
)

# US working hours. Ireland is 5 hours ahead of Eastern and 8 ahead of Pacific time, so a few
# hours of overlap with the East Coast is workable but a full US working day is not.
# Descriptions are matched in lowercase, so a bare "us" may be a pronoun: use it only right before "hours".
_US_EAST_CENTRAL_TIME = (
    r'(?:(?:u\.?s\.?\s+)?(?:est|edt|cst|cdt)|(?:eastern|central)\s+(?:standard\s+|daylight\s+)?time|'
    r'u\.?s\.?\s+(?:eastern|central))\b'
)
_US_WEST_TIME = (
    r'(?:(?:u\.?s\.?\s+)?(?:pst|pdt|mst|mdt)|(?:pacific|mountain)\s+(?:standard\s+|daylight\s+)?time|'
    r'u\.?s\.?\s+(?:pacific|mountain))\b'
)
_US_NAMED_TIME = rf'(?:{_US_EAST_CENTRAL_TIME}|{_US_WEST_TIME})'
_US_TIME = rf'(?:{_US_NAMED_TIME}|(?:u\.?s\.?|usa|north\s+american?)(?!\w))'
# The same sentence offers European hours or makes the US hours optional.
_US_HOURS_NOT_STRICT = (
    r'(?![^;\n]{0,60}\b(?:cet|cest|eet|bst|ireland|irish|europe(?:an)?|emea|preferred|ideally|optional|plus|'
    r'(?:gmt|utc)(?!\s*[-−–]\s*\d))\b)'
)
_HOURS_6_PLUS = r'(?:[6-9]|six|seven|eight)\s*\+?\s*(?:hours?|hrs?)'
_HOURS_4_PLUS = r'(?:[4-9]|four|five|six|seven|eight)\s*\+?\s*(?:hours?|hrs?)'
US_WORKING_HOURS_PATTERNS = [
    # "must work US Pacific hours", "required to be available during EST business hours"
    r'\b(?:must|required\s+to|need\s+to|expected\s+to|have\s+to|will|able\s+to|willing\s+to)\s+'
    r'(?:be\s+(?:able|available|willing|online)\s+(?:to\s+)?)?(?:work\s+)?'
    r'(?:(?:in|on|during|within|full|standard|normal|regular|the|a)\s+){0,3}'
    rf'{_US_TIME}\s*(?:(?:business|working|work|office|standard|day)\s+)?(?:hours|shift|schedule|time\s*zone)\b{_US_HOURS_NOT_STRICT}',
    # "Working hours: 9am to 6pm Eastern Time"
    r'\b(?:working\s+hours|work\s+hours|hours\s+of\s+work|work(?:ing)?\s+schedule|shift)\s*(?:are|is|:|-|–)\s*'
    rf'{_US_HOURS_NOT_STRICT}[^;\n]{{0,25}}\d[^;\n]{{0,25}}{_US_NAMED_TIME}{_US_HOURS_NOT_STRICT}',
    # "overlap at least 6 hours with EST", "6+ hours of overlap with Eastern Time" (4+ for the West Coast)
    *(
        pattern
        for hours, zone in ((_HOURS_6_PLUS, _US_EAST_CENTRAL_TIME), (_HOURS_4_PLUS, _US_WEST_TIME))
        for pattern in (
            rf'\boverlap\w*\s+(?:(?:of|by|for|at|least|a|minimum)\s+){{0,4}}{hours}\s+(?:with|in|on)\s+(?:the\s+)?{zone}{_US_HOURS_NOT_STRICT}',
            rf'\b{hours}\s+(?:(?:of|daily)\s+){{0,2}}overlap\w*\s+(?:with|in|on)\s+(?:the\s+)?{zone}{_US_HOURS_NOT_STRICT}',
        )
    ),
]

# Stop-phrases in description indicating regional restriction incompatible with Europe/Ireland
LINKEDIN_DESCRIPTION_STOP_PATTERNS = [
    # "available from: Europe, European Union, EMEA, Germany" (Jobgether template): several region labels in a row are
    # derived from the one European country that follows. "European Union, United Kingdom" or "Europe, Latin America"
    # and lists that go on to a second place are real scopes and pass.
    r'\bavailable\s+from\s*:\s*(?:(?:europe|european\s+union|eu|eea|emea)\s*,\s*){2,}'
    r'(?!usa|united\s+states|canada|mexico|brazil|argentina|colombia|chile|peru|latam|latin|north\s+america|south\s+america'
    r'|india|pakistan|philippines|vietnam|indonesia|malaysia|singapore|china|japan|australia|new\s+zealand|apac)'
    + FOREIGN_COUNTRY_NAMES + r'\b(?!\s*(?:,|/|&|\bor\b|\band\b)\s*(?:the\s+)?(?:' + FOREIGN_COUNTRY_NAMES + '|' + _WIDER_SCOPE + r')\b)',
    # Explicit domestic role/candidate location restrictions (e.g. Jobgether country-specific clones, Expleo PT only, etc.)
    # A country-only Locations list is an eligibility restriction, not proof of Europe-wide remote work.
    # "Location: Remote" passes unless a place follows it, and so does a sentence about remote work that names no country.
    r'\b(?:eligible\s+)?locations?\s*:'
    r'(?!\s*(?:(?:100\s*%|fully|completely|entirely|globally)[\s-]*)?remote\b'
    r'(?!\s*(?:[,(/|–—-](?!\s*(?:(?:full|part)[\s-]time|contract|permanent|freelance|b2b)\b)|(?:in|from|within|across|only|based|us)\b)'
    r'|[^.;:\n]{0,60}\b' + FOREIGN_COUNTRY_NAMES + r'\b))'
    r'(?!\s*(?![^.;\n]{0,200}\b(?:the\s+us|us\s+only|' + FOREIGN_COUNTRY_NAMES + r')\b)'
    r'(?:this|we|our|you|all)\b[^.;\n]{0,160}\bremote\b)'
    r'\s*(?![^.;\n]{0,160}\b' + _WIDER_SCOPE + r'\b)[^.;\n]{1,160}',
    r'\bcountries\s+(?:that\s+)?we\s+(?:are\s+|can\s+)?(?:consider|hir|accept)\w*(?:\s+(?:in|from))?\s*(?:consist\s+of|include|are|:)'
    r'(?![^.;\n]{0,400}\b' + _WIDER_SCOPE + r'\b)[^.;\n]{0,400}\b' + FOREIGN_COUNTRY_NAMES + r'\b',
    # Bounded to one sentence: a company office or team location elsewhere in the text is not a requirement.
    r'\blooking\s+for\s+(?:an?|the)\s+[^.;\n]{0,160}?\s*\b(?:based|living|residing|located)\s+in\s+' + ELIGIBLE_PLACE_GUARD + r'(?:the\s+)?[a-z]{2,}(?:\s+[a-z]+)?\b',
    r'\blooking\s+for\s+(?:an?|the)\s+[^.;\n]{0,80}?\b(?:engineer|tester|sdet|qa|analyst|lead)\s+in\s+' + ELIGIBLE_PLACE_GUARD + r'(?:the\s+)?' + FOREIGN_COUNTRY_NAMES + r'\b',
    r'\bremote(?:ly)?\s+from\s+' + ELIGIBLE_PLACE_GUARD + r'(?:the\s+)?' + FOREIGN_COUNTRY_NAMES + r'\b',
    r'\b(?:role|position|job|engineer|tester|sdet|developer|candidate|applicant|someone|you|individual|person)\b[^\.\n;]{0,40}\b(?:based|living|residing|located|resident)\s+in\s+' + ELIGIBLE_PLACE_GUARD + r'(?:the\s+)?[a-z]{2,}(?:\s+[a-z]+)?\b',
    r'\b(?:must|should|need\s+to|required\s+to)\s+(?:already\s+|currently\s+)?(?:be\s+)?(?:based|located|resident|living|residing|live|reside)\s+in\s+' + ELIGIBLE_PLACE_GUARD + r'(?:the\s+)?[a-z]{2,}(?:\s+[a-z]+)?\b',
    r'(?:^|[.;:\n]\s*)(?:must\s+be\s+)?(?:currently\s+)?(?:resident|residing)\s+in\s+' + ELIGIBLE_PLACE_GUARD + r'(?:the\s+)?[a-z]{2,}(?:\s+[a-z]+)?\b',
    r'\b(?:remotely|remote[\s,-]+)\s*(?:based|located)\s+in\s+' + ELIGIBLE_PLACE_GUARD + r'(?:the\s+)?[a-z]{2,}(?:\s+[a-z]+)?\b',
    r'\bbased\s+in\s+(?:germany|netherlands|romania|united\s+kingdom|uk\b|poland|france|spain|italy|portugal|sweden|denmark|norway|finland|austria|switzerland|belgium|czech(?:\s+republic)?|hungary|bulgaria|croatia|greece|slovakia)\s*[\(\[]?\s*remote',
    r'\b(?:uk|united kingdom|england|scotland|wales|northern ireland)[\s-]+only\b',
    r'\b(?:uk|united kingdom|england|scotland|wales|northern ireland)\s+(?:based\s+)?(?:candidates?|applicants?|residents?)\s+only\b',
    # Specific regional restrictions (Americas, Asia, Africa)
    r'\b(?:role|position|job|opportunity)\s+(?:is\s+)?(?:strictly\s+)?for\s+(?:latam|latin\s+america|apac|north\s+america|south\s+america)\b',
    r'\b(?:only\s+)?for\s+(?:latam|latin\s+america)\b',
    r'\b(?:remote\s+(?:role|position|opportunity)\s+)?for\s+latam\b',
    r'\b(?:fully\s+)?remote\s+role\s+(?:is\s+)?for\s+(?!ireland|europe|eu\b)[a-z\s]+',
    r'\b(?:must\s+be\s+)?(?:located|based|residing|living)\s+in\s+(?:latam|latin\s+america|south\s+america|north\s+america|apac|argentina|brazil|colombia|mexico|chile|india|philippines|pakistan|usa?|united\s+states|canada)\b',
    r'\b(?:latam|latin\s+america|south\s+america|apac|us|usa|canada)\s+only\b',
    r'\b(?:latam|latin\s+america)\s+candidates?\s+only\b',
    r'\bopen\s+only\s+to\s+(?:latam|latin\s+america|apac|us|usa)\b',
    r'\bresidents?\s+of\s+(?:latam|latin\s+america|argentina|brazil|colombia|mexico|usa?|united\s+states|india)\s+only\b',
    r'\btime\s*zones?\s*:\s*(?:est|pst|cst|mst|gmt-3|utc-3|utc-5)\s+only\b',
    r'\b(?:must\s+work\s+in|aligned\s+with)\s+(?:latam|est|pst|cst)\s+hours?\b',
    *US_WORKING_HOURS_PATTERNS,
    # Domestic US salary & compensation disclosures and location gates
    r'\b(?:usa?|u\.s\.?|united\s+states)\s+base\s+pay\s+range\b',
    r'\b(?:base\s+pay|salary)\s+range\s*\(?(?:all\s+other\s+)?u\.?s\.?(?:\s+states)?\)?\b',
    r'\b(?:remote\s+)?(?:work\s+)?(?:is\s+)?(?:only\s+)?(?:permitted|allowed|available)\s+(?:within|in)\s+(?:the\s+)?(?:u\.?s\.?|usa|united\s+states)\b',
    r'\b(?:remote\s+)?(?:within|in)\s+the\s+(?:u\.?s\.?|usa|united\s+states)\s+only\b',
    r'\b(?:must\s+be\s+)?(?:authorized|eligible)\s+to\s+work\s+in\s+the\s+(?:u\.?s\.?|usa|united\s+states)\b',
    r'\b(?:u\.?s\.?|usa|united\s+states)\s+work\s+authorization\b',
    r'\bwork\s+authorization\s+in\s+the\s+(?:u\.?s\.?|usa|united\s+states)\b',
    r'\b(?:must|need\s+to|required\s+to)\s+be\s+(?:a\s+)?(?:u\.?s\.?|united\s+states)\s+person\b',
    r'\b(?:u\.?s\.?|united\s+states)\s+person\b[^.;\n]{0,120}\b(?:citizen|lawful\s+permanent\s+resident|green\s+card)\b',
    r'\bpositions?\s+based\s+in\s+san\s+francisco\s+or\s+los\s+angeles\b',
]

# Title & Role Validation (отсекаем вакансии девелоперов, DevOps, PM и т.д.)
ENABLE_TITLE_FILTER = True

QA_TITLE_PATTERNS = [
    r'\bqa\b',
    r'\bsdet\b',
    r'\bqe\b',
    r'\bsqa\b',
    r'\baqa\b',
    r'\btests?\b',
    r'\btesters?\b',
    r'\btesting\b',
    r'\bquality\s+assurance\b',
    r'\bquality\s+engineer(?:s|ing)?\b',
    r'\bquality\s+analyst\b',
    r'\bquality\s+specialist\b',
    r'\bquality\s+lead\b',
    r'\bquality\s+manager\b',
    r'\bquality\s+control\b',
    r'\bquality\s+enablement\s+(?:engineers?|analyst|specialist|lead)\b',
    # Bare "QC" is also Quebec and pharma/lab work, so it needs a software-testing word next to it.
    r'\b(?:automation|automated|manual|software)[\s/]+qc\b',
    r'\bqc[\s/]+(?:automation|manual|software|engineers?)\b',
]

# Adjacent technical roles matched against the candidate's CV (Python/C#/SQL/APIs,
# FinTech/trading & app support, CI/CD/Release, UAT/migrations, VMware/storage).
# Set ENABLE_ADJACENT_ROLES = False to narrow back to pure QA/SDET roles.
ENABLE_ADJACENT_ROLES = True

ADJACENT_TITLE_PATTERNS = [
    # Technical / Application / Production / API / Cloud / Systems / IT Support
    r'\b(?:application|app|production|technical|tech|software|platform|api|developer|cloud|systems?|infrastructure|it)\s+support\s+(?:engineer|analyst|specialist|lead|consultant|architect|administrator)\b',
    r'\b(?:tier|level|l)\s*[123]\s+(?:technical|application|software|it|systems?)\s+support\b',
    r'\b(?:technical|application|software|it)\s+support\s+(?:tier|level|l)\s*[123]\b',
    # UAT, Validation & Verification, Software/API Integration
    r'\buat\b(?:\s+(?:analyst|engineer|specialist|lead|coordinator|tester))?\b',
    r'\buser\s+acceptance\s+test(?:ing|er)?\b',
    r'\b(?:software|system|systems|product|platform)\s+(?:validation|verification)\s+(?:engineer|analyst|specialist|lead)\b',
    r'\bverification\s+(?:and|&)\s+validation\b',
    r'\bv\s*&\s*v\s+(?:engineer|analyst|specialist|lead)\b',
    r'\b(?:software|api|system|systems|technical)\s+integration\s+(?:engineer|analyst|specialist)\b',
    # Build / Release / CI-CD / TestOps (Release Manager, DevOps, SRE stay blocked)
    r'\b(?:build|release)\s+(?:and\s+release\s+)?engineer\b',
    r'\bci\s*/?\s*cd\s+engineer\b',
    r'\b(?:test|qa)\s*ops\b',
    # Migrations & Data Quality (data quality raters/evaluators stay blocked)
    r'\b(?:data|database|application|software|system|systems|cloud|platform)\s+migration\s+(?:engineer|analyst|specialist|lead|consultant)\b',
    r'\bdata\s+quality\s+(?:engineer|analyst|specialist|lead)\b',
    # Virtualization / Storage / Technical Systems Analyst / Software Implementation
    r'\bvirtuali[sz]ation\s+(?:engineer|specialist|analyst|administrator)\b',
    r'\bstorage\s+(?:engineer|support\s+engineer|validation\s+engineer|analyst)\b',
    r'\b(?:technical|software|it|application)\s+systems?\s+analyst\b',
    r'\b(?:software|technical|saas)\s+implementation\s+(?:engineer|specialist|analyst)\b',
    # Cybersecurity-aligned roles (Skillnet ITS Network Security + CompTIA Security+ pathway;
    # penetration testing, compliance/audit, and physical security remain blocked).
    r'\b(?:soc|security\s+operations)\s+(?:analyst|engineer|specialist)\b',
    r'\b(?:cyber\s*security|information\s+security|infosec)\s+(?:analyst|specialist|support\s+(?:engineer|analyst|specialist)|operations\s+analyst)\b',
    r'\b(?:jr\.?|junior|associate|l1|tier\s*1|entry[\s-]level)\s+(?:security|cyber\s*security|infosec|soc)\s+(?:analyst|engineer|specialist)\b',
    r'\b(?:iam|identity\s+(?:and|&)\s+access\s+management)\s+(?:analyst|engineer|specialist|administrator)\b',
    r'\b(?:application\s+security|appsec)\s+(?:qa|tester|test\s+engineer|analyst|engineer)\b',
    r'\bsecurity\s+(?:support|testing)\s+(?:engineer|analyst|specialist)\b',
    r'\bnetwork\s+security\s+(?:analyst|specialist|support\s+(?:engineer|analyst))\b',
    r'\bvulnerability\s+(?:management|assessment)\s+(?:analyst|specialist|engineer)\b',
]

# Non-software / non-IT domains that could collide with adjacent patterns like
# "Production Support Engineer" (manufacturing, AV/events, warehouse, etc.).
ADJACENT_NON_TECH_PATTERNS = [
    r'\b(?:manufacturing|factory|plant|warehouse|logistics|packaging|facility|facilities|construction|electrical|mechanical|field\s+service|broadcast|live\s+event|stage|audio[\s-]*visual|video\s+production|film)\b',
]

# Explicit non-QA overrides (чистые dev/ops роли, даже если в тексте заголовка случайно попалось слово вроде "testing")
NON_QA_OVERRIDE_PATTERNS = [
    r'\btest[\s-]driven\s+dev',
    r'\b(?:software\s+engineer|developer|programmer)\s*[,-]?\s*(?:backend|frontend|full[\s-]?stack|devops|sre|platform|mobile|ios|android|embedded|cloud)\b',
    r'\b(?:backend|frontend|full[\s-]?stack|devops|sre|site\s+reliability|data|platform|systems?|infrastructure|firmware|hardware|cloud)\s+(?:engineer|developer|architect|lead)\b',
    r'\b(?:product|project|program|release|delivery)\s+manager\b',
    r'\b(?:scrum\s+master|agile\s+coach)\b',
    r'\bengineering\s+operations\b',
    # Compliance, Regulatory, Legal, and Audit testing (non-software QA roles)
    r'\b(?:compliance|regulatory|sox|kyc|aml)\b',
    r'\baudit(?:ing|or)?\b',
    r'\b(?:legal|governance)\b',
    # Penetration testing / Ethical hacking (unless explicitly SDET/QA)
    r'\b(?:penetration|pen)[\s-]?test',
    r'\bethical\s+hack',
    # Medical, Clinical, Laboratory, Chemical, and Biological testing
    r'\b(?:clinical|medical|laboratory|lab|chemical|environmental|blood|drug|covid|swab|phlebotomy)\b',
    # Industrial, Materials, Civil, Physical, and Non-destructive testing
    r'\b(?:soil|concrete|materials?|metallurgical|ndt|non[\s-]destructive|geotechnical|civil)\b',
    # Electrical appliance, vehicle, emissions testing
    r'\bpat\s+test',
    r'\b(?:vehicle|emissions?)\s+test',
    # Marketing and CRO A/B testing
    r'\b(?:a\/b|cro)\s+test',
    # Crowdsourced search / AI / content quality raters (non-software QA roles)
    r'\b(?:quality\s+assurance|qa|search|ads|ai|content|data)\s+raters?\b',
    # Foreign language specific tester roles (requiring non-English native fluency)
    r'\b(?:with|speaking|fluent|native)\s+(?:french|german|deutsch|italian|spanish|polish|dutch|swedish|danish|norwegian|finnish|japanese|mandarin|hebrew)\b',
    r'\b(?:french|german|deutsch|italian|spanish|polish|dutch|swedish|danish|norwegian|finnish|japanese|mandarin|hebrew)\b(?:[\s-]+[\w-]+){0,2}\s+\b(?:speakers?|speaking|fluent|native|linguistic|language|locali[sz]ation)\b',
    r'\b(?:french|german|deutsch|italian|spanish|polish|dutch|japanese)\s+speakers?\b',
    r'\b(?:french|german|deutsch|italian|spanish|polish|dutch)\s+language\b',
]

# Clinical/healthcare reviewer roles are not software QA, even when their title
# contains "Quality Assurance".  These patterns are checked against both title
# and description before an alert is delivered.
NON_SOFTWARE_HEALTHCARE_ROLE_PATTERNS = [
    r'\bregistered\s+nurses?\b',
    r'\bnurse\s+practitioners?\b',
    r'\b(?:clinical|medical)\s+reviewers?\b',
    r'\bmedicare\s+(?:quality\s+assurance\s+)?reviewers?\b',
    r'\bmedicare\s+utili[sz]ation\s+management\b',
    r'\bmedical\s+necessity\s+reviews?\b',
    r'\bclinical\s+medical\s+record\s+reviews?\b',
    r'\butili[sz]ation\s+management\b',
    r'\b(?:cms|ncd|lcd)\s+guidelines?\b',
    r'\b(?:medical\s+director|rn\s+reviewers?)\b',
]

# Target keywords to monitor for QA/SDET (Manual & Automation)
# Two compact boolean groups cover all SDET/Automation and QA/Tester roles (including
# contracts, which are a subset of these broad queries). With LINKEDIN_REGION_SCHEDULE they
# form a 12-slot rotation (~6 hours at 30-min intervals).
# The guest search ignores the f_WT remote filter: "remote" and "on-site" return the same cards. The remote
# phrases are a ranking hint, not a strict filter: they surface cards located in "European Union" / "EEA"
# that the plain query misses, so local workplace checks still decide.
LINKEDIN_REMOTE_PHRASES = '("fully remote" OR "remote position" OR "remote role" OR "work from anywhere")'
SEARCH_KEYWORDS = [
    f'("SDET" OR "QA Automation" OR "Automation QA" OR "Test Automation") AND {LINKEDIN_REMOTE_PHRASES}',
    f'("QA Engineer" OR "Manual QA" OR "QA Tester" OR "Software Tester") AND {LINKEDIN_REMOTE_PHRASES}',
]

# Djinni.co Settings (Официальные категории Djinni для QA)
# An unknown category returns the general job list instead of an error. "QA Manual" stopped working
# in 2026 and is now "QA" (checked 2026-12-26).
ENABLE_DJINNI = True
DJINNI_KEYWORDS = [
    "QA Automation",
    "QA",
]
DJINNI_MAX_PAGES = 5
DJINNI_LIMIT = 60
# Djinni Country Filter (кандидат в Ирландии)
DJINNI_COUNTRY_FILTER = True
DJINNI_USER_COUNTRIES = ["IE", "IRL", "IRELAND"]
DJINNI_USER_REGIONS = ["EUROPE", "EU", "WORLDWIDE", "ANY", "ALL"]

# DOU Settings (jobs.dou.ua RSS feed)
ENABLE_DOU = True
DOU_CATEGORY = "QA"
DOU_REMOTE_ONLY = True
DOU_LIMIT = 50

# No Fluff Jobs Settings (nofluffjobs.com API)
# Выключено: 100% вакансий на NoFluff — польский domestic рынок (regions: ['pl'], польский B2B)
ENABLE_NOFLUFF = False
NOFLUFF_CATEGORY = "testing"
NOFLUFF_REMOTE_ONLY = True
NOFLUFF_CURRENCY = "EUR"
NOFLUFF_LIMIT = 50

# JustJoin.it Settings (justjoin.it candidate API)
# Выключено: 99% вакансий на JustJoin — польский domestic рынок (PLN / JDG / резидентство Польши)
ENABLE_JUSTJOIN = False
JUSTJOIN_CATEGORY = "testing"
JUSTJOIN_REMOTE_ONLY = True
JUSTJOIN_CURRENCY = "EUR"
JUSTJOIN_MAX_PAGES = 3
JUSTJOIN_LIMIT = 30

# Adzuna API Settings (https://developer.adzuna.com/)
# Выключено: Adzuna перешла на платную подписку (£12/мес) и не поддерживает отдельный регион Ирландии
ENABLE_ADZUNA = False
ADZUNA_APP_ID = os.getenv("ADZUNA_APP_ID", "").strip()
ADZUNA_APP_KEY = os.getenv("ADZUNA_APP_KEY", "").strip()
ADZUNA_COUNTRIES = ["gb"]  # Adzuna поддерживает 'gb' (UK & Northern Ireland, включая remote-роли)
ADZUNA_KEYWORDS = [
    "QA Engineer",
    "SDET",
    "QA Automation",
]
ADZUNA_REMOTE_ONLY = True
ADZUNA_MAX_PAGES = 1
ADZUNA_RESULTS_PER_PAGE = 20

# Arbeitnow Settings (https://www.arbeitnow.com/api/job-board-api)
ENABLE_ARBEITNOW = True
ARBEITNOW_REMOTE_ONLY = True
ARBEITNOW_MAX_PAGES = 2
ARBEITNOW_LIMIT = 50

# Greenhouse ATS Settings (https://boards-api.greenhouse.io)
# Прямые ATS ведущих tech-компаний с хабами в Ирландии/Европе и ремоут-позициями
ENABLE_GREENHOUSE = True
GREENHOUSE_COMPANIES = [
    # Remote-first & Global Tech
    "canonical",
    "gitlab",
    "elastic",
    "grafanalabs",
    "cloudflare",
    "mozilla",
    "figma",
    "stripe",
    "reddit",
    "cockroachlabs",
    "airtable",
    "vercel",
    "affirm",
    "circleci",
    # Major Dublin Engineering Hubs & European Employers
    "toast",        # Крупный инженерный центр в Дублине
    "intercom",     # Штаб-квартира и R&D в Дублине
    "mongodb",      # Инженерный офис в Дублине
    "datadog",      # Офисы в Ирландии и ремоут по EMEA
    "okta",         # Дублинский хаб
    "qualtrics",    # Европейская штаб-квартира в Дублине
    "twilio",       # Инженерный хаб в Дублине
    "pinterest",    # Европейский центр в Дублине
    "deliveroo",    # UK & Ireland remote
    "monzo",        # UK & Ireland remote
    "pagerduty",    # Инженерные команды в Европе
    "newrelic",     # Крупный инженерный хаб в Дублине
    "asana",        # Дублинский хаб и EMEA remote
    "wise",         # Европейский финтех / remote EMEA
    "n26",          # Европейский digital bank
    "contentful",   # EMEA remote / Берлин / Дублин
    "tines",        # Dublin cybersecurity automation scale-up (remote-friendly)
    "flipdish",     # Dublin SaaS platform
    "block",        # Square/Block Dublin hub & remote
    "celonis",      # EMEA tech лидер
    "brex",         # Global remote tech
    "gusto",        # Remote tech
    "carta",        # Remote tech
    "checkr",       # Remote tech
    "launchdarkly", # Feature management remote
    "algolia",      # Search API remote / EMEA
    "sumologic",    # Observability remote
    "typeform",     # Remote EMEA
    "lattice",      # HR tech remote
    "instacart",    # Tech platform remote
    "duolingo",     # EdTech platform remote
    "udacity",      # EdTech remote
    "consensys",    # Web3 / Ethereum remote-first
    "nebius",       # AI cloud infrastructure (Remote - Europe)
]
GREENHOUSE_REMOTE_ONLY = True
GREENHOUSE_LIMIT_PER_COMPANY = 30

# Lever ATS Settings (https://api.lever.co/v0/postings/{company}, EU fallback api.eu.lever.co)
# Прямые ATS компаний, использующих Lever, с ремоут-ролями
ENABLE_LEVER = True
LEVER_COMPANIES = [
    "metabase",     # Open-source BI / Global Remote
    "coinspaid",    # EU Lever / CryptoProcessing — Remote Worldwide & European Region QA
    "coinmarketcap",  # Global Remote Smart Contract QA
]
LEVER_REMOTE_ONLY = True
LEVER_LIMIT_PER_COMPANY = 30

# Workable ATS Settings (https://apply.workable.com/api/v1/widget/accounts/{company}?details=true)
ENABLE_WORKABLE = True
WORKABLE_REMOTE_ONLY = True
WORKABLE_LIMIT_PER_COMPANY = 30
WORKABLE_COMPANIES = [
    "tekenable",              # Irish IT consulting / Remote Ireland
    "seeq",                   # Analytics / Remote EMEA & Ireland
    "zyte",                   # Cork-born remote-first data extraction platform
]

# SmartRecruiters ATS Settings (https://api.smartrecruiters.com/v1/companies/{company}/postings)
ENABLE_SMARTRECRUITERS = True
SMARTRECRUITERS_REMOTE_ONLY = True
SMARTRECRUITERS_LIMIT_PER_COMPANY = 20
SMARTRECRUITERS_POLL_INTERVAL_SECONDS = 3600
SMARTRECRUITERS_QUERIES = ["QA", "SDET", "Test", "Support", "UAT", "Release", "Security"]
SMARTRECRUITERS_COMPANIES = [
    "Mirantis",               # Cloud / Kubernetes (EU remote)
    "InvisibleTechnologies",  # Global AI Operations / Remote
    "Version1",               # Major Irish IT consultancy (Dublin/Cork/remote IE QA)
]

# Recruitee ATS Settings (https://{company}.recruitee.com/api/offers/)
# Disabled until verified Ireland/EU-eligible English remote QA boards are added
# (probing 199 tech/jobseek/Ireland-EU boards on 2026-12-26 returned 0 matches).
ENABLE_RECRUITEE = False
RECRUITEE_REMOTE_ONLY = True
RECRUITEE_LIMIT_PER_COMPANY = 30
RECRUITEE_POLL_INTERVAL_SECONDS = 3600
RECRUITEE_COMPANIES = []

# Personio ATS Settings (https://{company}.jobs.personio.de/xml)
# Disabled until verified Ireland/EU-eligible English remote QA boards are added
# (probing 532 boards on 2026-12-26 returned 0 matches; boards are predominantly DACH on-site).
ENABLE_PERSONIO = False
PERSONIO_REMOTE_ONLY = True
PERSONIO_LIMIT_PER_COMPANY = 30
PERSONIO_POLL_INTERVAL_SECONDS = 3600
PERSONIO_COMPANIES = []

# Remotive Settings (https://remotive.com/api/remote-jobs)
# 100% Remote агрегатор с фильтрацией по QA и локациям (Worldwide/Europe/Ireland)
# Disabled: the free API returned 11 jobs in total and no QA roles (checked 2026-12-26).
ENABLE_REMOTIVE = False
REMOTIVE_CATEGORY = "qa"
REMOTIVE_REMOTE_ONLY = True
REMOTIVE_LIMIT = 50

# Permanently removed — DO NOT RE-ADD: WeWorkRemotely (weworkremotely.com).
# Standard applications require a paid WWR Pro subscription (12-month commitment).
# User explicitly requested permanent removal; do not re-enable or re-create scraper.

# WorkRemotely.eu engineering list. One public page is polled hourly;
# the scraper identifies itself and stores only QA/SDET card metadata.
ENABLE_WORKREMOTELY_EU = True
WORKREMOTELY_EU_POLL_INTERVAL_SECONDS = 3600
WORKREMOTELY_EU_LIMIT = 50

# Irish technology job board's QA category. Only explicit remote roles eligible
# for Ireland are accepted; keep the public listing poll to once per hour.
ENABLE_TECHJOBS_IE = True
TECHJOBS_IE_POLL_INTERVAL_SECONDS = 3600
TECHJOBS_IE_LIMIT = 50

# Ashby ATS Settings (https://api.ashbyhq.com/posting-api/job-board/{company})
# Прямые ATS современных tech-компаний и AI-стартапов, нанимающих удалённо (Ashby)
ENABLE_ASHBY = True
ASHBY_REMOTE_ONLY = True
ASHBY_LIMIT_PER_COMPANY = 30
ASHBY_COMPANIES = [
    "linear",
    "synthesia",
    "notion",
    "posthog",
    "vanta",
    "openai",
    "wayflyer",     # Irish fintech (Dublin / remote-friendly)
    "cognition",
    "cyberhaven",   # EU remote SDET roles
    "trust-wallet",  # Global remote QA roles
    "tem",          # UK energy tech, some Europe-remote roles
    "kraken.com",   # Crypto exchange, remote Ireland / EU
    "n8n",          # Remote Ireland / EU
    "supabase",     # Global remote
    "oyster",       # Remote Ireland / EMEA
    "elevenlabs",   # Remote Europe
    "clickup",      # Remote Ireland / EU
    "coder",        # Remote Ireland / Europe
    "revenuecat",   # Remote EMEA
    "paddle",       # Remote Ireland / UK
    "sanity",       # Remote Europe
    "clickhouse",   # Remote EMEA QA & Technical Support
    "blockstream",  # Remote-first Bitcoin/fintech QA
    "constructor",  # Remote EMEA Technical Integration
]
# Real names for slugs that differ from them, so duplicate detection matches other sources.
ASHBY_COMPANY_NAMES = {
    "trust-wallet": "Trust Wallet",
    "kraken.com": "Kraken",
    "openai": "OpenAI",
    "posthog": "PostHog",
    "n8n": "n8n",
    "elevenlabs": "ElevenLabs",
    "clickup": "ClickUp",
    "revenuecat": "RevenueCat",
    "clickhouse": "ClickHouse",
}

# Himalayas Remote Board Settings (https://himalayas.app/jobs/api/search, country=IE, newest first)
# Чистый 100% Remote-агрегатор с валидацией региональных и часовых ограничений (UTC+0/+1)
ENABLE_HIMALAYAS = True
# One request per query and page (20 cards each), polled hourly. Wider queries such as "quality assurance"
# added only audiobook and AI-training roles (checked 2026-12-26).
HIMALAYAS_POLL_INTERVAL_SECONDS = 3600
HIMALAYAS_QUERIES = ["QA engineer", "QA", "SDET", "test automation", "software tester"]
HIMALAYAS_MAX_PAGES = 2
HIMALAYAS_MAX_AGE_DAYS = 45
HIMALAYAS_ALLOWED_TIMEZONES = [-2, -1, 0, 1, 2, 3, 4]  # EMEA / Ireland overlap
HIMALAYAS_LIMIT = 50

# Additional remote job APIs. Jobicy is rate-limited to one poll per hour.
ENABLE_JOBICY = True
JOBICY_TAGS = ["QA", "SDET", "test automation", "technical support", "application support"]
JOBICY_LIMIT = 100

# Remote OK public API (remote listings; eligibility is checked against the job's location).
# Disabled: every tag below returned 0 jobs (checked 2026-12-26).
ENABLE_REMOTEOK = False
REMOTEOK_TAGS = ["qa", "sdet", "test-automation", "technical-support"]
REMOTEOK_LIMIT = 50

# Working Nomads public JSON feed (remote listings; hourly polled).
ENABLE_WORKING_NOMADS = True
WORKING_NOMADS_POLL_INTERVAL_SECONDS = 3600
WORKING_NOMADS_LIMIT = 50

# Irish IT recruitment agencies (daily-rate contracts & remote/Kerry-hybrid QA/SDET roles).
ENABLE_REPERIO = True
ENABLE_REALTIME = True
ENABLE_ARCHER = True
IRISH_AGENCIES_POLL_INTERVAL_SECONDS = 3600
IRISH_AGENCIES_LIMIT = 30
REPERIO_KEYWORDS = ["QA", "Test", "SDET", "Automation", "Application Support", "Technical Support", "UAT", "Release", "SOC", "Security Analyst"]
REALTIME_KEYWORDS = ["QA", "Test", "SDET", "Automation", "Application Support", "Technical Support", "UAT", "Release", "SOC", "Security Analyst"]
ARCHER_KEYWORDS = ["QA", "Test", "SDET", "Automation", "Application Support", "Technical Support", "UAT", "Release", "SOC", "Security Analyst"]

# Back to Work Connect public Irish jobs board.
ENABLE_BACKTOWORKCONNECT = True
BACKTOWORKCONNECT_POLL_INTERVAL_SECONDS = 3600
BACKTOWORKCONNECT_LIMIT = 30

# Jobgether public JSON API (hourly polled, remote QA/SDET roles eligible for Ireland).
ENABLE_JOBGETHER = True
JOBGETHER_POLL_INTERVAL_SECONDS = 3600
JOBGETHER_LIMIT = 25
JOBGETHER_MAX_AGE_DAYS = 14

# WorkRemote.ie public category pages (strictly remote-only, Stamp 4 / Ireland eligible).
ENABLE_WORKREMOTE_IE = True
WORKREMOTE_IE_POLL_INTERVAL_SECONDS = 3600
WORKREMOTE_IE_LIMIT = 30

# Morgan McKinley Ireland technology listings (strictly remote-only via detail JSON-LD check).
ENABLE_MORGAN_MCKINLEY = True
MORGAN_MCKINLEY_POLL_INTERVAL_SECONDS = 3600
MORGAN_MCKINLEY_LIMIT = 30

# EuroJobs public REST API (hourly polled, EU/EEA/Ireland remote QA/SDET roles).
ENABLE_EUROJOBS = True
EUROJOBS_POLL_INTERVAL_SECONDS = 3600
EUROJOBS_QUERIES = ["QA", "SDET", "test automation", "test"]
EUROJOBS_MAX_PAGES = 2
EUROJOBS_LIMIT = 40
EUROJOBS_MAX_DETAIL_FETCHES = 20

# FreeHire public agent API (hourly polled, no SLA; countries=ie&work_mode=remote).
ENABLE_FREEHIRE = True
FREEHIRE_POLL_INTERVAL_SECONDS = 3600
FREEHIRE_CATEGORY = "qa"
FREEHIRE_POSTED_WITHIN_DAYS = 30
FREEHIRE_EXCLUDE_SOURCES = ["jobgether"]
FREEHIRE_QUERIES = [""]
FREEHIRE_LIMIT = 50

# Language Filtering (пропускаем только вакансии с английским или без языковых требований)
# Whitelist подход: если вакансия требует язык НЕ из этого списка — отсекаем
ALLOWED_LANGUAGE_CODES = ["en", "english"]

NON_ALLOWED_LANGUAGE_NAMES = [
    "french", "german", "deutsch", "italian", "spanish", "polish", "dutch", "portuguese",
    "swedish", "danish", "norwegian", "finnish", "japanese", "mandarin", "chinese", "korean",
    "hebrew", "kazakh", "czech", "slovak", "hungarian", "romanian", "bulgarian", "croatian",
    "serbian", "slovenian", "greek", "turkish", "arabic", "hindi", "thai", "vietnamese",
    "indonesian", "malay", "estonian", "latvian", "lithuanian", "catalan", "welsh", "irish",
    "gaelic", "icelandic",
]


# "German is a plus", "Spanish would be an advantage" - but not "German is a must, English is a plus".
_OPTIONAL_LANGUAGE_AFTER = re.compile(
    r"(?:(?!\b(?:must|required|mandatory|english)\b)[^.;\n]){0,40}?"
    r"\b(?:plus|bonus|advantage|asset|nice[\s-]to[\s-]have|not\s+(?:required|mandatory)|optional|beneficial|desirable)\b",
    re.IGNORECASE,
)
_OPTIONAL_SECTION = re.compile(
    r"(?<!is\s)(?<!are\s)(?<!be\s)\b(?i:nice[\s-]to[\s-]haves?|good\s+to\s+have|bonus\s+points|what\s+makes\s+you\s+stand\s+out)"
    r"(?:\s*[:•*–-]|\s+(?=[A-Z0-9]))"
)
# Headings start with a capital letter; "certification requirements" inside a sentence is not one.
_REQUIRED_SECTION = re.compile(
    r"\b(?:Must[\s-][Hh]aves?|MUST[\s-]HAVES?|Requirements?|REQUIREMENTS?|Required|REQUIRED|Mandatory|MANDATORY"
    r"|Responsibilities|RESPONSIBILITIES|Qualifications|QUALIFICATIONS|Languages?\s*:|LANGUAGES?\s*:"
    r"|What\s+[Yy]ou\W{0,2}(?:ll|\s?will)?\s+(?:[Bb]ring|[Nn]eed|[Dd]o)\b)"
)
_REQUIRED_LANGUAGE_AFTER = re.compile(r"[^.;\n]{0,40}\b(?<!not\s)(?:must|required|mandatory)\b", re.IGNORECASE)


def _is_optional_language(text: str, start: int, end: int) -> bool:
    """True when the language at text[start:end] is a nice-to-have rather than a requirement."""
    if _OPTIONAL_LANGUAGE_AFTER.match(text, end):
        return True
    if _REQUIRED_LANGUAGE_AFTER.match(text, end):
        return False
    before = text[max(0, start - 600):start]
    sections = list(_OPTIONAL_SECTION.finditer(before))
    return bool(sections) and not _REQUIRED_SECTION.search(before, sections[-1].end())


_ENGLISH_MARKER_WORDS = frozenset({
    "the", "and", "with", "for", "you", "your", "our", "will", "have", "that",
    "this", "from", "are", "not", "who", "what", "about", "their", "they",
    "which", "work", "experience", "required", "skills", "looking", "join",
    "must", "ability",
})

_NON_ENGLISH_MARKER_WORDS = {
    "it": frozenset({
        "che", "per", "con", "del", "della", "delle", "degli", "dei", "una",
        "nel", "nella", "nello", "sul", "sulla", "di", "da", "il", "lo", "gli",
        "le", "si", "al", "alla", "alle", "sono", "siamo", "stiamo",
        "conoscenza", "esperienza", "lingua", "lavoro", "requisiti",
        "responsabilità", "offerta", "attività", "sviluppo", "strumenti",
        "principi", "anche", "come", "più", "presso", "almeno",
    }),
    "de": frozenset({
        "und", "der", "die", "das", "den", "dem", "des", "ein", "eine",
        "einer", "einem", "einen", "für", "mit", "von", "auf", "bei", "aus",
        "zu", "zum", "zur", "ist", "sind", "wir", "sie", "sich", "nicht",
        "auch", "oder", "aber", "als", "über", "nach", "wie", "wird", "werden",
        "hast", "haben", "kannst", "erfahrung", "kenntnisse", "aufgaben",
        "profil", "bieten", "suchen", "bereich", "entwicklung",
        "zusammenarbeit", "anforderungen",
    }),
    "fr": frozenset({
        "les", "des", "une", "est", "sont", "nous", "vous", "pour", "avec",
        "dans", "sur", "par", "pas", "plus", "qui", "que", "aux", "du", "au",
        "ce", "cette", "ces", "son", "ses", "leur", "leurs", "votre", "notre",
        "mais", "ou", "donc", "chez", "comme", "être", "avoir", "faire",
        "équipe", "expérience", "connaissance", "poste", "profil", "missions",
        "recherche", "développement", "outils",
    }),
    "es": frozenset({
        "los", "las", "una", "uno", "del", "con", "por", "para", "como",
        "más", "pero", "sus", "ese", "esa", "esto", "esta", "estos", "estas",
        "muy", "también", "sobre", "entre", "desde", "hasta", "donde",
        "cuando", "quien", "que", "son", "eres", "somos", "buscamos",
        "experiencia", "conocimiento", "conocimientos", "requisitos",
        "funciones", "trabajo", "equipo", "desarrollo", "herramientas",
        "nivel",
    }),
    "nl": frozenset({
        "het", "een", "van", "voor", "met", "zijn", "op", "aan", "uit", "bij",
        "naar", "over", "maar", "ook", "niet", "dat", "die", "deze", "wat",
        "wie", "ons", "onze", "jouw", "jij", "wij", "hebt", "hebben", "wordt",
        "worden", "ervaring", "kennis", "functie", "werken", "binnen",
        "samen", "zoeken", "ontwikkeling", "aanbod",
    }),
    "pl": frozenset({
        "nie", "się", "jest", "oraz", "lub", "jako", "czy", "dla", "przez",
        "przy", "pod", "nad", "bez", "tylko", "także", "również", "bardzo",
        "nasz", "naszego", "twój", "twoja", "który", "która", "które",
        "będzie", "będziesz", "doświadczenie", "znajomość", "wymagania",
        "oferujemy", "pracy", "zespołu", "zadań", "rozwój", "narzędzi",
    }),
    "pt": frozenset({
        "com", "para", "uma", "dos", "das", "nos", "nas", "pelo", "pela",
        "mais", "como", "mas", "não", "são", "você", "nosso", "nossa", "seus",
        "suas", "esse", "essa", "este", "esta", "muito", "também", "sobre",
        "entre", "desde", "até", "onde", "quando", "quem", "que",
        "experiência", "conhecimento", "requisitos", "trabalho", "equipe",
        "desenvolvimento", "ferramentas", "vaga",
    }),
}

_LATIN_WORD_RE = re.compile(r"[a-zà-ÿąćęłńóśźż]+")


def is_non_english_description(text: str) -> bool:
    """Return True when a description is predominantly written in a non-English EU language.

    Leaves short texts and Cyrillic (Ukrainian/Russian) descriptions untouched.
    """
    if not text:
        return False
    tokens = _LATIN_WORD_RE.findall(text.lower())
    if len(tokens) < 20:
        return False
    english_hits = sum(1 for tok in tokens if tok in _ENGLISH_MARKER_WORDS)
    best_foreign = max(
        sum(1 for tok in tokens if tok in words)
        for words in _NON_ENGLISH_MARKER_WORDS.values()
    )
    return best_foreign >= 6 and best_foreign >= max(1, english_hits * 2)


def has_non_allowed_language_requirement(text: str) -> bool:
    """Return True when a non-English language is explicitly required, not just a plus."""
    if not text:
        return False
    if is_non_english_description(text):
        return True
    # Catch non-English localization QA roles even if the language name isn't listed below.
    # Language names are capitalized, so "usability and localization testing" is a skill, not a language.
    if re.search(
        r"\b(?!(?i:english|ukrainian|russian|software|games?|website|mobile|product|global|digital"
        r"|content|manual|functional|including|with|senior|junior|lead)\b)"
        r"[A-Z][A-Za-z]{3,}\s+(?i:locali[sz]ation\s+(?:qa|qe|tester|testing|engineer|specialist))\b",
        text,
    ):
        return True
    requirement = r"speakers?|speaking|fluent|native|linguistic|language|locali[sz]ation|proficiency|fluency|proficient"
    for language in NON_ALLOWED_LANGUAGE_NAMES:
        name = rf"\b(?P<name>{re.escape(language)})\b"
        for pattern in (
            rf"{name}.{{0,40}}\b(?:{requirement})\b",
            rf"\b(?:{requirement})\b.{{0,40}}{name}",
            rf"\bcommunication(?:\s+skills)?\s+in\s+(?:[^.\n;]{{0,25}}\b)?{name}",
        ):
            for match in re.finditer(pattern, text, re.IGNORECASE):
                if not _is_optional_language(text, *match.span("name")):
                    return True
    return False

# Polish Domestic Role & Language Filtering (отсекаем вакансии, требующие польский язык или локальный рынок)
EXCLUDE_POLISH_DOMESTIC_ROLES = True

POLISH_TITLE_STOP_PATTERNS = [
    r'\b(?:tester\s+manualny|tester\s+automatyzujący|tester\s+oprogramowania|specjalista\s+ds\.|inżynier\s+testów|inżynier\s+jakości|osoba\s+na\s+stanowisku)\b',
    r'[(\[]\s*[km]\s*/\s*[km]\s*[)\]]',  # Polish gender parity marker: (k/m), (m/k), [k/m]
]

def is_polish_domestic_title(title: str) -> bool:
    if not title:
        return False
    import re
    return any(re.search(pat, title, re.IGNORECASE) for pat in POLISH_TITLE_STOP_PATTERNS)

# Database file
DATABASE_FILE = str(Path(__file__).parent / "jobs_seen.db")

# Local description archive (outside jobs_seen.db so Git DB stays compact)
JOB_ARCHIVE_FILE = str(Path(__file__).parent / "knowledge-base" / "data" / "job_descriptions.db")
ENABLE_DESCRIPTION_ARCHIVE = True

# Rule-based 0-100 match scoring shown in Telegram alerts (no LLM calls)
ENABLE_JOB_SCORING = True

# Send jobs with a Skip verdict as one daily list instead of separate alerts
ENABLE_SKIP_DIGEST = True
SKIP_DIGEST_HOUR_UTC = 18  # Sent by the first run at or after this hour

# Telegram notice when a source breaks and when it recovers
ENABLE_SOURCE_ALERTS = True
SOURCE_ALERT_ERROR_RUNS = 3    # Failed polls in a row before reporting
SOURCE_ALERT_SILENT_DAYS = 7   # Days without any card from a source that used to return some
SOURCE_ALERT_NEVER_DAYS = 14   # Days without any card from a source that has never returned one

# Fetch full description snippet for Telegram message
FETCH_SNIPPETS = True
