# Changelog

Notable project changes are recorded here.

## [Unreleased]

### Changed

- Parallelize per-company HTTP fetches across direct ATS scrapers (`greenhouse_scraper.py`, `lever_scraper.py`, `ashby_scraper.py`, `workable_scraper.py`, `smartrecruiters_scraper.py`) using a shared `parallel_fetch_all()` helper (`ATS_MAX_WORKERS=4`) and deduplicated `USER_AGENTS` pool in `scraper_utils.py`, preserving company order and isolating per-company failures while keeping LinkedIn sequential (`tests/test_parallel_fetch.py`).
- Consolidate LinkedIn `SEARCH_KEYWORDS` in `config.py` from 4 groups (12 rotation slots) to 2 broad QA/SDET boolean groups (6 rotation slots across `Ireland`, `Europe`, `Worldwide`), removing redundant contract-only subset queries and cutting the full LinkedIn rotation cycle from ~6 hours to ~3 hours.

### Added

- Make `QA Skills Atlas` (`knowledge-base/`) fill wide/large monitors automatically (fluid full-width/full-height workspace and `viewportScale` 3D auto-fit projection) and add a **⛶** (`F` / `Esc`) fullscreen graph panel toggle.
- Automate `knowledge-base/data/graph.json` updates in `.github/workflows/tracker_cron.yml` (`sync-knowledge-base` job after `gmail-jira-sync` and `track-jobs`, caching `job_descriptions.db` privately via `actions/cache`, seeding from existing `graph.json`, preserving curated entries and skipping no-op commits when graph content is unchanged).
- Add local job description archival (`description_archive.py`, wired into `main.py` delivery) and automated Jira/Telegram/DB knowledge-base sync (`knowledge-base/sync_vacancies.py`, `knowledge-base/skill_taxonomy.py`) to capture full posting texts outside `jobs_seen.db`, match `JA` Jira cards with `jobs_seen.db` and Telegram Desktop `result.json` exports, normalize QA/SDET requirements via a canonical alias catalog (rule-based or optional `--use-gemini`), and rebuild `graph.json` (`tests/test_description_archive.py`, `tests/test_knowledge_base.py`).
- Add a local-only web viewer for a source-linked QA/SDET candidate knowledge graph, with interactive 3D exploration, frequency and requirement filters, canonical URL merging and verified cross-post grouping that preserves all posting/Jira links, and private generated data kept out of Git (`knowledge-base/`).
- Track LinkedIn InMail, recruiter message notifications, email thread replies, and LinkedIn Easy Apply receipts (`"your application was sent"`) in `gmail_jira_sync.py` (filtering out `Sponsored` InMail ads and network digest noise), creating/updating Jira cards in project `JA` with `linkedin-message` labels and PDF proofs, and sending deduplicated Telegram alerts for recent LinkedIn messages (`gmail_jira_sync.yml`, `tracker_cron.yml`).
- Add `Workable` (`workable_scraper.py`) and hourly-polled `SmartRecruiters` (`smartrecruiters_scraper.py`) direct ATS integrations, expand `LEVER_COMPANIES` from 5 to 11 active boards, and add Irish contract terms (`"Daily Rate"`, `"Day Rate"`, `"FTC"`) to LinkedIn contract queries in `config.py`.
- Add `Working Nomads` (`workingnomads_scraper.py`) and three Irish IT contract/remote agencies — `Reperio Human Capital`, `RealTime Recruitment`, and `Archer Recruitment` (`irish_agencies_scraper.py`) — with hourly polling, daily-rate extraction, and strict remote/Kerry-hybrid filtering.
- Add `AGENTS.md` with repository map, architecture invariants, LinkedIn rotation details, and verification commands for AI assistants and GitHub contributors.
- Add click-to-run contact autofill for blank name, email, phone, and country fields across sites, including accessible embedded application frames. Cross-origin form frames request access to their detected origin; the extension does not submit forms.
- Add a LinkedIn alert reminder to review Easy Apply screening questions and use accurate experience figures. The LinkedIn guest API does not expose employer-added screening questions, so the alert says they may be missing from the card.
- Add TechJobs.ie and WorkRemotely.eu as hourly-polled sources. Their parsers keep concise listing metadata, require QA/SDET titles and Ireland-compatible remote scope, and reject explicit hybrid/on-site roles; WorkRemotely.eu is limited to its Ireland contractor/freelance results.
- Widen LinkedIn discovery from the past 24 hours to the past 7 days, retaining newest-first sorting and database deduplication.
- Rotate LinkedIn through one location/keyword search page per half-hour Actions run across 4 compact boolean keyword groups interleaved over 3 regions (12 slots total, ~6h full cycle, up to 10 cards per page). Persist the cursor in `jobs_seen.db`, cap detail fetches (`LINKEDIN_MAX_DETAIL_FETCHES=8`), halt remaining detail requests on 429, and let other sources finish before LinkedIn's 429 retry.

