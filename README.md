# 🎯 QA / SDET Remote Job Intelligence & Automation Platform 🇮🇪 🇪🇺 🌍

[![Tests & Quality Gate](https://github.com/pegasovich/job-tracker/actions/workflows/tests.yml/badge.svg)](https://github.com/pegasovich/job-tracker/actions/workflows/tests.yml)
![Python Version](https://img.shields.io/badge/python-3.12%20%7C%203.13-blue.svg)
![Test Framework](https://img.shields.io/badge/tested_with-pytest-0A9EDC.svg)
![Code Coverage](https://img.shields.io/badge/coverage-core%2090%25%2B-brightgreen.svg)
![CI/CD](https://img.shields.io/badge/CI%2FCD-GitHub%20Actions-2088FF.svg)

An automated, multi-source job intelligence engine engineered for **QA & SDET professionals** seeking **Remote (Worldwide / Pan-European / Ireland)** and **B2B / Contractor** positions.

The platform continuously aggregates, parses, filters, deduplicates, and alerts on verified openings across **direct ATS systems, curated remote portals, and APIs**, eliminating recruiter noise, domestic residency restrictions, and misleading "remote" listings.

It also includes a user-triggered Chrome application assistant and an optional Gmail → Jira sync that records application updates and recruiter messages.

Python and Chrome extension test suites run in the automated **CI/CD Quality Gate**.

See [AGENTS.md](./AGENTS.md) for a concise architecture & invariants guide for AI coding assistants, and the [changelog](./CHANGELOG.md) for notable fixes and updates.

---

## 💡 What This Application Does

Searching for genuine international remote QA roles is fraught with friction:
1. **"Fake Remote" Listings:** Roles tagged as "Remote" that actually require domestic residency in Germany, Poland, France, Spain, or the UK due to local labor tax laws.
2. **False Positives:** Non-QA roles (Backend Engineers doing TDD, DevOps, Scrum Masters) cluttering search feeds.
3. **Information Fragmentation:** Tech jobs are scattered across global portals (LinkedIn), startup boards (Djinni), direct company ATS systems (Greenhouse, Lever), curated remote aggregators (Remotive, Himalayas), European tech hubs (DOU), and open APIs (Arbeitnow).
4. **Duplicate Spam:** The same role reposted across different boards or multi-device tracker runs.

**This application solves all of the above automatically:**
* 📡 **Aggregates Multiple High-Quality Sources** simultaneously with zero authentication risk.
* 🛡 **Applies Multi-Level Quality Filters** (Role Title Validation, Geo Eligibility, Strict Remote vs Commutable Hybrid Heuristics).
* 💰 **Extracts Transparent Salaries & B2B Rates** directly from structured API payloads and descriptions.
* 💾 **Deduplicates Across Runs** using an idempotent SQLite storage layer.
* 📱 **Dispatches Instant Telegram Alerts** with formatted cards, posting date/age, rule-based 0–100 match score (required skills weigh more than nice-to-have ones) + `Apply / Consider / Skip` verdict and freshness/repost flags, tech stack tags, salary badges, and direct links. `Skip` matches arrive as one daily list after 18:00 UTC.
* 🛠 **Reports Broken Sources** in Telegram: once when a source fails three polls in a row or goes silent for a week, and once when it recovers.

---

## 🌐 Integrated Job Providers

| Provider | Integration Type | Regional Focus | Highlights & Data Extracted | Status |
|---|---|---|---|---|
| 🔵 **LinkedIn** | Guest API (`seeMoreJobPostings`) | Ireland, Europe, Worldwide | Zero login/cookie risk; searches multiple targeted regions over the past 24 hours (up to 20 cards per slot); cloud-optimized adaptive rate-limit backoff (10-15s). | ✅ Enabled |
| 🟢 **Djinni.co** | Schema.org JSON-LD Parser | Pan-European & Worldwide | Structured Schema microdata; applicant location requirement validation; USD salary parsing. | ✅ Enabled |
| 🟡 **DOU** | Official RSS Feed (`feeds/?category=QA&remote`) | Europe, CEE, Remote & B2B | Real-time XML feed; full descriptions; automated B2B salary and country extraction. | ✅ Enabled |
| 🌐 **Arbeitnow** | Open REST API + vacancy-page text/Schema.org JSON-LD | European Union & Remote | Free public API; generic remote cards are verified against page location/security requirements so UK-only listings are not treated as Ireland-eligible; unavailable detail pages are deferred; non-English heuristics filter. | ✅ Enabled |
| 🌱 **Greenhouse** | Direct Company ATS (`boards-api.greenhouse.io`) | Worldwide & Remote-first | Direct carrier portal API for 40+ top tech companies (Stripe, Cloudflare, Datadog, Elastic, Toast, Intercom, etc.); zero recruiter middleman. | ✅ Enabled |
| ⚡ **Lever** | Direct Company ATS (`api.lever.co/v0/postings` + EU fallback `api.eu.lever.co`) | Worldwide & Remote-first | Direct career portal API for Metabase, CoinMarketCap, and EU-hosted Coinspaid with automatic EU workspace fallback on `404`; clean plain text descriptions. | ✅ Enabled |
| 🪐 **Ashby** | Direct Company ATS (`api.ashbyhq.com/posting-api`) | Worldwide & Remote-first | Direct career portal API for 24 tech companies with remote roles open to Ireland, Europe or worldwide (Linear, Kraken, n8n, Supabase, ElevenLabs, ClickUp, ClickHouse, Blockstream, Constructor, Trust Wallet, Cyberhaven, etc.); zero middleman. | ✅ Enabled |
| 🧩 **Workable** | Direct Company ATS (`apply.workable.com/api/v1/widget/accounts`) | Ireland, Europe & Remote | Keyless JSON widget API for Irish & EU tech boards (TEKenable, Seeq, Zyte); enforces Ireland/EU remote scope. | ✅ Enabled |
| 🏢 **SmartRecruiters** | Direct Company ATS (`api.smartrecruiters.com/v1/companies`) | Ireland, Europe & Global Remote | Keyless Postings API (`q=QA/SDET/Test`, hourly polled) with remote flag and domestic country filtering (Mirantis, Invisible Technologies, Version 1). | ✅ Enabled |
| 🧩 **Recruitee** | Direct Company ATS (`{company}.recruitee.com/api/offers/`) | Europe & Remote | Keyless JSON scraper wired and ready (hourly polled, structured salary); disabled until verified Ireland/EU remote English QA boards are added (2026-12-26 probe found 0). | ❌ Disabled |
| 🇪🇺 **Personio** | Direct Company ATS (`{company}.jobs.personio.de/xml`) | Europe / DACH & Remote | Keyless XXE-safe XML scraper wired and ready (hourly polled); disabled until verified Ireland/EU remote English QA boards are added (2026-12-26 probe found 0). | ❌ Disabled |
| 🏔️ **Himalayas** | Curated Remote REST API (`himalayas.app/jobs/api`) | Global & EMEA Remote | Pure 100% remote board; normalized location/timezone restrictions, detail-page verification for ambiguous country scopes, UTC+0/+1 Irish overlap verification, and salary parsing. | ✅ Enabled |
| 🟠 **Jobicy** | Public Remote Jobs API (`jobicy.com/api/jobs`) | Europe, Ireland & Worldwide | QA/SDET keyword feeds; requires explicit Ireland/Europe/worldwide eligibility; poll limited to once per hour; source link retained. | ✅ Enabled |
| 🌍 **Remote OK** | Public JSON API (`remoteok.com/api`) | Worldwide & regional remote | QA/SDET tag feeds; rejects country-ineligible and explicit hybrid/office roles; links to original listing. | ✅ Enabled |
| 🇮🇪 **TechJobs.ie** | Public Irish QA listings | Ireland | Only explicit remote roles with Ireland-compatible location scope; hourly polling; stores concise card metadata. | ✅ Enabled |
| 🇮🇪 **Back to Work Connect** | Public Irish job board (`backtoworkconnect.ie/search/job`) | Ireland, Europe & Worldwide where explicitly stated | Public paginated listings; filters to QA/SDET roles with Ireland-compatible remote scope, Kerry-area hybrid or Tralee/Killarney on-site; hourly polling. | ✅ Enabled |
| 🌐 **Jobgether** | Public JSON Search API (`jobgether.com/astroapi/ai/jobs.json`) | Ireland, Europe & Anywhere | Hourly polled full-remote QA/SDET feed (`locations=ireland`), 14-day freshness cutoff, non-English title & location filtering (card metadata only; `/offer/` pages are not fetched). | ✅ Enabled |
| 🇮🇪 **WorkRemote.ie** | Public category pages (`workremote.ie/remote-software-jobs-ireland/`, `remote-ai-jobs-ireland/`) | Ireland (Stamp 4 / eligible remote) | Hourly polled, `robots.txt`-compliant HTML parser; keeps strictly `eligible` fully remote QA/SDET roles. | ✅ Enabled |
| 🇮🇪 **Morgan McKinley** | Public Ireland technology listings (`morganmckinley.com/ie/jobs/discipline/technology-jobs`) | Ireland (remote, Kerry hybrid, Tralee/Killarney on-site) | Hourly polled across pages 1–4; fetches detail Schema.org JSON-LD only for QA/SDET titles and rejects distant hybrid/on-site roles. | ✅ Enabled |
| 🚀 **Remotive** | Curated Remote API (`remotive.com/api/remote-jobs`) | Worldwide & Pan-European | Curated 100% remote positions with structured candidate location requirements validation; salary extraction. | ✅ Enabled |
| 🌍 **WorkRemotely.eu** | Public Ireland contractor/freelance results | Ireland, Europe & Worldwide where explicitly stated | QA/SDET roles only; hourly polling; requires visible Ireland-compatible scope and keeps a short source note instead of copying descriptions. | ✅ Enabled |
| 🧳 **Working Nomads** | Public Remote JSON API (`workingnomads.com/api/exposed_jobs/`) | Global, Europe & CET-compatible remote | Keyless JSON feed; hourly polling; filters non-English raters & hybrid/onsite roles; parses B2B/contract tags. | ✅ Enabled |
| 🇪🇺 **EuroJobs** | Public REST API (`eurojobs.ai/api/v1/jobs`) | EU/EEA, Ireland & Europe remote | Keyless ATS-backed API; hourly polling; filters live/remote/IE-eligible QA/SDET titles, fetches `description_html` lazily, and links to public listing URLs for attribution. | ✅ Enabled |
| 🆓 **FreeHire** | Public Agent REST API (`freehire.me/api/v1/agent/jobs/search`) | Ireland-eligible remote | Keyless API queried with `category=qa&countries=ie&work_mode=remote&source_exclude=jobgether&posted_within_days=30&description_format=text`; hourly polling; reads `enrichment` salary & `reality` freshness/repost metadata and falls back from empty `url` to `apply_url`. | ✅ Enabled |
| 🇮🇪 **Reperio / RealTime / Archer** | Irish IT Recruitment Agencies (JSON-LD / WP Job Manager / RSS) | Ireland | Daily-rate contracts & remote, Kerry-hybrid or Tralee/Killarney on-site QA/SDET roles; hourly polling; extracts € day rates and strictly filters Dublin/Galway onsite & distant hybrid roles. | ✅ Enabled |
| 🔴 **No Fluff Jobs** | Internal REST API (`api/search/posting`) | Central & Western Europe | Polish domestic B2B market (JDG/PL residency required). | ❌ Disabled |
| 🟣 **JustJoin.it** | Candidate REST API (`api/candidate-api/offers`) | Europe, CEE & Global Remote | Polish domestic market (PLN currency / Polish B2B tax residency). | ❌ Disabled |
| 🟧 **Adzuna** | Official REST API (`api.adzuna.com`) | Ireland (`ie`) & UK (`gb`) | Paid developer subscription model; no dedicated Ireland endpoint. | ❌ Disabled |
| 🚫 **WeWorkRemotely** | RSS (`weworkremotely.com`) | — | Standard applications are gated behind paid WWR Pro (12-month commitment). Permanently removed — **do not re-add**. | 🚫 Removed |

---

## 🔍 Multi-Level Quality & Filtering Pipeline

Every incoming job posting passes through an automated filtering pipeline before an alert is dispatched:

```
Raw Job from Scraper
         │
         ▼
[ Level 0: Title & Role Validation ] ──► (Reject Non-QA Developer / DevOps / PM roles)
         │
         ▼
[ Level 1: Duplicate Check ] ──────────► (Skip if ID already seen in SQLite database)
         │
         ▼
[ Level 2: Workplace & Geo Filter ] ───► (Reject Onsite & Domestic Residency Locked roles)
         │                                (Allow Hybrid only in Co. Kerry, On-site only in Tralee & Killarney)
         ▼
[ Level 2.5: Polish Domestic Filter ] ─► (Reject Polish language requirements & domestic titles)
         │                                (pl jobLanguage, (k/m), Tester Manualny, etc.)
         ▼
[ Level 3: Country Eligibility ] ──────► (Verify Ireland / EU / Worldwide applicant suitability)
         │
         ▼
[ Formatting & Telegram Dispatch ] ────► (Send alert card & persist to SQLite with timestamp;
                                          Skip verdicts wait for the daily digest)
```

### 1. Level 0: Strict QA Title Validation & Non-QA Overrides
* **Positive Patterns:** Identifies genuine QA, SDET, SQA, Automation, Performance, and Software Testing titles.
* **Negative Overrides:** Eliminates false positives where "testing" or "quality" appears in non-IT or non-QA domains:
  * Pure Dev/Ops: *Software Engineer (Backend/Frontend/DevOps/SRE/Platform)*, *Scrum Master*, *Engineering Ops*.
  * Regulatory & Legal: *Compliance Lead (Testing)*, *Regulatory Testing Analyst*, *Internal Audit & Controls*, *SOX/KYC/AML*.
  * Cybersecurity & Pen-Testing: *Penetration Tester / Pen-Test Consultant*, *Ethical Hacker*.
  * Medical & Laboratory: *Clinical Testing Coordinator*, *Lab / Chemical / Swab Testing*.
  * Healthcare reviewers: *Registered Nurse*, *Medicare Utilization Management*, *Medical Necessity Reviewer*, and similar clinical QA/review roles, even when the title contains *Quality Assurance*.
  * Industrial & Materials: *Non-Destructive Testing (NDT)*, *Soil & Concrete Testing*, *Materials Testing Technician*.
  * Marketing & Growth: *A/B Testing Specialist*, *Conversion Rate Optimization (CRO)*.

### 2. Level 1: Idempotent Deduplication
Stores processed IDs in SQLite (`jobs_seen.db`). Duplicate items trigger `INSERT OR IGNORE`, preventing redundant alerts and guaranteeing idempotency across parallel or multi-machine runs.

### 3. Level 2: Cross-Source Geo-Blocking (US Domestic & Overseas Restrictions)
* **Universal Remote:** Roles open to candidates Worldwide, Pan-European, EU, or Ireland are approved.
* **Domestic US & Incompatible Region Block:** Blocks domestic remote positions labeled as `Remote US`, `US Remote`, `Remote (US)`, `United States`, `Canada`, `UK-only`, `Latam`, `APAC`, `India`, etc., directly across all providers (Greenhouse, Lever, Arbeitnow, Remotive, DOU, Djinni, LinkedIn). Arbeitnow also checks vacancy-page text and Schema.org `applicantLocationRequirements` when its API only says `Remote/Home Based` or `Remote job`; ambiguous cards are deferred when the detail page cannot be fetched.
* **Commutable Hybrid Radius:** Hybrid roles are rejected unless within reasonable daily/weekly commute distance to South-West Ireland (Co. Kerry, Cahersiveen, Tralee, Killarney).
* **Local On-site Towns:** Fully on-site roles pass only in Tralee and Killarney (`ONSITE_ALLOWED_TOWNS` in `config.py`), from LinkedIn, Back to Work Connect, Morgan McKinley, Reperio, RealTime and Archer. Pharma, food and factory quality roles in Kerry are rejected unless the posting mentions software testing.

### 4. Level 3: Description Stop-Pattern & Domestic Salary Gate
* Scans full job descriptions for domestic restrictions:
  * US state compensation disclosures (*"USA base pay range"*, *"base pay range (all other U.S. states)"*).
  * Domestic work authorization mandates (*"authorized to work in the US"*, *"remote within the US only"*).
  * U.S.-person requirements, including roles requiring a U.S. Person, U.S. citizenship, or U.S. lawful permanent residency, even when an aggregator labels the role worldwide.
  * Foreign country residency locked clauses (*"must be resident in Germany"*, *"looking for an SDET based in Poland"*).
  * Full US working days (*"must work US Pacific hours"*, *"Working hours: 9am to 6pm Eastern Time"*, or an overlap of 6+ hours with Eastern / 4+ hours with Pacific time). Smaller overlaps pass with a `US hours` flag in the alert.
* Clauses that include Ireland pass: *"must be based in the European Union"*, *"based in Cork, Ireland"*, *"the UK or Ireland"*, or a country list with Ireland in it. A company's office or team location is not treated as a candidate requirement.

### 5. Level 3.5: Polish Domestic & Language Filtering
* **No Fluff Jobs:** Rejects offers tagged with `pl` / `jobLanguage: pl` requirements.
* **JustJoin.it:** Rejects offers requiring Polish language (`code: pl`).
* **Required vs. nice-to-have languages:** Rejects roles that require a language other than English, but keeps roles where it is only a plus.
* **Title Filtering:** Drops Polish-domestic titles (`Tester Manualny`, `Tester Automatyzujący`, `Specjalista ds. Testów`, and gender parity markers `(k/m)`, `(m/k)`).
* **Benefit:** Eliminates 80-90% of Poland-locked internal noise, forwarding only genuine English-language international contracts.

---

## 🧪 SDET & Quality Engineering Architecture

Web scrapers and regex filters operate in volatile environments where target DOM structures change and edge cases occur frequently. This project treats test automation as a first-class citizen:

```
job-tracker/
├── .github/workflows/
│   ├── gmail_jira_sync.yml    # Reusable Gmail -> Jira evidence & status sync (SHA/hash-pinned)
│   ├── tests.yml              # CI/CD: Pytest + coverage + extension Node tests + secret check on push/PR
│   └── tracker_cron.yml       # Scheduled 24/7 cloud execution & jobs_seen.db Git sync
├── chrome-extension/          # Manifest V3 AI Job Application Assistant
│   ├── manifest.json          # Extension manifest (DOU, Djinni, LinkedIn, ATS)
│   ├── background.js          # Service worker (Gemini Flash API & multi-model fallback)
│   ├── content.js             # DOM parser for <textarea> & Froala rich-text editors
│   ├── content.css            # Injected UI toolbar styles
│   ├── popup.html             # Settings UI (API keys, Candidate Profile, Tone)
│   ├── popup.js               # Settings, current-tab autofill and frame access
│   ├── universal-autofill.js  # Contact/address autofill on the active page and accessible frames
│   ├── tests/                 # Node unit tests for universal-autofill.js
│   ├── icons/                 # Extension icons
│   └── README.md              # Extension installation and usage guide
├── tests/                     # Python unit and parameterized tests
│   ├── conftest.py            # Pytest fixtures (tmp_path DB, test clients, dummy jobs)
│   ├── test_filters.py        # Workplace/geo/Polish/rotation/guard rules
│   ├── test_database.py       # SQLite persistence, merge_from, sync & rotation cursor tests
│   ├── test_gmail_jira_sync.py # Gmail -> Jira classification, matching & log-safety tests
│   ├── test_notifier.py       # Telegram API client, escaping & source badge tests
│   ├── test_new_remote_sources.py # Jobicy, Remote OK, WorkRemotely.eu, TechJobs.ie & language tests
│   ├── test_view_db.py        # DB CLI stats & safe CSV/HTML export tests
│   └── test_*.py              # Per-scraper parsing and filtering tests
├── AGENTS.md                  # Architecture, invariants & quick context for AI assistants
├── CHANGELOG.md               # Notable project updates
├── description_archive.py     # Local SQLite archive for delivered job descriptions & Telegram exports
├── job_scorer.py              # Rule-based 0-100 match scorer using QA Skills Atlas taxonomy
├── telegram_responses.py      # Answer buttons under Telegram job cards
├── applications_to_jira.py    # Jira cards for jobs marked as applied in Telegram
├── gmail_jira_sync.py         # Gmail -> Jira application update & PDF evidence sync
├── knowledge-base/            # QA Skills Atlas viewer, Jira/Telegram sync & graph builder
├── promo-video/               # Remotion 2K/60fps full walkthrough + 96-second highlights video source
├── configure_github_secrets.py # One-time local OAuth + GitHub secret setup helper
├── main.py                    # Main orchestrator, shared filter/delivery pipeline & rotation
├── config.py                  # Search queries, regional targets, rate limits & filter patterns
├── database.py                # SQLite storage layer with safe merge & rotation state
├── linkedin_scraper.py        # LinkedIn Guest API scraper & shared classifiers
├── djinni_scraper.py          # Djinni JSON-LD scraper & geo verification
├── dou_scraper.py             # DOU RSS feed scraper
├── nofluff_scraper.py         # No Fluff Jobs REST API scraper with Polish filtering
├── justjoin_scraper.py        # JustJoin.it candidate API scraper with language filtering
├── adzuna_scraper.py          # Adzuna REST API scraper (IE & UK)
├── arbeitnow_scraper.py       # Arbeitnow API scraper with page text/JSON-LD scope validation
├── greenhouse_scraper.py      # Greenhouse Direct Company ATS scraper
├── lever_scraper.py           # Lever Direct Company ATS scraper (with api.eu.lever.co fallback)
├── ashby_scraper.py           # Ashby Direct Company ATS scraper
├── workable_scraper.py        # Workable Direct Company ATS scraper
├── smartrecruiters_scraper.py # SmartRecruiters Direct Company ATS scraper
├── recruitee_scraper.py       # Recruitee Direct Company ATS scraper (ready, disabled by default)
├── personio_scraper.py        # Personio XML ATS scraper (XXE-safe, ready, disabled by default)
├── himalayas_scraper.py       # Himalayas Curated Remote REST API scraper
├── remotive_scraper.py        # Remotive curated remote API scraper
├── jobicy_scraper.py          # Jobicy public remote jobs API & Ireland eligibility filter
├── remoteok_scraper.py        # Remote OK public JSON feed & location filter
├── techjobs_ie_scraper.py     # TechJobs.ie Irish remote QA listings
├── workremotely_eu_scraper.py # WorkRemotely.eu Ireland contractor results
├── workingnomads_scraper.py   # Working Nomads public remote JSON feed scraper
├── eurojobs_scraper.py        # EuroJobs public REST API scraper (EU/IE remote QA/SDET)
├── freehire_scraper.py        # FreeHire public agent API scraper (IE remote QA/SDET)
├── irish_agencies_scraper.py  # Reperio, RealTime & Archer Irish contract/remote scrapers
├── scraper_utils.py           # Safe XML parsing (XXE/DTD block), HTTP URL checks & parallel ATS fetcher
├── view_db.py                 # Database CLI inspector, source health (--health), search & safe CSV/HTML exporter
├── discover_ats_boards.py     # Manual CLI helper to discover verified QA/SDET ATS slugs from jobseek/storesignalhq CSVs
├── telegram_notifier.py       # Telegram Bot API notification engine
├── source_monitor.py          # Broken/silent source detection & Telegram notices
├── check_secrets.py           # CI check for secrets in tracked files and ZIP archives
├── pytest.ini                 # Pytest configuration & test discovery settings
├── requirements-gmail-sync.txt # Hash-pinned ReportLab PDF dependency for Gmail sync
└── requirements-dev.txt       # Test dependencies (pytest, pytest-cov, flake8)
```

### Automated CI/CD Pipeline (GitHub Actions)
Every `git push` and Pull Request automatically triggers the test pipeline:
1. Provisions an Ubuntu runner on Python 3.12.
2. Installs runtime and testing dependencies with pip caching.
3. Runs the Python test suite with coverage (`pytest --cov=. --cov-report=term-missing`) and Chrome extension tests with Node.js.
4. Enforces the Quality Gate before merging.

### Telegram Answer Buttons

Each job card has buttons for the candidate's decision: «Откликнулся», «Не тот стек», «Не та страна», «Мало платят» and «Другое». No server is needed: the next cloud run (up to 30 minutes later) reads the press and replaces the buttons with a mark such as «✅ Отклик 23 декабря». An application is added to Jira as `Applied / Waiting`, unless the employer's email has already created that card. Reasons are stored encrypted for later analysis and do not change filtering.

### Gmail → Jira Application Updates

The reusable [`gmail_jira_sync.yml`](./.github/workflows/gmail_jira_sync.yml) job runs inside `tracker_cron.yml` whenever the existing cron-job.org scheduler dispatches the tracker (every 30 minutes). It runs on GitHub-hosted infrastructure, so no computer needs to stay on and there is no separate Gmail timer. It recognizes clear application receipts (including LinkedIn Easy Apply `"your application was sent"`, DOU confirmations from `dou.ua`, and employer confirmations that Gmail categorized as Promotions), screening/interview invitations, assessment requests, offers, rejections, and verified LinkedIn InMail / recruiter message notifications (excluding Sponsored InMail ads, hiring-trends/feed digests, collaborative-article prompts, and social noise); updates matching cards or creates `linkedin-message` tasks in Jira project `JA`; adds an English comment with a direct Gmail link; attaches a PDF export of the email as evidence; and sends optional Telegram alerts for recent LinkedIn messages. DOU Daily/newsletter messages remain ignored, and DOU receipts are accepted only when their text clearly confirms an application. LinkedIn Easy Apply uses the employer named in the notification subject before matching words from its job description to existing Jira cards. Direct Telegram recruiter chats remain manual.

The repository Actions secrets are configured once in GitHub, and `GMAIL_REFRESH_TOKEN` reads a dedicated job-search Gmail mailbox fed by selective forwarding filters (keeping the primary personal mailbox isolated). A new computer needs no local Gmail OAuth file or Jira token to run the cloud workflows. Use [`docs/GMAIL_JIRA_SETUP.md`](./docs/GMAIL_JIRA_SETUP.md) only when configuring another repository or rotating credentials (including `--gmail-only` in `configure_github_secrets.py` to rotate Gmail OAuth without re-entering Jira tokens). The workflow uses Gmail read-only access and does not store message content or message IDs in the repository.

#### Jira application tracking and Kanban workflow

The sync writes Jira `Task` issues to project `JA`. For a safely matched employer email, it adds a comment with the event, date, status rationale, and Gmail link, attaches a PDF copy of the message, and moves the issue forward when the email clearly supports a status change. The tracked statuses are `Applied / Waiting`, `Screening`, `Interview`, `Assessment`, `Offer`, and `Rejected`. A rejection can update an issue from any earlier stage; other known statuses do not move backward.

LinkedIn recruiter messages are recorded as separate tasks with the `linkedin-message` label. Djinni message tasks can carry `djinni-message`. Emails that cannot be matched safely are marked `email-needs-review` so they can be checked manually. An exact employer-and-role summary reuses an existing application task, including review cards with a generated date suffix, so tied fuzzy scores do not create another copy of the same role. Issue summaries identify the employer and role when known; descriptions record the event and message date.

An application email that explicitly names its employer in the subject uses that company before incidental body text can match an existing issue. The repository automates issue creation, comments, evidence, matching, and Jira status updates. Jira itself controls the Kanban board and its column-to-status mapping; this workflow does not create or configure the board. See [`docs/GMAIL_JIRA_SETUP.md`](./docs/GMAIL_JIRA_SETUP.md) for the matching and review rules.

### QA Skills Atlas

The local [`knowledge-base/`](./knowledge-base/) page turns requirements from vacancy descriptions into a source-linked graph. Its 3D view, search, category filters, frequency counts, and evidence panel run in the browser without sending data to a service. Drag the graph to rotate it, use the mouse wheel, **+ / −** buttons, or the zoom slider to set a scale from 55% to 500%; focus the slider and press the arrow keys for precise 1% adjustments. Press **⛶** (or `F`) for fullscreen graph mode (`Esc` to exit), and choose **All skills** to clear a category filter; the workspace and 3D projection automatically scale to fill large monitors. Start it from the repository root with `python -m http.server 8765 --bind 127.0.0.1 --directory knowledge-base` and open `http://127.0.0.1:8765/`. `main.py` archives delivered job descriptions locally in `knowledge-base/data/job_descriptions.db` (ignored by Git), and `python knowledge-base/sync_vacancies.py` links Jira project `JA` cards with `jobs_seen.db`, cached descriptions, and optional Telegram Desktop exports (`result.json`), normalizes skills against a canonical QA/SDET taxonomy (rule-based or optional `--use-gemini`), and rebuilds `graph.json`. On GitHub Actions, `tracker_cron.yml` uses `actions/cache` for `job_descriptions.db` and runs `sync-knowledge-base` after `gmail-jira-sync` and `track-jobs`, automatically committing updated `knowledge-base/data/graph.json` whenever graph sources or skills change (using `--use-gemini` if the optional `GEMINI_API_KEY` secret is set). Treat base-branch Actions caches as readable by pull request workflows in this public repository; keep cached content to public vacancy text only, and never cache tokens, email evidence, or private Telegram messages ([GitHub cache security guidance](https://docs.github.com/en/actions/reference/workflows-and-actions/dependency-caching)). Keep raw `vacancies.json` and `job_descriptions.db` ignored by Git.

---

## 🚀 Quick Start

### 1. Prerequisites & Installation
```bash
git clone https://github.com/pegasovich/job-tracker.git
cd job-tracker

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install runtime and testing dependencies
pip install -r requirements-dev.txt
```

### 2. Configuration Setup
Create a `.env` file in the root directory (refer to `.env.example`):
```env
# Required for Telegram notifications:
TELEGRAM_BOT_TOKEN=your_bot_token_from_botfather
TELEGRAM_CHAT_ID=your_telegram_chat_id

# Optional: Adzuna API (free registration on https://developer.adzuna.com/)
ADZUNA_APP_ID=your_adzuna_app_id
ADZUNA_APP_KEY=your_adzuna_app_key
```
*(If Adzuna credentials are left empty, the tracker skips Adzuna and continues with the other enabled providers.)*

### 3. Running the Test Suite
```bash
# Run the Python unit test suite
pytest -q

# Run with coverage report
pytest --cov=. --cov-report=term-missing
```

### 4. Running the Tracker Locally
```bash
# Dry run: search and display matches in the console without sending Telegram messages
python main.py --dry-run

# Smoke test: runs a single query to verify connectivity
python main.py --test --dry-run

# Production run: execute scan across all providers and dispatch alerts
python main.py

# Continuous monitoring: run scan periodically every N minutes (e.g. every 60 mins)
python main.py --interval 60
```

### 5. ☁️ 24/7 Cloud Automation via External Scheduler (cron-job.org)
The platform includes an automated cloud workflow (`.github/workflows/tracker_cron.yml`) triggered 24/7 via GitHub REST API dispatch (`workflow_dispatch`), running completely free on GitHub-hosted runners without keeping your local computer powered on:

1. **Why External Dispatch?**
   * GitHub Actions native cron schedules (`schedule:`) suffer from significant delays (up to several hours) or dropped runs during shared queue congestion.
   * Triggering via `workflow_dispatch` through the GitHub REST API bypasses the delayed cron queue entirely and starts the job immediately (within 5–10 seconds).
2. **Setting Up 24/7 Free Scheduler (e.g. [cron-job.org](https://cron-job.org)):**
   * **Target URL:** `https://api.github.com/repos/pegasovich/job-tracker/actions/workflows/tracker_cron.yml/dispatches`
   * **Method:** `POST`
   * **Schedule:** Every 30 minutes (or custom cron `15,45 * * * *`)
   * **Headers:**
     * `Accept: application/vnd.github+json`
     * `Authorization: Bearer <GITHUB_TOKEN>` (fine-grained PAT scoped only to this repository with `Actions: Read and write`; avoid broad `gh auth token` credentials)
     * `Content-Type: application/json`
     * `X-GitHub-Api-Version: 2022-11-28`
     * `User-Agent: cron-job-org`
   * **Request Body:** `{"ref":"main"}`
3. **State Persistence (Git Scraping):** Automatically commits and pushes the updated `jobs_seen.db` back to the repository so duplicate alerts are never sent across runs.
4. **Cloud-Optimized Rate Limiting:**
   * Unlike residential home IPs, cloud data centers (e.g. GitHub/Azure) encounter aggressive `429 Too Many Requests` thresholds from LinkedIn's guest API.
   * Each half-hour Actions run queries one LinkedIn rotation slot (up to 2 pages / 20 cards over the past 24 hours via `r86400`) following `LINKEDIN_REGION_SCHEDULE`: of every 6 runs, 3 search Ireland, 2 Europe and 1 Worldwide. Each region alternates between 2 broad boolean keyword groups, so the full 12-slot rotation takes about 6 hours. Ireland is searched every ~1 hour. GitHub Actions picks the slot from the clock; local runs use a cursor stored in `jobs_seen.db`.
   * LinkedIn's guest search ignores its remote-only filter, so queries also ask for remote work in words (`LINKEDIN_REMOTE_PHRASES`), and each card is still checked locally.
   * LinkedIn pagination is capped at two pages per run (`LINKEDIN_MAX_PAGES=2`, `LINKEDIN_SEARCH_LIMIT=20`; `1` in `--test`). Detail requests for unseen candidates are capped at `LINKEDIN_MAX_DETAIL_FETCHES=8` per run after free local title/geo filtering. Each search page request uses one retry (`LINKEDIN_MAX_RETRIES=1`, `LINKEDIN_RETRY_BASE_WAIT=10s`); if page 2 fails with 429, page 1 cards are still processed, and after a page-1 429 the rotation moves on and retries that pair in the next cycle.
   * A detail fetch that fails with 429 stops further detail fetches in that run and leaves deferred jobs unseen so they can be retried in the next cycle. The other job sources run before LinkedIn, so a LinkedIn backoff does not postpone their alerts.
5. **Repository Secrets:** Add your credentials under **Settings ➔ Secrets and variables ➔ Actions ➔ New repository secret**:
   * `TELEGRAM_BOT_TOKEN`
   * `TELEGRAM_CHAT_ID`
   * `ADZUNA_APP_ID` *(optional)*
   * `ADZUNA_APP_KEY` *(optional)*
6. **Manual Run:** Trigger anytime from the **Actions** tab ➔ **Remote QA Job Tracker** ➔ **Run workflow**.

---

## 🧩 Chrome Extension: Job Apply AI (Gemini Powered)

Located in [`chrome-extension/`](./chrome-extension/): A lightweight Manifest V3 browser extension that automatically analyzes job descriptions and drafts tailored, honest cover letters directly into application forms.

* **Supported Platforms:** DOU, Djinni, LinkedIn, Robota.ua, Work.ua, PeopleForce, Greenhouse, Lever, Workable, Breezy HR, Recruitee, and SmartRecruiters. Contact autofill can also run on the active tab after the user grants access.
* **Cross-Site Contact Autofill:** On demand, fills recognized contact fields from the saved profile on the active page. Given and family name fields are corrected to the saved profile values even when a site prefilled a different spelling; other existing values are left untouched. It selects a phone prefix from the saved international number, checks accessible embedded frames, and never submits the application.
* **Rich-Text & Plain Text Support:** Seamlessly autofills both native `<textarea>` and rich-text editors (Froala, contenteditable) with proper DOM change events.
* **AI Engine:** Uses the Google Gemini API with a user-provided API key. The extension selects available Gemini models and falls back when a model is unavailable.
* **Anti-Hallucination & Transferable Skills:** Strictly enforces truthful positioning based on the candidate's actual profile; bridges skill gaps via fundamental engineering concepts without fabricating experience.
* **Question-Specific Screening Answers:** On Djinni, each recruiter question uses the prompt above its field and the saved candidate profile. Clicking again generates a fresh variation from the previous draft without inventing unsupported skills. Screening and cover-letter toolbars also include a **📋 Question Bank** button for 1-click insertion of saved `Label :: Answer` templates from `chrome.storage.sync` without calling Gemini.
* **Paste-Ready Cover Letters:** Generates only the final application text, filters model-marked reasoning, and follows the selected concise/detailed format (85/120 words, respectively) without analysis, checklists, or draft notes. Both cover letters and screening answers share the anti-AI cliché blocklist, with optional **Stop Slop** (active voice, no filler, no em dashes) and custom **do-not-use** terms in the popup settings.
* **Data & Permissions:** The API key, profile, and contact settings use Chrome's sync storage. Cover-letter and recruiter-answer requests send the saved profile and relevant job or question text to Gemini. Form autofill is user-triggered, uses temporary access to the active tab (and asks for permission when needed for embedded forms), and never submits an application.
* **Installation:** Open `chrome://extensions/` ➔ Enable Developer Mode ➔ **Load unpacked** ➔ Select `chrome-extension/`.
* For setup details and examples, see the [Chrome extension guide](./chrome-extension/README.md).

---

## 🛠 Tech Stack

* **Language:** Python 3.12
* **Testing Framework:** Pytest, Pytest-Cov, Unittest.Mock, and the Node.js test runner for the Chrome extension
* **CI/CD:** GitHub Actions 24/7 Cloud Automation & Quality Gate
* **Persistence:** SQLite3 (idempotent schemas, Git-backed sync via `merge_from`)
* **Networking & Parsing:** Standard library (`urllib.request`, `html.parser`, `xml.etree.ElementTree`, `json`)
* **Integrations:** Telegram Bot API, LinkedIn Guest API, Djinni Schema.org, DOU RSS, Arbeitnow API, Greenhouse/Lever/Ashby/Workable/SmartRecruiters ATS, Himalayas API, Remotive API, Jobicy API, Remote OK JSON, Working Nomads JSON, TechJobs.ie, Back to Work Connect, Jobgether JSON API, WorkRemote.ie, Morgan McKinley IE, WorkRemotely.eu, Reperio/RealTime/Archer Irish agencies
* **AI Extension:** Chrome Manifest V3, Google Gemini API, frame-aware form autofill, Froala & DOM parser

---

## 💻 Continuing Work on a Laptop (Step-by-Step Guide)

When switching to your laptop, follow this quick checklist to resume seamlessly:

### 1. Pull the Latest Repository
```bash
git pull origin main
```
*(Or `git clone https://github.com/pegasovich/job-tracker.git` if cloning fresh).*

### 2. Environment Setup
```bash
# Python 3.12+ recommended
python -m venv .venv

# Activate on Windows:
.venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
pip install -r requirements-dev.txt
# Optional: if running or testing Gmail PDF export locally
pip install --require-hashes --no-deps -r requirements-gmail-sync.txt
```

### 3. Configure Local Credentials
Create a `.env` file in the project root (only needed if running `main.py` locally; cloud secrets already live in GitHub Actions):
```env
TELEGRAM_BOT_TOKEN=your_telegram_bot_token
TELEGRAM_CHAT_ID=your_telegram_chat_id
ADZUNA_APP_ID=your_adzuna_app_id
ADZUNA_APP_KEY=your_adzuna_app_key
```

### 4. Verify Local Tests
```bash
pytest -q

# If Node.js 22+ is installed, also run Chrome extension tests:
node --test chrome-extension/tests/*.test.js
```

### 5. Load the Chrome Extension on Laptop
1. Open Google Chrome on your laptop and go to `chrome://extensions/`.
2. Enable **Developer mode** (top-right).
3. Click **Load unpacked** (top-left) and select the `chrome-extension/` folder from this repo.
4. Click the extension icon ✨ in Chrome and confirm your Gemini API key and profile details are saved (settings automatically sync if signed into the same Chrome profile).

### 6. Cloud Automation (24/7 Monitoring)
* **Zero laptop dependencies:** Both the job tracker (`tracker_cron.yml`) and Gmail → Jira sync (`gmail_jira_sync.yml`) run in the cloud every 30 minutes via `cron-job.org` calling `workflow_dispatch`.
* GitHub repository secrets (`TELEGRAM_*`, `GMAIL_*`, `JIRA_*`) stay on GitHub — no OAuth JSON or Jira API token is needed on the new laptop unless rotating credentials (see [`docs/GMAIL_JIRA_SETUP.md`](./docs/GMAIL_JIRA_SETUP.md)).
* Any seen jobs are automatically synchronized and merged back into `jobs_seen.db`.

---

## 📄 License
This project is open-source and available under the [MIT License](LICENSE).