### Security

- Escape `"` and `'` in `chrome-extension/content.js` `escapeHtml()` to eliminate attribute breakout XSS in dynamic tooltip attributes.
- Pass Gemini API keys via the `x-goog-api-key` HTTP header (and `encodeURIComponent(model)`) instead of query-string URLs in `chrome-extension/background.js`.
- Pin `actions/checkout`, `actions/setup-node`, and `actions/setup-python` in `.github/workflows/tests.yml` by full commit SHA with explicit `permissions: contents: read` and `timeout-minutes: 10`.
- Add `scraper_utils.py` (`safe_fromstring` rejecting `<!DOCTYPE`/`<!ENTITY` payloads against XXE/Billion Laughs, plus `is_safe_http_url`) across `dou_scraper.py`, `weworkremotely_scraper.py`, `irish_agencies_scraper.py`, `telegram_notifier.py`, and `view_db.py`.
- Block cross-host and HTTP-downgrade redirects in `gmail_jira_sync.py` (`_SameHostHttpsRedirectHandler`) and add a 5,000-issue pagination cap in `fetch_jira_issues()`.

### Fixed

- Deduplicate requirements by `id` inside `normalize_source()` in `knowledge-base/build_graph.py` so duplicate entries within a single vacancy do not inflate `requiredCount` above `sourceCount`.
- Correct prefilled Workday `Given Name(s)` and `Family Name` fields from the saved profile so stale name spellings are refreshed during contact autofill (`chrome-extension/universal-autofill.js`).
- Reuse an existing Jira application task when the normalized employer and role match exactly, including review cards with generated date suffixes, so fuzzy-score ties across duplicate tasks do not create more copies (`gmail_jira_sync.py`).
- Find explicit employer application receipts even when Gmail categorizes them as Promotions, while continuing to ignore generic application-themed promotions and messages in Social or mailing-list categories (`gmail_jira_sync.py`, `tests/test_gmail_jira_sync.py`).
- Prefer an employer explicitly named in an application subject over a coincidental body-text match to a misnamed Jira issue, preventing unrelated employer receipts from being attached to the same card (`gmail_jira_sync.py`, `tests/test_gmail_jira_sync.py`).
- Reject U.S. Person restricted remote jobs (including the `U.S. citizen or lawful permanent resident` wording) even when an aggregator labels the location worldwide; cover both shared description filters and the WeWorkRemotely parser.
- Close `main.py` `process_linkedin_jobs()` filtering parity gap by running Polish domestic title checks, non-software content-evaluator checks, and `has_non_allowed_language_requirement()` on LinkedIn cards/descriptions.
- Run `config.has_non_allowed_language_requirement()` on full Arbeitnow descriptions before truncating, and preserve up to 2,000 description characters (`arbeitnow_scraper.py`) for accurate fingerprinting.
- Update `remotive_scraper.is_remotive_location_eligible()` and `_parse_single_job()` to reject `"excluding Ireland"` restrictions and `is_description_blocked()` matches.
- Strip quoted thread history (`strip_quoted_reply`) before classifying replies and extracting employers in `gmail_jira_sync.py`, while preserving full bodies in evidence PDFs.
- Fix `LinkedInJobScraper.detect_workplace_type()` and `is_location_blocked()` (`linkedin_scraper.py`): recognize `EMEA`, `Global`, and `Home Based - ...` remote location labels as broad remote scopes, close `HTTPError` responses deterministically, and block `Americas`-only remote postings unless a broader eligible scope is also stated.
- Enforce full `detect_workplace_type()` checks in `GreenhouseJobScraper` (`greenhouse_scraper.py`) and `AshbyJobScraper` (`ashby_scraper.py`), plus `BLOCKED_DOMESTIC_COUNTRY_CODES` checks on Ashby `postalAddress.addressCountry` ISO codes (e.g. `GB`, `US`, `CA`), rejecting hybrid-in-description, `Americas`-only, and single-foreign-country remote roles.
- Clean HTML markup, fix salary-range regex truncation/trailing dots, and avoid false-positive `"remote"` classification on non-`TELECOMMUTE` listings in `DjinniJobScraper` (`djinni_scraper.py`), backed by a dedicated `tests/test_djinni.py` test suite.
- Strip outer markdown code fences from Chrome extension screening question responses (`chrome-extension/background.js`, tested in `chrome-extension/tests/ai-prompts.test.js`).
- Harden `gmail_jira_sync.py`: recognize `"move/moving forward with other candidates"` rejection phrasing, prevent lowercase English words or conversational `"call with <Name>"` phrases from hijacking employer matching in `find_company()`, skip email file attachments in `payload_bodies()`, balance HTML `<a>` tracking without duplicating bare URL text, fix double XML/HTML escaping of the Gmail thread link in `build_pdf()`, close `HTTPError` responses deterministically, and validate `JIRA_PROJECT_KEY`.
- Recognize employer names on standalone recruiting-team signature lines such as `HR Team Ixilix`, while ignoring ordinary body prose like "Our recruitment team will carefully review your profile" as company evidence (`gmail_jira_sync.py`).
- Enforce country-level eligibility in `_weworkremotely_scope_filter` (`main.py`) alongside preserved `country` metadata in `WeWorkRemotelyJobScraper` (`weworkremotely_scraper.py`) so broad `<region>` values like `Anywhere in the World` or `Europe` no longer mask UK-only or Germany-only `<country>` restrictions.
- Expand `tests/test_gmail_jira_sync.py` to cover `http_request()` retries/429s, `email_body_text()` HTML parsing, `build_pdf()` generation & error guards, Jira operations, cursor persistence, and `main()` orchestration.
- Reject LinkedIn cards whose card-level location is a specific foreign city/country (e.g., `Mazowieckie, Poland`, `Berlin, Germany`) even when the job description claims `Remote (Europe)`, `b2b contractor`, or other international-remote phrases. The LinkedIn Guest API does not expose the Hybrid workplace badge without authentication, so description-level remote claims are only trusted when the card location itself is a broad eligible scope (`Ireland`, `Europe`, `EMEA`, `Worldwide`, etc.). Implemented via a `has_eligible_remote_scope(location)` guard in `detect_workplace_type()` (`linkedin_scraper.py`).
- Reject Arbeitnow remote jobs whose location field lists multiple specific countries (e.g., `Austria, Germany, Spain, Italy, Hungary, Portugal, Croatia`) without including Ireland or a broad scope (Europe, EU, Worldwide). A single city (e.g., `Berlin`) is not blocked, since it typically indicates company HQ rather than a country-restriction list (`arbeitnow_scraper.py`).

- Deduplicate reposted and cross-listed job alerts across runs and feeds via `delivered_fingerprints` in `database.py` (with `merge_from()` support) and content fingerprinting in `ArcherJobScraper` (`irish_agencies_scraper.py`) and `main.py`, while preserving distinct roles at the same company and retries after failed deliveries.
- Reject crowdsourced `Quality Assurance Rater` / `QA Rater` roles, plural foreign-language requirements (`Spanish speakers`, `communication skills in Spanish`), and standalone country residency requirements (`Resident in Spain...`) in `config.py` and `linkedin_scraper.py`.
- Block Hong Kong, Asia, and North America remote roles in `config.py`, and inspect Lever `categories.allLocations` plus `country` codes (alongside `SmartRecruiters` via shared `BLOCKED_DOMESTIC_COUNTRY_CODES`) so APAC postings without Europe/Ireland scope are rejected.
- Consolidate duplicated non-LinkedIn scraper loops in `main.py` into `process_standard_jobs` and `_deliver_job_alert`, ensuring failed Telegram deliveries stay unseen for retry instead of being marked seen.
- Add missing `WorkRemotely.eu` presentation (alongside `TechJobs.ie`) in `telegram_notifier.py`, deduplicate source badge/link resolution, escape URLs cleanly, and format boolean search queries in `<code>` tags.
- Close SQLite connections deterministically in `database.py` and `view_db.py`, and restrict HTML export links in `view_db.py` to `http://` / `https://` schemes.
- Run LinkedIn searches after the other sources so its synchronous 429 retry delay does not postpone their Telegram alerts.
- Filter remote contractor listings when an explicit `Locations:` country list excludes Ireland and does not include a broader eligible region such as Europe, the EU, EMEA, or Worldwide. A B2B contract label alone no longer makes a country-restricted role eligible.
- Reject Himalayas and Remotive jobs restricted to another country, including the UK and the Netherlands. Ireland-specific and broad scopes such as Europe, EMEA, or Worldwide remain eligible; UK-only search results are removed from LinkedIn targets.
