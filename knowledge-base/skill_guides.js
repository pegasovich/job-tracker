/* Static study-scope guides for QA Skills Atlas.
 * Loaded via <script> so it works on both http://127.0.0.1 and file://.
 * Kept separate from data/graph.json so CI sync never overwrites it.
 */
window.QA_SKILL_GUIDES = {
  // --- Testing ---
  manual_testing: {
    summary: "Structured, human-driven verification of product behavior against requirements, edge cases, and real user workflows.",
    mustKnow: [
      "Derive positive, negative, and boundary test scenarios from specs",
      "Execute structured test runs and record clear pass/fail evidence",
      "Write reproducible bug reports with steps, expected/actual, and severity",
      "Combine scripted checks with focused exploratory sessions"
    ],
    nextLevel: [
      "Spot ambiguities in requirements before development starts",
      "Balance manual regression effort with risk-based automation candidates"
    ],
    practice: [
      "Write a concise test checklist and 3 high-signal bug reports for a checkout or login flow"
    ]
  },
  functional_testing: {
    summary: "Verifying that each feature behaves correctly according to business rules, acceptance criteria, and user expectations.",
    mustKnow: [
      "Map acceptance criteria to positive, negative, and permission test cases",
      "Validate input handling, error states, and state transitions",
      "Verify data persistence across reloads, sessions, and API calls"
    ],
    nextLevel: [
      "Model complex business rules using decision tables and state diagrams",
      "Check cross-feature side effects and backward compatibility"
    ],
    practice: [
      "Create a decision table for a multi-rule discount or subscription feature"
    ]
  },
  regression_testing: {
    summary: "Confirming that recent changes, bug fixes, or refactors have not broken existing working functionality.",
    mustKnow: [
      "Select regression scope based on changed code, dependencies, and risk",
      "Distinguish full regression vs. targeted/partial regression vs. smoke",
      "Keep regression suites lean by pruning obsolete or flaky checks"
    ],
    nextLevel: [
      "Design a tiered suite (PR smoke, nightly core, pre-release full)",
      "Track regression escape rate and execution time trends"
    ],
    practice: [
      "Split an existing test list into 10-minute smoke, PR check, and nightly regression tiers"
    ]
  },
  integration_testing: {
    summary: "Testing how modules, services, databases, queues, and third-party APIs interact across boundaries.",
    mustKnow: [
      "Verify request/response contracts, status codes, and serialization",
      "Test failure modes: timeouts, retries, partial failures, and bad payloads",
      "Understand stubbing/mocking vs. real dependency testing"
    ],
    nextLevel: [
      "Validate idempotency, transactional consistency, and event ordering",
      "Isolate test data when running integration tests in parallel CI"
    ],
    practice: [
      "Write integration tests covering a happy path, 4xx error, and dependency timeout"
    ]
  },
  e2e_testing: {
    summary: "Validating critical user journeys end-to-end across UI, backend services, databases, and external integrations.",
    mustKnow: [
      "Focus E2E tests on high-value business flows (not every edge case)",
      "Manage test data setup/teardown cleanly to avoid order dependence",
      "Keep E2E assertions resilient against UI timing and async rendering"
    ],
    nextLevel: [
      "Apply the test pyramid: push low-level permutations down to API/unit tests",
      "Diagnose and eliminate flaky E2E tests using traces, video, and logs"
    ],
    practice: [
      "Automate one full user journey with API-seeded test data and trace capture on failure"
    ]
  },
  smoke_testing: {
    summary: "Fast, shallow build-verification checks run right after deployment to confirm the app is alive and testable.",
    mustKnow: [
      "Pick the smallest set of checks that prove core routes and dependencies work",
      "Distinguish smoke testing (broad & shallow) from sanity testing (narrow & deep)",
      "Gate further regression or release promotion on smoke results"
    ],
    nextLevel: [
      "Automate smoke tests to finish in under 5 minutes inside deploy pipelines"
    ],
    practice: [
      "Define a 5-step post-deploy smoke checklist covering auth, core action, and health endpoint"
    ]
  },
  exploratory_testing: {
    summary: "Simultaneous learning, test design, and execution to uncover unexpected defects scripted cases miss.",
    mustKnow: [
      "Use session-based charters with a clear goal, scope, and timebox",
      "Apply heuristics (interruptions, extremes, concurrency, bad network, empty states)",
      "Take structured notes of areas tested, risks found, and follow-up questions"
    ],
    nextLevel: [
      "Turn recurring exploratory findings into permanent automated checks",
      "Run focused bug bashes or pair exploratory sessions with developers"
    ],
    practice: [
      "Run a 30-minute chartered exploratory session on a form-heavy page and summarize risks"
    ]
  },
  uat: {
    summary: "User Acceptance Testing validates that a release satisfies real business workflows and stakeholder expectations before go-live.",
    mustKnow: [
      "Translate business scenarios into clear, jargon-free UAT scripts",
      "Coordinate sign-off, defect triage, and workaround documentation with stakeholders",
      "Ensure UAT environment and test data mirror production behavior"
    ],
    nextLevel: [
      "Separate UAT defects from new feature requests and change requests",
      "Track acceptance criteria readiness before opening the UAT window"
    ],
    practice: [
      "Draft a short UAT sign-off checklist with pass criteria and open-risk notes"
    ]
  },
  system_testing: {
    summary: "Testing the complete, integrated system as a whole against functional and non-functional requirements.",
    mustKnow: [
      "Validate full-system workflows in a production-like staging environment",
      "Include configuration, permissions, integrations, and basic non-functional checks",
      "Verify deployment artifacts, environment variables, and database migrations"
    ],
    nextLevel: [
      "Check cross-service data flow, backup/recovery behavior, and observability signals"
    ],
    practice: [
      "Map out a system test plan covering UI, API, DB, and third-party touchpoints"
    ]
  },
  ui_testing: {
    summary: "Checking visual presentation, layout stability, interactivity, and state feedback across user interfaces.",
    mustKnow: [
      "Verify form validation, loading/empty/error states, modals, and navigation",
      "Check keyboard focus, tab order, text overflow, and alignment",
      "Inspect DOM, console errors, and failed network requests via DevTools"
    ],
    nextLevel: [
      "Use visual regression tools carefully with masked dynamic regions",
      "Separate functional UI checks from pixel-level snapshot checks"
    ],
    practice: [
      "Audit a complex page for empty, loading, error, and long-text edge states"
    ]
  },
  web_testing: {
    summary: "Testing browser-based applications across rendering, routing, cookies/storage, network behavior, and security basics.",
    mustKnow: [
      "Verify browser history, deep links, refresh persistence, and multi-tab behavior",
      "Inspect cookies, localStorage/sessionStorage, CORS, and network waterfall",
      "Test degraded network conditions (slow 3G, offline, aborted requests)"
    ],
    nextLevel: [
      "Debug caching headers, service workers, and SPA hydration issues"
    ],
    practice: [
      "Use DevTools Network throttling to test a form submission under slow/offline states"
    ]
  },
  mobile_testing: {
    summary: "Verifying native, hybrid, and mobile web apps across iOS and Android devices, OS versions, and mobile constraints.",
    mustKnow: [
      "Test lifecycle events: backgrounding, app switching, kill/relaunch, deep links",
      "Check permissions (camera, location, notifications), orientation, and keyboards",
      "Test on real devices + emulators/simulators across OS versions and screen sizes"
    ],
    nextLevel: [
      "Inspect device logs (adb logcat / Xcode Console) and crash reports",
      "Test offline sync, battery/memory impact, and app upgrade migrations"
    ],
    practice: [
      "Write a mobile test matrix covering 2 Android + 2 iOS device/OS scenarios and network drops"
    ]
  },
  cross_browser_testing: {
    summary: "Ensuring consistent layout and functionality across Chrome, Firefox, Safari/WebKit, and Edge.",
    mustKnow: [
      "Know common differences (WebKit vs. Chromium CSS, date inputs, flexbox, cookies)",
      "Prioritize browser/OS matrix from actual user analytics rather than testing everything",
      "Run automated cross-browser checks in CI or cloud grids (BrowserStack/Playwright)"
    ],
    nextLevel: [
      "Design parallel CI matrices so Safari/Firefox checks do not bottleneck PR feedback"
    ],
    practice: [
      "Configure Playwright to run a test spec across Chromium, Firefox, and WebKit"
    ]
  },
  responsive_testing: {
    summary: "Validating that layouts, navigation, typography, and controls adapt cleanly across desktop, tablet, and mobile viewports.",
    mustKnow: [
      "Test at real CSS breakpoints plus narrow mobile widths (360px) and ultrawide screens",
      "Check horizontal overflow, overlapping elements, sticky headers, and touch target sizes",
      "Verify tables, menus, and modals remain usable on touchscreens"
    ],
    nextLevel: [
      "Automate viewport sweeps for overflow and screenshot diffs at key breakpoints"
    ],
    practice: [
      "Check a responsive page at 360px, 768px, 1280px, and 1920px for layout regressions"
    ]
  },
  accessibility_wcag: {
    summary: "Ensuring digital products are usable by people with disabilities and conform to WCAG 2.1/2.2 AA standards.",
    mustKnow: [
      "Test full keyboard navigation, visible focus states, and modal focus trapping",
      "Check semantic HTML, labels, alt text, color contrast, and zoom/reflow",
      "Run automated audits (axe-core / Lighthouse) and know what they miss"
    ],
    nextLevel: [
      "Test key flows with a screen reader (NVDA, VoiceOver, or TalkBack)",
      "Understand ARIA roles, live regions, and accessible error announcements"
    ],
    practice: [
      "Run an axe audit in Playwright and manually complete one form using only the keyboard"
    ],
    resources: [
      { label: "WCAG 2.2 Quick Reference", url: "https://www.w3.org/WAI/WCAG22/quickref/" }
    ]
  },
  usability_testing: {
    summary: "Evaluating how intuitive, clear, and frictionless a product is for real users trying to complete core tasks.",
    mustKnow: [
      "Spot confusing copy, hidden actions, inconsistent controls, and unnecessary steps",
      "Check feedback clarity on validation errors, confirmations, and irreversible actions",
      "Write actionable UX observations tied to task completion and user impact"
    ],
    nextLevel: [
      "Plan moderated/unmoderated usability sessions with objective task success metrics"
    ],
    practice: [
      "Review an onboarding flow and document 5 concrete friction points with proposed fixes"
    ]
  },
  performance_testing: {
    summary: "Measuring response times, throughput, resource usage, and stability under realistic and peak traffic.",
    mustKnow: [
      "Know the types: load, stress, spike, soak/endurance, and scalability testing",
      "Understand key metrics: p50/p95/p99 latency, RPS/throughput, error rate, CPU/memory",
      "Define clear SLAs/thresholds before running tests"
    ],
    nextLevel: [
      "Model realistic user think-time, ramp-up profiles, and test data diversity",
      "Correlate load-test spikes with backend logs, DB queries, and APM metrics"
    ],
    practice: [
      "Run a small load test against a staging/local endpoint and summarize p95 latency and errors"
    ]
  },
  jmeter: {
    summary: "Apache JMeter is a widely used open-source tool for HTTP, API, and database load and performance testing.",
    mustKnow: [
      "Build test plans with Thread Groups, HTTP Samplers, Headers, and Assertions",
      "Parameterize requests using CSV Data Set Config and extract tokens with JSON/Regex Extractors",
      "Run JMeter in non-GUI CLI mode and generate HTML dashboard reports"
    ],
    nextLevel: [
      "Integrate JMeter threshold checks into CI pipelines",
      "Avoid anti-patterns (running GUI mode for load, excessive listeners)"
    ],
    practice: [
      "Build a CSV-parameterized JMeter plan with a login token extractor and HTML report output"
    ],
    resources: [
      { label: "Apache JMeter Docs", url: "https://jmeter.apache.org/usermanual/index.html" }
    ]
  },
  k6: {
    summary: "Grafana k6 is a modern developer-friendly load testing tool scripted in JavaScript with built-in thresholds and CI support.",
    mustKnow: [
      "Write scripts using http requests, checks, groups, and custom thresholds",
      "Configure scenarios/executors (ramping VUs, constant arrival rate)",
      "Read summary output (http_req_duration p95, http_req_failed, iterations)"
    ],
    nextLevel: [
      "Export k6 metrics to Grafana/InfluxDB/Prometheus for live dashboards",
      "Reuse modular helpers and load tests as part of CI performance gates"
    ],
    practice: [
      "Create a k6 script with ramp-up stages and fail-build thresholds on p95 < 500ms"
    ],
    resources: [
      { label: "Grafana k6 Docs", url: "https://grafana.com/docs/k6/latest/" }
    ]
  },
  gatling: {
    summary: "Gatling is a high-performance load testing framework using code-based simulations (Scala, Java, Kotlin, JS/TS).",
    mustKnow: [
      "Define HTTP protocol configs, scenarios, feeders, and checks",
      "Use injection profiles (rampUsers, constantUsersPerSec) and assertions",
      "Interpret Gatling's HTML latency percentile and active-user reports"
    ],
    nextLevel: [
      "Chain correlated API requests with session variables and CI reporting"
    ],
    practice: [
      "Write a simple Gatling simulation ramping 20 users with a p95 assertion"
    ]
  },
  security_testing_awareness: {
    summary: "Applying core web/API security checks (OWASP Top 10) during regular QA to catch auth, injection, and exposure flaws early.",
    mustKnow: [
      "Test authentication, session expiration, logout invalidation, and password reset flows",
      "Check authorization (IDOR, privilege escalation, tenant isolation) on API endpoints",
      "Look for XSS, SQL injection basics, sensitive data in logs/URLs/responses"
    ],
    nextLevel: [
      "Use a proxy (Burp Suite / OWASP ZAP) to inspect and tamper with HTTP requests",
      "Understand CSRF, CORS misconfigurations, rate limiting, and security headers"
    ],
    practice: [
      "Verify 2 endpoints for horizontal privilege escalation (accessing another user's resource ID)"
    ],
    resources: [
      { label: "OWASP Top 10", url: "https://owasp.org/www-project-top-ten/" }
    ]
  },
  contract_testing: {
    summary: "Verifying API/event compatibility between consumer and provider services without spinning up full E2E environments.",
    mustKnow: [
      "Explain consumer-driven contracts vs. schema validation vs. E2E integration tests",
      "Understand Pact workflow: consumer generates contract, broker stores it, provider verifies",
      "Use contract tests to catch breaking field renames, type changes, and missing fields"
    ],
    nextLevel: [
      "Wire can-i-deploy checks into CI/CD pipelines before service releases"
    ],
    practice: [
      "Sketch a consumer-provider contract for one JSON API endpoint and list 3 breaking changes"
    ]
  },
  test_design: {
    summary: "Applying systematic techniques to choose the highest-value test cases with minimal duplication.",
    mustKnow: [
      "Equivalence partitioning and boundary value analysis (BVA)",
      "Decision tables and pairwise/combinatorial reduction",
      "State transition diagrams and error guessing"
    ],
    nextLevel: [
      "Prioritize test cases by risk, usage frequency, and failure cost",
      "Keep test cases concise, independent, and maintainable"
    ],
    practice: [
      "Apply equivalence partitioning + BVA to an age, date range, or currency input field"
    ]
  },
  test_planning: {
    summary: "Defining scope, objectives, approach, environments, risks, entry/exit criteria, and timelines before testing starts.",
    mustKnow: [
      "Define what is in-scope and explicitly out-of-scope",
      "Set clear entry criteria, exit criteria, and environment/data dependencies",
      "Identify testing risks early and note mitigations"
    ],
    nextLevel: [
      "Create lightweight, living test plans for agile sprints instead of stale docs",
      "Estimate effort realistically including bug triage, retesting, and flakiness"
    ],
    practice: [
      "Write a one-page agile test plan for a feature containing scope, risks, and exit criteria"
    ]
  },
  test_strategy: {
    summary: "A higher-level blueprint describing how a team or org achieves quality across test layers, tooling, CI, and ownership.",
    mustKnow: [
      "Distinguish test strategy (long-term approach) from test plan (release/feature scope)",
      "Balance unit, API/integration, E2E, exploratory, and non-functional testing",
      "Define ownership between developers, QA, and product teams"
    ],
    nextLevel: [
      "Align quality gates and automation ROI with deployment frequency",
      "Define metrics that drive behavior without encouraging vanity coverage"
    ],
    practice: [
      "Outline a test pyramid strategy for a web + API SaaS product with daily deploys"
    ]
  },
  test_documentation: {
    summary: "Maintaining clear, lightweight artifacts (checklists, test cases, runbooks, bug reports) that keep teams aligned.",
    mustKnow: [
      "Choose the right artifact: checklist for fast flows, detailed case for compliance/critical paths",
      "Write unambiguous preconditions, steps, test data, and expected results",
      "Keep docs updated or prune stale cases during feature changes"
    ],
    nextLevel: [
      "Structure reusable libraries and link documentation directly to requirements and automation"
    ],
    practice: [
      "Rewrite a bloated 15-step test case into a crisp checklist with clear expected outcomes"
    ]
  },
  test_coverage: {
    summary: "Measuring how thoroughly requirements, risks, code paths, and user flows are exercised by tests.",
    mustKnow: [
      "Distinguish requirement coverage, risk coverage, and code/branch coverage",
      "Recognize why 100% code coverage does not guarantee bug-free software",
      "Spot untested critical paths, error branches, and boundary cases"
    ],
    nextLevel: [
      "Use coverage reports in CI to spot regressions in newly added code, not chase vanity totals"
    ],
    practice: [
      "Audit one feature against its acceptance criteria and mark coverage gaps"
    ]
  },
  defect_management: {
    summary: "Tracking defects through their lifecycle from clear reproduction and severity assignment to triage, fix, and verification.",
    mustKnow: [
      "Write high-signal bug reports: title, env, build, repro steps, expected vs. actual, logs/video",
      "Distinguish severity (technical impact) from priority (business urgency)",
      "Verify fixes and check nearby areas for regressions before closing"
    ],
    nextLevel: [
      "Lead bug triage meetings efficiently with PM/Eng",
      "Analyze defect trends to prevent recurring classes of bugs"
    ],
    practice: [
      "Write a model bug report including network/console evidence and severity/priority rationale"
    ]
  },
  root_cause_analysis: {
    summary: "Investigating beyond visible symptoms to pinpoint the exact layer, condition, or process flaw behind a failure.",
    mustKnow: [
      "Collect evidence systematically: repro steps, logs, network traces, DB state, git diff",
      "Narrow failures down: UI vs. API vs. DB vs. auth/config vs. third-party",
      "Verify whether a bug is deterministic, timing-dependent, or data-specific"
    ],
    nextLevel: [
      "Run blameless 5-Whys for escaped production bugs to fix process/test gaps",
      "Correlate distributed trace IDs and timestamps across microservices"
    ],
    practice: [
      "Take a failing test or bug and document symptom -> evidence -> root cause -> prevention"
    ]
  },
  test_management_tools: {
    summary: "Using Jira and dedicated test management tools to organize test runs, link defects to stories, and report status.",
    mustKnow: [
      "Link stories, test cases, test executions, and bugs for traceability",
      "Configure clear statuses, labels, filters, and sprint dashboards",
      "Write crisp handoff comments and release readiness summaries"
    ],
    nextLevel: [
      "Integrate CI test results automatically with Jira/test-management APIs"
    ],
    practice: [
      "Create a Jira filter query (JQL) showing open Critical/High bugs for the current release"
    ]
  },
  testrail: {
    summary: "TestRail is a test case management platform for organizing suites, milestones, runs, and pass/fail reports.",
    mustKnow: [
      "Organize sections, test cases, runs, plans, and milestones",
      "Link TestRail cases and failed results directly to Jira defects",
      "Export clear run summaries for release stakeholders"
    ],
    nextLevel: [
      "Push automated JUnit/pytest/Playwright results into TestRail via CLI or API"
    ],
    practice: [
      "Map a sample feature suite into TestRail sections, a test plan, and a milestone"
    ]
  },
  xray: {
    summary: "Xray is a Jira-native test management app linking manual/automated tests directly to Jira requirements and releases.",
    mustKnow: [
      "Understand Xray issue types: Test, Test Set, Test Plan, Test Execution, Precondition",
      "Check Requirement Coverage status directly inside Jira stories",
      "Import automated test results (JUnit/Cucumber JSON) into Test Executions"
    ],
    nextLevel: [
      "Automate result uploads from CI pipelines via Xray REST API"
    ],
    practice: [
      "Outline how a CI pipeline uploads Playwright JUnit XML into an Xray Test Execution"
    ]
  },
  zephyr: {
    summary: "Zephyr (Squad / Scale) provides test case authoring, execution cycles, and traceability reporting inside Jira.",
    mustKnow: [
      "Create test cases, folders, and test cycles tied to Jira stories/releases",
      "Execute cycles, attach evidence, and raise linked defects",
      "Read traceability and coverage reports for release reviews"
    ],
    nextLevel: [
      "Sync automated test runs into Zephyr Scale using REST API or CI plugins"
    ],
    practice: [
      "Design a release cycle structure in Zephyr separating smoke, regression, and UAT"
    ]
  },
  qtest: {
    summary: "Tricentis qTest is an enterprise test management platform for requirements traceability, execution, and reporting.",
    mustKnow: [
      "Navigate Test Design, Test Execution, and Requirements modules",
      "Link test runs to Jira defects and monitor release dashboards",
      "Import/export cases and manage structured test cycles"
    ],
    nextLevel: [
      "Integrate qTest Pulse/Automation Host with CI result feeds"
    ],
    practice: [
      "Sketch a traceability map from requirement -> qTest case -> execution -> Jira defect"
    ]
  },
  testomat: {
    summary: "Testomat.io is a modern test management tool built around syncing code-based automated tests with manual QA runs.",
    mustKnow: [
      "Understand how automated specs (Playwright/Cypress/pytest) sync into living suites",
      "Manage manual runs, mixed runs, and tag-based filtering",
      "Review failure analytics and share run reports with the team"
    ],
    nextLevel: [
      "Integrate Testomat reporter into CI pipelines with Jira issue linking"
    ],
    practice: [
      "Tag a small automated suite by feature and smoke/regression for clean run reporting"
    ]
  },
  sdlc: {
    summary: "Understanding how quality activities fit into every phase of the Software Development and Testing Lifecycles.",
    mustKnow: [
      "Know SDLC phases (planning, design, dev, test, deploy, monitor) and where QA engages",
      "Know STLC phases (requirements analysis, planning, case design, env setup, execution, closure)",
      "Compare Agile/Scrum, Kanban, and Waterfall QA workflows"
    ],
    nextLevel: [
      "Explain how CI/CD and continuous testing reshape traditional test phases"
    ],
    practice: [
      "Walk through your QA checklist for a single Jira ticket from refinement to post-deploy"
    ]
  },
  bdd: {
    summary: "Behavior-Driven Development aligns product, dev, and QA around shared examples written in Given/When/Then (Gherkin).",
    mustKnow: [
      "Write clear, declarative Given/When/Then scenarios focused on behavior, not UI clicks",
      "Keep scenarios concise, reusable, and grounded in business rules (Scenario Outlines)",
      "Understand when BDD helps collaboration vs. when it adds needless overhead"
    ],
    nextLevel: [
      "Facilitate Three Amigos sessions before sprint work begins",
      "Map step definitions cleanly without duplicating automation logic"
    ],
    practice: [
      "Write 3 Gherkin scenarios (happy path, validation error, edge case) for a password reset"
    ]
  },
  tdd: {
    summary: "Test-Driven Development follows the Red-Green-Refactor cycle: write a failing test first, implement minimally, then refactor.",
    mustKnow: [
      "Explain the Red -> Green -> Refactor loop and its feedback benefits",
      "Recognize how TDD improves modularity, testability, and requirement clarity",
      "Distinguish TDD (developer design practice) from BDD and acceptance testing"
    ],
    nextLevel: [
      "Write a small utility function strictly test-first with focused assertions"
    ],
    practice: [
      "Implement a simple validator (e.g., email/slug parser) using 4 Red-Green-Refactor steps"
    ]
  },
  shift_left: {
    summary: "Moving testing and quality feedback earlier into requirements, design, PR review, and development stages.",
    mustKnow: [
      "Review stories and acceptance criteria during refinement to prevent ambiguities",
      "Encourage fast unit/API checks and testability hooks (data-testid, seed APIs) during dev",
      "Run automated checks on every PR instead of waiting for end-of-sprint QA"
    ],
    nextLevel: [
      "Pair with engineers on test scenarios before code is merged",
      "Measure defect discovery stage (before merge vs. staging vs. production)"
    ],
    practice: [
      "Review a user story and list 5 clarifying questions before development begins"
    ]
  },
  risk_based_testing: {
    summary: "Prioritizing testing effort based on likelihood of failure and business/user impact.",
    mustKnow: [
      "Assess risk = probability x impact (revenue, security, compliance, core flows)",
      "Allocate deeper testing to high-risk, recently changed, or complex areas",
      "Document accepted residual risks clearly when deadlines compress scope"
    ],
    nextLevel: [
      "Communicate risk trade-offs objectively to PMs and engineering leads before release"
    ],
    practice: [
      "Rank 8 features in a release into High/Medium/Low risk and allocate test time"
    ]
  },
  quality_metrics: {
    summary: "Tracking meaningful QA metrics to spot quality trends, bottlenecks, and test effectiveness without gaming numbers.",
    mustKnow: [
      "Know core metrics: defect escape rate, defect density, flaky test rate, CI pass rate, lead time",
      "Understand why raw bug count or test case count alone are misleading metrics",
      "Tie every metric to a decision or action the team can take"
    ],
    nextLevel: [
      "Build a lightweight sprint quality snapshot combining escaped bugs, flakiness, and cycle time"
    ],
    practice: [
      "Propose 4 metrics for a CI/QA team and explain the anti-pattern each could trigger"
    ]
  },
  test_reporting: {
    summary: "Producing clear, actionable test reports (e.g. Allure, Playwright HTML, JUnit XML) for engineers and stakeholders.",
    mustKnow: [
      "Include pass/fail/skipped counts, failure reasons, screenshots, traces, and logs",
      "Publish reports automatically as CI artifacts or hosted pages",
      "Separate product bugs from test/env failures in release summaries"
    ],
    nextLevel: [
      "Add history/trends, categorization of flaky failures, and step-level attachments in Allure"
    ],
    practice: [
      "Generate an Allure or Playwright HTML report with screenshots/traces attached on failure"
    ],
    resources: [
      { label: "Allure Report Docs", url: "https://allurereport.org/docs/" }
    ]
  },
  requirements_analysis: {
    summary: "Critically reviewing specs, user stories, and designs to uncover gaps, contradictions, and hidden edge cases.",
    mustKnow: [
      "Ask about unhappy paths, permissions, limits, localization, and error states",
      "Ensure acceptance criteria are specific, testable, and unambiguous",
      "Spot dependencies on APIs, migrations, flags, or third-party systems"
    ],
    nextLevel: [
      "Map edge cases directly into acceptance criteria during backlog refinement"
    ],
    practice: [
      "Take a brief 3-line user story and write 6 missing requirement questions"
    ]
  },
  release_validation: {
    summary: "Structured verification and go/no-go assessment to confirm a build is safe to ship to production.",
    mustKnow: [
      "Check release notes, open blockers, smoke results, migrations, and rollback plan",
      "Run post-deploy sanity checks in production (safely, without corrupting real data)",
      "Monitor error logs, dashboards, and alerts immediately after rollout"
    ],
    nextLevel: [
      "Support progressive rollouts (feature flags, canary deploys, staged percentages)"
    ],
    practice: [
      "Draft a go/no-go release readiness checklist with rollback verification steps"
    ]
  },
  ai_agent_testing: {
    summary: "Testing autonomous/agentic AI workflows involving tool calls, multi-step planning, memory, and guardrails.",
    mustKnow: [
      "Test tool selection, argument validity, and error recovery when tools fail or return empty",
      "Verify guardrails against prompt injection, unauthorized actions, and infinite loops",
      "Check step-by-step execution traces, not just the final text response"
    ],
    nextLevel: [
      "Build deterministic mock tools/sandboxes for repeatable CI agent evaluation",
      "Validate latency, token cost budgets, and human-in-the-loop escalation triggers"
    ],
    practice: [
      "Design 5 adversarial test cases for an AI agent with search and file-write tools"
    ]
  },
  ai_evaluation: {
    summary: "Systematically evaluating LLM/RAG output quality for accuracy, groundedness, consistency, and regressions.",
    mustKnow: [
      "Build a golden evaluation dataset of representative prompts and expected traits",
      "Measure groundedness/hallucinations, relevance, completeness, and formatting adherence",
      "Combine deterministic checks (JSON schema, regex, rules) with LLM-as-judge carefully"
    ],
    nextLevel: [
      "Track eval score regressions across prompt/model changes in CI",
      "Run repeated trials to measure output variance/pass@k on non-deterministic models"
    ],
    practice: [
      "Create a 10-case eval set comparing two prompts on accuracy, format, and hallucinations"
    ]
  },

  // --- Automation ---
  test_automation: {
    summary: "Building reliable, maintainable automated checks across UI, API, and integration layers to speed up feedback.",
    mustKnow: [
      "Choose what to automate (repeatable, deterministic, high-risk) and what not to",
      "Write independent, deterministic tests with clear assertions and clean setup/teardown",
      "Integrate automated runs into CI and maintain flaky tests promptly"
    ],
    nextLevel: [
      "Architect layered automation suites (fast API checks + focused UI E2E)",
      "Measure automation ROI, runtime, and flakiness rather than raw test count"
    ],
    practice: [
      "Automate 3 core flows (1 API, 2 UI) and run them headlessly with zero manual setup"
    ]
  },
  automation_frameworks: {
    summary: "Designing reusable test architecture with configuration, fixtures, reporting, data builders, and CI integration.",
    mustKnow: [
      "Organize folders cleanly: tests, pages/clients, fixtures, helpers, config, test data",
      "Support multi-environment configs (dev/staging/CI) via env vars and secrets",
      "Include logging, retries, screenshots/traces on failure, and clean reporting"
    ],
    nextLevel: [
      "Enable parallel execution safely with isolated accounts and data",
      "Add linting, formatting, and typed wrappers so the framework scales across teams"
    ],
    practice: [
      "Scaffold a small starter framework with env config, fixtures, reporting, and a CI workflow"
    ]
  },
  playwright: {
    summary: "Microsoft's fast, reliable modern automation framework for Chromium, Firefox, WebKit, and API testing.",
    mustKnow: [
      "Use resilient user-facing locators (getByRole, getByLabel, getByTestId) and auto-waiting",
      "Use web-first assertions (expect(locator).toBeVisible()), fixtures, and storageState auth",
      "Intercept/mock network calls (page.route), run API tests via APIRequestContext, and read traces"
    ],
    nextLevel: [
      "Configure parallel workers, sharding in CI, visual comparisons, and custom fixtures",
      "Handle iframes, popups, downloads, and Shadow DOM cleanly"
    ],
    practice: [
      "Build a Playwright suite with reused login storageState, API seeding, and Trace Viewer"
    ],
    resources: [
      { label: "Playwright Docs", url: "https://playwright.dev/docs/intro" }
    ]
  },
  selenium: {
    summary: "Long-standing cross-browser WebDriver automation library supporting Java, Python, C#, JS, and cloud grids.",
    mustKnow: [
      "Write stable CSS/XPath locators and use explicit waits (WebDriverWait), never blind sleep()",
      "Apply Page Object Model and clean driver lifecycle setup/teardown",
      "Handle frames, windows/tabs, alerts, dropdowns, and Actions API"
    ],
    nextLevel: [
      "Run tests in parallel using Selenium Grid / Docker / BrowserStack",
      "Diagnose StaleElementReferenceException and timing issues cleanly"
    ],
    practice: [
      "Automate a login + search flow using explicit waits and Page Object classes"
    ],
    resources: [
      { label: "Selenium Docs", url: "https://www.selenium.dev/documentation/" }
    ]
  },
  cypress: {
    summary: "JavaScript/TypeScript E2E and component testing framework running directly inside the browser loop.",
    mustKnow: [
      "Understand Cypress command chaining, retry-ability, and asynchronous execution model",
      "Use cy.intercept() to wait for or stub API responses reliably",
      "Create custom commands and cy.session() for fast auth caching"
    ],
    nextLevel: [
      "Know Cypress limitations (cross-origin cy.origin, multi-tab) and workarounds",
      "Parallelize Cypress runs in CI with clean artifact uploads"
    ],
    practice: [
      "Write a Cypress spec using cy.intercept(), custom login session, and fixture JSON"
    ],
    resources: [
      { label: "Cypress Docs", url: "https://docs.cypress.io/" }
    ]
  },
  pytest: {
    summary: "Python's dominant testing framework powering unit, API, integration, and Playwright/Selenium automation suites.",
    mustKnow: [
      "Use fixtures (with scopes and yield teardown), conftest.py, and @pytest.mark.parametrize",
      "Filter suites with markers (-m smoke), keywords (-k), and pytest.ini / pyproject.toml",
      "Read assertion introspection and integrate plugins (pytest-html, pytest-xdist, Allure)"
    ],
    nextLevel: [
      "Write custom hooks/plugins, fixture factories, and safe parallel execution with xdist",
      "Combine pytest with requests/httpx and Playwright Python seamlessly"
    ],
    practice: [
      "Build a parametrized API test suite using conftest fixtures and parallel execution"
    ],
    resources: [
      { label: "pytest Docs", url: "https://docs.pytest.org/" }
    ]
  },
  appium: {
    summary: "Open-source cross-platform mobile test automation framework for iOS (XCUITest) and Android (UiAutomator2).",
    mustKnow: [
      "Configure capabilities, Appium Server, and drivers for Android/iOS",
      "Inspect native/hybrid elements with Appium Inspector and choose stable accessibility IDs",
      "Handle native gestures, scrolling, context switching (NATIVE_APP vs WEBVIEW), and waits"
    ],
    nextLevel: [
      "Run Appium suites against cloud device farms (BrowserStack/Sauce Labs) in CI"
    ],
    practice: [
      "Automate a login and scroll-to-element check on an Android emulator or demo app"
    ],
    resources: [
      { label: "Appium Docs", url: "https://appium.io/docs/en/latest/" }
    ]
  },
  rest_assured: {
    summary: "Popular Java DSL library for writing readable, fluent REST API automation tests.",
    mustKnow: [
      "Build given().when().then() checks for status codes, headers, and JSONPath bodies",
      "Reuse RequestSpecification/ResponseSpecification for base URL, auth, and logging",
      "Serialize/deserialize POJOs with Jackson/Gson and validate JSON schemas"
    ],
    nextLevel: [
      "Integrate RestAssured with JUnit 5/TestNG, Allure reporting, and parallel CI execution"
    ],
    practice: [
      "Write CRUD API tests with shared auth RequestSpec and JSON schema validation"
    ]
  },
  cucumber: {
    summary: "BDD test runner that executes Gherkin feature files mapped to step definitions (Java, JS/TS, Ruby).",
    mustKnow: [
      "Connect Feature files, Background, Scenario Outlines, and Data Tables to step defs",
      "Use Hooks (@Before/@After) and tags (@smoke) to control setup and filtering",
      "Avoid tightly coupled, step-by-step UI wording in Gherkin"
    ],
    nextLevel: [
      "Share scenario state safely across steps and configure parallel execution + JSON reports"
    ],
    practice: [
      "Write one feature file with 2 tagged scenarios wired to clean Page Object calls"
    ]
  },
  xunit_nunit: {
    summary: "Core .NET / JVM unit and automation test runners (xUnit, NUnit, JUnit) providing attributes, assertions, and lifecycle hooks.",
    mustKnow: [
      "Use test lifecycle annotations/attributes (setup, teardown, class/collection fixtures)",
      "Write parameterized/data-driven tests (Theory/InlineData, TestCase, ParameterizedTest)",
      "Organize categories/traits and execute targeted suites from CLI"
    ],
    nextLevel: [
      "Configure parallel test collections safely and output TRX/JUnit XML for CI"
    ],
    practice: [
      "Convert 3 duplicated tests into one parameterized test with clean fixture teardown"
    ]
  },
  testng: {
    summary: "Java testing framework commonly paired with Selenium/RestAssured for flexible suites, groups, and parallel XML configs.",
    mustKnow: [
      "Understand TestNG annotations (@BeforeMethod/@AfterMethod, @DataProvider, @Parameters)",
      "Configure testng.xml with groups, dependencies, and parallel threads",
      "Use listeners (ITestListener, IRetryAnalyzer) for reporting and diagnostics"
    ],
    nextLevel: [
      "Ensure thread-safe WebDriver handling (ThreadLocal) during parallel runs"
    ],
    practice: [
      "Run two test classes in parallel via testng.xml with a DataProvider feeding test cases"
    ]
  },
  robot_framework: {
    summary: "Keyword-driven Python-based test automation framework popular for acceptance, API, and RPA-style suites.",
    mustKnow: [
      "Structure .robot files with Settings, Variables, Test Cases, and reusable Keywords",
      "Use standard libraries (Browser/SeleniumLibrary, RequestsLibrary) and tags",
      "Read generated log.html and report.html artifacts"
    ],
    nextLevel: [
      "Write custom Python keyword libraries for complex API/DB setup"
    ],
    practice: [
      "Build a small .robot suite mixing one API keyword and one UI check with tags"
    ]
  },
  tosca: {
    summary: "Tricentis Tosca is an enterprise model-based, codeless test automation platform covering UI, API, and SAP/ERP.",
    mustKnow: [
      "Understand Modules, TestCases, Reusable TestStepBlocks, and TestCaseDesign",
      "Use buffers, dynamic expressions, and XScan cleanly",
      "Understand model-based maintenance benefits vs. code-based frameworks"
    ],
    nextLevel: [
      "Manage ExecutionLists, Distributed Execution (DEX), and CI triggers"
    ],
    practice: [
      "Document how model-based module reuse reduces maintenance when a UI screen changes"
    ]
  },
  maestro: {
    summary: "Lightweight, YAML-based mobile UI automation framework focused on fast setup and built-in flakiness tolerance.",
    mustKnow: [
      "Write readable YAML flows (launchApp, tapOn, inputText, assertVisible, scroll)",
      "Use sub-flows and env variables to avoid duplicating login/navigation steps",
      "Run flows locally on emulators/simulators or in CI"
    ],
    nextLevel: [
      "Use Maestro Studio to inspect view hierarchies and debug selectors quickly"
    ],
    practice: [
      "Author a 2-file Maestro flow reusing a login sub-flow across two screens"
    ]
  },
  browserstack: {
    summary: "Cloud cross-browser and real-device testing platform integrated with Playwright, Selenium, Cypress, and Appium.",
    mustKnow: [
      "Configure remote capabilities/SDK for target browsers, OS versions, and mobile devices",
      "Inspect video recordings, network logs, console logs, and device logs on failures",
      "Securely pass credentials via CI environment variables"
    ],
    nextLevel: [
      "Test internal staging environments via BrowserStack Local tunnel and manage parallel queues"
    ],
    practice: [
      "Design a minimal BrowserStack matrix covering desktop Safari + Android Chrome + iOS Safari"
    ]
  },
  page_object_model: {
    summary: "Design pattern that encapsulates page locators and user actions in dedicated classes to keep tests readable and maintainable.",
    mustKnow: [
      "Separate locators/interactions (Page class) from assertions/intent (Test file)",
      "Use reusable component objects for headers, modals, and tables",
      "Avoid putting assertions or brittle sleeps inside page helper methods"
    ],
    nextLevel: [
      "Compare POM with App Actions / Screenplay pattern and know when to keep it simple"
    ],
    practice: [
      "Refactor a raw UI test into a clean Page Object + Component + focused test spec"
    ]
  },
  ai_testing: {
    summary: "Using AI coding assistants (Copilot, Claude, Cursor) to accelerate test design, locator fixes, scripts, and debugging.",
    mustKnow: [
      "Prompt with concrete context (DOM, API schema, acceptance criteria, framework conventions)",
      "Always review, run, and verify AI-generated tests for false positives and brittle assertions",
      "Avoid leaking secrets, customer data, or private credentials into external prompts"
    ],
    nextLevel: [
      "Build reusable prompt templates / repo rules for consistent automated test generation",
      "Evaluate AI-assisted self-healing locators critically so real bugs are never masked"
    ],
    practice: [
      "Use an AI assistant to draft edge-case tests from an OpenAPI spec, then prune weak assertions"
    ]
  },
  quality_architecture: {
    summary: "Designing scalable test infrastructure, tooling, feedback loops, and quality gates across teams and services.",
    mustKnow: [
      "Align test layers (unit, contract, integration, E2E) with deployment speed and risk",
      "Design reliable test environments, data factories, and isolated parallel execution",
      "Partner with engineers to build observability and testability into the product"
    ],
    nextLevel: [
      "Drive cross-team automation standards, flake budgets, and quality roadmaps"
    ],
    practice: [
      "Draft an architecture diagram of CI test gates from PR commit through production canary"
    ]
  },

  // --- Languages ---
  python: {
    summary: "Versatile, concise language widely used in QA/SDET for pytest, Playwright, API testing, data checks, and scripting.",
    mustKnow: [
      "Data structures (list, dict, set, tuple), comprehensions, functions, and exceptions",
      "OOP basics, modules/packages, virtual environments (venv/pip), and file/JSON handling",
      "HTTP requests (requests/httpx), type hints, and reading stack traces cleanly"
    ],
    nextLevel: [
      "Async/await basics, dataclasses, decorators, context managers, and logging",
      "Write clean CLI helpers for test data generation and CI automation"
    ],
    practice: [
      "Write a Python script that fetches a JSON API, validates schema/fields, and writes a summary"
    ]
  },
  java: {
    summary: "Strongly typed OOP language heavily used with Selenium, RestAssured, JUnit/TestNG, and enterprise backends.",
    mustKnow: [
      "Classes, interfaces, inheritance, generics, collections (List/Map/Set), and exceptions",
      "Streams/lambdas basics, build tools (Maven/Gradle), and dependency management",
      "Debugging stack traces, null safety (Optional), and clean modular structure"
    ],
    nextLevel: [
      "Concurrency/ThreadLocal safety for parallel Selenium suites",
      "Jackson/Gson DTO mapping for typed API assertions"
    ],
    practice: [
      "Build a small Maven project parsing a JSON response into a POJO with JUnit assertions"
    ]
  },
  javascript: {
    summary: "Core web language powering Playwright, Cypress, k6, Postman scripts, and browser DevTools debugging.",
    mustKnow: [
      "Variables (const/let), arrow functions, destructuring, array methods (map/filter/find)",
      "Promises, async/await, event loop basics, and error handling (try/catch)",
      "DOM/JSON manipulation and debugging in browser/Node console"
    ],
    nextLevel: [
      "Closures, module systems (ESM vs. CommonJS), and avoiding unhandled promise rejections"
    ],
    practice: [
      "Write an async Node script using fetch() to chain two API calls and assert the result"
    ]
  },
  typescript: {
    summary: "Typed superset of JavaScript that makes Playwright/Cypress automation frameworks safer and easier to maintain.",
    mustKnow: [
      "Basic types, interfaces, type aliases, unions, optional chaining, and generics basics",
      "Typed Page Objects, API response DTOs, and Playwright fixture types",
      "Read tsc compiler errors and understand strict null checks"
    ],
    nextLevel: [
      "Utility types (Partial, Pick, Omit, Record) for clean test-data builders",
      "Share frontend/API contract types directly inside automation suites"
    ],
    practice: [
      "Type a Playwright API client and fixture builder with zero 'any' types"
    ],
    resources: [
      { label: "TypeScript Handbook", url: "https://www.typescriptlang.org/docs/handbook/intro.html" }
    ]
  },
  csharp: {
    summary: "Statically typed .NET language used for Playwright/Selenium automation, xUnit/NUnit suites, and backend APIs.",
    mustKnow: [
      "Classes, interfaces, properties, generics, collections, and LINQ queries",
      "async/await Task patterns, exception handling, and NuGet package management",
      "Clean DTO deserialization with System.Text.Json"
    ],
    nextLevel: [
      "Dependency injection basics and parallel fixture management in xUnit/NUnit"
    ],
    practice: [
      "Write a C# xUnit test calling an HTTP endpoint via HttpClient and asserting with LINQ"
    ]
  },
  dotnet: {
    summary: "Microsoft's cross-platform runtime and SDK ecosystem powering C# APIs, microservices, and test automation.",
    mustKnow: [
      "Navigate solutions/projects (.sln/.csproj) and run builds/tests with dotnet CLI",
      "Manage appsettings.json, environment variables, and NuGet packages",
      "Filter tests (dotnet test --filter) and export TRX/JUnit results in CI"
    ],
    nextLevel: [
      "Understand ASP.NET Core integration testing with WebApplicationFactory"
    ],
    practice: [
      "Run a filtered dotnet test command with coverage/TRX output ready for CI artifacts"
    ]
  },
  kotlin: {
    summary: "Concise JVM language widely used for Android apps, modern backend services, and JUnit/Appium automation.",
    mustKnow: [
      "Null safety (? / ?: / let), data classes, val vs. var, collections, and lambdas",
      "Extension functions, coroutines basics, and Gradle build scripts",
      "Interop cleanly with existing Java test libraries (RestAssured/Selenium/Appium)"
    ],
    nextLevel: [
      "Write clean DSL-style test builders and Espresso/Compose UI tests"
    ],
    practice: [
      "Convert a Java DTO and API test into concise null-safe Kotlin"
    ]
  },
  go: {
    summary: "Fast, compiled language favored for cloud infrastructure, microservices, CLIs, and high-throughput API testing.",
    mustKnow: [
      "Slices, maps, structs, interfaces, explicit error handling, and package structure",
      "Writing table-driven tests with standard testing package and go test -v",
      "JSON marshaling/unmarshaling and net/http client testing"
    ],
    nextLevel: [
      "Goroutines/channels basics, race detector (go test -race), and httptest servers"
    ],
    practice: [
      "Write a table-driven Go test suite validating an HTTP handler using httptest"
    ]
  },
  nodejs: {
    summary: "JavaScript runtime underlying Playwright, Cypress, Postman/Newman, and modern frontend build/CI toolchains.",
    mustKnow: [
      "Manage dependencies and scripts with package.json, npm/pnpm/yarn, and lockfiles",
      "Use process.env, nvm/Node versions, and exit codes cleanly in CI scripts",
      "Read stack traces, run linters/formatters, and debug Node scripts"
    ],
    nextLevel: [
      "Write lightweight Node CLI utilities for test orchestration and report parsing"
    ],
    practice: [
      "Set up clean npm scripts for lint, typecheck, smoke, and full test runs"
    ]
  },
  swift: {
    summary: "Apple's primary language for iOS/macOS development and native XCUITest UI automation.",
    mustKnow: [
      "Optionals, structs vs. classes, protocols, closures, and collections",
      "Write basic XCUITest flows using accessibility identifiers and XCTAssert",
      "Run and inspect simulator builds/logs inside Xcode"
    ],
    nextLevel: [
      "Understand xcodebuild test CLI flags for running iOS UI tests in CI"
    ],
    practice: [
      "Inspect an iOS screen's accessibility tree and draft an XCUITest assertion"
    ]
  },
  html_css: {
    summary: "Foundation of web UI structure and styling — essential for stable locators, layout debugging, and accessibility.",
    mustKnow: [
      "Semantic HTML elements, forms, ARIA attributes, DOM hierarchy, and Shadow DOM",
      "CSS selectors, specificity, flexbox/grid basics, z-index, and overflow issues",
      "Inspect computed styles and box model in DevTools to verify UI defects"
    ],
    nextLevel: [
      "Spotting fragile vs. resilient selectors and advising devs on semantic markup"
    ],
    practice: [
      "Inspect 5 interactive controls and write the most resilient accessible locator for each"
    ]
  },
  // --- API & Data ---
  api_testing: {
    summary: "Validating backend service endpoints directly for functionality, contracts, auth, performance, and error handling.",
    mustKnow: [
      "Test CRUD flows, status codes, headers, payloads, query params, and pagination",
      "Verify negative cases: missing/invalid fields, wrong types, 401/403/404/409/429 responses",
      "Validate schema structure, data persistence, and side effects in DB or downstream services"
    ],
    nextLevel: [
      "Test idempotency keys, race conditions, rate limits, and backward compatibility",
      "Chain API tests in CI to seed UI suites and catch backend regressions in seconds"
    ],
    practice: [
      "Write a 10-case API test matrix for a POST/GET/PATCH/DELETE resource with auth checks"
    ]
  },
  rest: {
    summary: "Architectural style for HTTP APIs using resource-based URLs, standard verbs, stateless auth, and JSON payloads.",
    mustKnow: [
      "Know HTTP methods (GET, POST, PUT, PATCH, DELETE), idempotency, and safety",
      "Understand status code families (2xx, 3xx, 4xx, 5xx) and common ones (201, 204, 400, 401, 403, 404, 409, 422, 429, 500/503)",
      "Test filtering, sorting, pagination (offset vs. cursor), and error response consistency"
    ],
    nextLevel: [
      "Validate caching headers (ETag, Cache-Control), API versioning, and HATEOAS/links"
    ],
    practice: [
      "Audit a public REST API (e.g., Swagger Petstore) for status codes, pagination, and error formats"
    ]
  },
  graphql: {
    summary: "Query language allowing clients to request exact data shapes via queries, mutations, and subscriptions over a typed schema.",
    mustKnow: [
      "Read GraphQL schemas (types, inputs, queries, mutations, nullability)",
      "Remember GraphQL often returns HTTP 200 even when the JSON body contains an errors[] array",
      "Test variables, nested queries, auth rules per field/resolver, and invalid query errors"
    ],
    nextLevel: [
      "Check N+1 query performance issues, query depth limits, and schema breaking-change diffs"
    ],
    practice: [
      "Write 1 query, 1 mutation, and 2 negative tests asserting the errors[] payload"
    ]
  },
  postman: {
    summary: "Popular API client and collaboration platform for exploring endpoints, chaining requests, and running collections.",
    mustKnow: [
      "Organize collections, folders, environments, and collection/global variables",
      "Write Pre-request and Post-response (pm.test / pm.expect) scripts to chain tokens and assert responses",
      "Run collections automatically with Newman CLI inside CI/CD pipelines"
    ],
    nextLevel: [
      "Validate responses against JSON Schema (tv4/ajv) and mock endpoints using Postman Mock Servers"
    ],
    practice: [
      "Build a 3-request Postman collection (login -> create -> verify) runnable via Newman"
    ],
    resources: [
      { label: "Postman Learning Center", url: "https://learning.postman.com/docs/" }
    ]
  },
  soapui: {
    summary: "API testing tool commonly used in banking, insurance, and enterprise environments for SOAP/XML and REST services.",
    mustKnow: [
      "Import WSDL specs, build SOAP XML requests, and apply XPath assertions",
      "Use properties and Property Transfer steps to pass tokens/IDs between requests",
      "Run test suites with assertions for schema compliance and SOAP faults"
    ],
    nextLevel: [
      "Run SoapUI test suites headlessly via testrunner CLI in CI"
    ],
    practice: [
      "Create a SOAP request test case validating both a successful XML node and a Fault response"
    ]
  },
  openapi: {
    summary: "Standard machine-readable specification (Swagger/OpenAPI 3.x) describing REST endpoints, schemas, and auth.",
    mustKnow: [
      "Read paths, parameters, requestBody, response codes, schemas, and securitySchemes",
      "Spot mismatches between documented OpenAPI specs and actual backend responses",
      "Import OpenAPI specs into Postman/Swagger UI for fast test generation"
    ],
    nextLevel: [
      "Automate contract/schema validation in CI using tools like Schemathesis or ajv"
    ],
    practice: [
      "Compare an OpenAPI spec against live responses and list any undocumented fields or status codes"
    ],
    resources: [
      { label: "OpenAPI Specification", url: "https://spec.openapis.org/oas/latest.html" }
    ]
  },
  sql: {
    summary: "Essential query language for verifying backend persistence, investigating data bugs, and preparing test datasets.",
    mustKnow: [
      "SELECT, WHERE, ORDER BY, LIMIT, DISTINCT, NULL handling (IS NULL / COALESCE)",
      "INNER/LEFT/RIGHT/FULL JOIN, GROUP BY, HAVING, and aggregate functions (COUNT, SUM, AVG)",
      "Understand primary keys, foreign keys, unique constraints, and basic INSERT/UPDATE/DELETE"
    ],
    nextLevel: [
      "Subqueries, CTEs (WITH), window functions (ROW_NUMBER, LAG/LEAD), and basic EXPLAIN plans",
      "Spot orphaned rows, duplicate records, and timezone/rounding bugs"
    ],
    practice: [
      "Write 5 QA queries: find duplicates, orphaned child rows, latest event per user, and daily totals"
    ]
  },
  postgresql: {
    summary: "Widely used relational database featuring rich types (JSONB, UUID, arrays), strong SQL standards, and indexing.",
    mustKnow: [
      "Query JSONB fields (->, ->>, @>), UUIDs, timestamps with time zone (timestamptz)",
      "Connect safely using psql or GUI clients (DBeaver/DataGrip) with read-only credentials",
      "Check constraints, transactions, and migrations"
    ],
    nextLevel: [
      "Read EXPLAIN ANALYZE output to spot missing indexes and sequential scans"
    ],
    practice: [
      "Write a PostgreSQL query extracting a nested field from a JSONB column and grouping by status"
    ]
  },
  mysql: {
    summary: "Popular relational database powering web platforms, e-commerce, and SaaS backends.",
    mustKnow: [
      "Core MySQL syntax, date/string functions, JOINs, indexes, and foreign keys",
      "Understand case-sensitivity/collation quirks and transaction isolation basics",
      "Inspect tables safely without running destructive updates on shared environments"
    ],
    nextLevel: [
      "Use EXPLAIN to spot slow queries and verify schema migrations cleanly"
    ],
    practice: [
      "Verify data consistency across two related tables with a LEFT JOIN anti-join query"
    ]
  },
  nosql: {
    summary: "Non-relational databases (MongoDB, DynamoDB, Redis, Cassandra) optimized for documents, key-value, or wide-column workloads.",
    mustKnow: [
      "Distinguish document, key-value, graph, and wide-column stores vs. relational SQL",
      "Query nested JSON documents (e.g., MongoDB find/projection) and verify TTL/expiration in Redis",
      "Understand eventual consistency and schema-flexibility risks (missing/mismatched fields)"
    ],
    nextLevel: [
      "Verify data consistency across Redis caches and primary SQL/document databases"
    ],
    practice: [
      "Verify how a cached Redis entry updates or invalidates after a PATCH API call"
    ]
  },
  kafka: {
    summary: "Distributed event-streaming platform used for high-throughput asynchronous microservice communication.",
    mustKnow: [
      "Understand topics, partitions, producers, consumers, consumer groups, and offsets",
      "Verify message schemas (JSON/Avro), ordering guarantees (per key/partition), and dead-letter queues",
      "Test async processing lag, duplicate delivery (at-least-once), and idempotent consumers"
    ],
    nextLevel: [
      "Inspect topic messages with CLI/UI tools and validate event-driven flows in automated tests"
    ],
    practice: [
      "Design test cases for duplicate Kafka events, malformed payloads, and delayed consumers"
    ]
  },
  rabbitmq: {
    summary: "Message broker routing asynchronous tasks and events across queues, exchanges, and bindings.",
    mustKnow: [
      "Understand producers, exchanges (direct/topic/fanout), queues, routing keys, and consumers",
      "Test message acknowledgment (ack/nack), retries, dead-letter exchanges (DLX), and TTL",
      "Inspect queues via RabbitMQ Management UI when async flows stall"
    ],
    nextLevel: [
      "Verify graceful recovery when a consumer crashes mid-processing"
    ],
    practice: [
      "Trace a flow from API POST -> RabbitMQ queue -> worker DB update -> DLX on failure"
    ]
  },
  json: {
    summary: "Primary lightweight data-interchange format for REST APIs, configs, logs, and automated test fixtures.",
    mustKnow: [
      "Validate syntax, data types (string vs. number vs. boolean vs. null), nested objects, and arrays",
      "Use JSONPath / jq to query nested payloads quickly in tests and CLI",
      "Spot subtle bugs: missing keys vs. null values, stringified numbers, unexpected extra fields"
    ],
    nextLevel: [
      "Use JSON Schema to strictly validate required fields, enums, formats, and patterns"
    ],
    practice: [
      "Write a JSON Schema checking required fields, ISO timestamps, and enum values"
    ]
  },
  xml: {
    summary: "Structured markup format still widely used in SOAP APIs, JUnit/Allure reports, banking, and config files.",
    mustKnow: [
      "Understand tags, attributes, namespaces, well-formedness vs. XSD schema validity",
      "Extract and assert nodes with XPath expressions",
      "Watch for encoding issues, CDATA blocks, and unsafe external entity (XXE) risks"
    ],
    nextLevel: [
      "Parse and validate JUnit XML test artifacts in CI reporting scripts"
    ],
    practice: [
      "Write 3 XPath expressions targeting an attribute, nested element, and list item"
    ]
  },
  http: {
    summary: "Core web protocol behind every browser request and API call — fundamental for debugging and testing.",
    mustKnow: [
      "Request/response anatomy: method, URL, headers, query params, status code, body",
      "Headers: Content-Type, Accept, Authorization, Cookie/Set-Cookie, Cache-Control, CORS",
      "HTTP vs. HTTPS/TLS basics, redirects (301/302), and timeouts"
    ],
    nextLevel: [
      "Understand HTTP/2 multiplexing, keep-alive, chunked encoding, and compression (gzip/br)"
    ],
    practice: [
      "Inspect a real login flow in DevTools and trace every header, cookie, and redirect"
    ]
  },
  browser_devtools: {
    summary: "Built-in Chrome/Firefox/Edge tools for inspecting DOM, debugging JS, tracing network calls, and profiling performance.",
    mustKnow: [
      "Elements tab: inspect DOM, CSS, computed styles, and test CSS/XPath selectors ($() / $$())",
      "Network tab: filter XHR/Fetch, inspect payloads/headers, replay as cURL, throttle speed",
      "Console & Application tabs: spot JS errors, inspect cookies, localStorage, and sessionStorage"
    ],
    nextLevel: [
      "Use Performance/Lighthouse tabs and capture HAR files for detailed bug reports"
    ],
    practice: [
      "Export a failed request from DevTools as cURL and reproduce it cleanly in terminal"
    ]
  },
  microservices: {
    summary: "Architecture splitting an application into independently deployed services communicating via APIs or events.",
    mustKnow: [
      "Understand service boundaries, API gateways, sync HTTP vs. async events, and correlation IDs",
      "Identify failure points: partial outages, version mismatches, retries, and stale caches",
      "Shift heavy testing to contract + component/API tests instead of brittle full-mesh E2E"
    ],
    nextLevel: [
      "Trace requests end-to-end across services using distributed tracing (OpenTelemetry/Jaeger)"
    ],
    practice: [
      "Map how a single user action crosses 3 services and list failure modes at each hop"
    ]
  },
  distributed_systems: {
    summary: "Systems running across multiple nodes where network latency, retries, partial failure, and consistency matter.",
    mustKnow: [
      "Understand eventual consistency, replication lag, timeouts, retries, and idempotency",
      "Watch for race conditions, duplicate processing, clock skew, and split-brain symptoms",
      "Test degraded dependency scenarios instead of assuming everything responds in 50ms"
    ],
    nextLevel: [
      "Understand circuit breakers, rate limiting, backpressure, and dead-letter recovery"
    ],
    practice: [
      "List 5 test scenarios for an API endpoint when a downstream service is slow or returns 503"
    ]
  },
  backend_testing: {
    summary: "Validating server-side business logic, APIs, databases, background jobs, and integrations without relying on the UI.",
    mustKnow: [
      "Verify data flows across API -> service logic -> database -> async worker/queue",
      "Check edge cases in validation, transactions, permissions, batch jobs, and webhooks",
      "Inspect server logs and DB state directly to confirm side effects"
    ],
    nextLevel: [
      "Build fast, isolated backend regression suites running before any UI tests"
    ],
    practice: [
      "Write a backend test checklist verifying an order creation API, DB rows, and email trigger"
    ]
  },
  test_data: {
    summary: "Creating, anonymizing, isolating, and cleaning up reliable test data so suites stay deterministic and compliant.",
    mustKnow: [
      "Avoid shared mutable test accounts that collide during parallel CI runs",
      "Seed data programmatically via API/factories and clean up or namespace by run ID",
      "Never copy unmasked production PII into staging/dev environments"
    ],
    nextLevel: [
      "Use synthetic data generators (Faker) and immutable golden datasets selectively"
    ],
    practice: [
      "Build a test-data factory that generates unique valid users with isolated IDs per run"
    ]
  },
  etl_testing: {
    summary: "Validating Extract-Transform-Load pipelines for completeness, transformation accuracy, data quality, and timing.",
    mustKnow: [
      "Verify row counts, null/duplicate checks, schema mapping, and business transformation rules",
      "Check boundary values, malformed source records, character encoding, and timezone conversions",
      "Test incremental loads, reruns/idempotency, and failure alerting"
    ],
    nextLevel: [
      "Automate SQL/Python reconciliation checks comparing source and target tables"
    ],
    practice: [
      "Write SQL checks for completeness (count), accuracy (sum), nulls, and duplicates"
    ]
  },
  data_migration: {
    summary: "Verifying that records move accurately from legacy systems or old schemas to new targets with zero data loss.",
    mustKnow: [
      "Compare source vs. target record counts, checksums/aggregates, and sampled full records",
      "Check field truncations, type conversions, default values, and relational integrity",
      "Verify rollback/cutover plans and post-migration application behavior"
    ],
    nextLevel: [
      "Automate full reconciliation scripts flagging mismatches with exact primary keys"
    ],
    practice: [
      "Create a reconciliation checklist comparing row counts, sums, nulls, and orphan foreign keys"
    ]
  },
  oauth_oidc_jwt: {
    summary: "Modern authentication and authorization standards used across web apps, SPAs, mobile apps, and APIs.",
    mustKnow: [
      "Distinguish authentication (who you are) vs. authorization (what you can do)",
      "Know OAuth2 (authorization), OIDC (identity layer), and JWT structure (header.payload.signature)",
      "Test token expiry, refresh token flow, invalid/tampered signatures, scopes, and logout"
    ],
    nextLevel: [
      "Understand PKCE, state/nonce CSRF protection, and clock skew issues on tokens"
    ],
    practice: [
      "Decode a sample JWT, inspect exp/aud/scope claims, and list 4 negative auth test cases"
    ]
  },
  websockets: {
    summary: "Testing real-time bidirectional connections (WebSockets, Socket.IO, SSE) and asynchronous event flows.",
    mustKnow: [
      "Inspect WS frames inside DevTools Network -> WS tab",
      "Test reconnect behavior after network drops, auth expiry, duplicate/out-of-order messages",
      "Use event-based waits/assertions in automation instead of static sleeps"
    ],
    nextLevel: [
      "Verify concurrent clients receiving updates consistently and clean disconnect handling"
    ],
    practice: [
      "Test a live WebSocket/chat echo flow including disconnect and reconnect recovery"
    ]
  },
  mcp_integrations: {
    summary: "Model Context Protocol (MCP) connects AI models/agents to external tools, databases, and APIs in a standardized way.",
    mustKnow: [
      "Understand MCP roles: host/client, server, tools, resources, and prompts",
      "Verify tool schemas, input validation, auth boundaries, and error responses",
      "Test least-privilege access so agents cannot run destructive or unauthorized actions"
    ],
    nextLevel: [
      "Automate contract checks against MCP tool outputs and failure fallback behavior"
    ],
    practice: [
      "Review one MCP tool schema and write 4 edge-case/negative invocation checks"
    ]
  },

  // --- Delivery (CI/CD & Infra) ---
  ci_cd: {
    summary: "Automating build, test, and deployment pipelines so every pull request gets fast, reliable quality feedback.",
    mustKnow: [
      "Understand triggers (push, pull_request, schedule, manual dispatch) and stages/jobs",
      "Run automated test suites in CI using environment variables and encrypted secrets",
      "Publish artifacts/reports (HTML, JUnit XML, Playwright traces, screenshots) on failure",
      "Triage CI failures: product bug vs. test flake vs. environment/infra hiccup"
    ],
    nextLevel: [
      "Configure matrix builds, dependency caching, sharding/parallelism, and PR quality gates",
      "Quarantine flaky tests responsibly and track CI duration trends"
    ],
    practice: [
      "Add a CI workflow that runs tests on every PR and uploads failure traces as artifacts"
    ]
  },
  git: {
    summary: "Version control essential for collaborating on automation suites, reviewing PRs, and tracing regressions.",
    mustKnow: [
      "clone, status, add, commit, push, pull, branch, switch/checkout, merge, stash, diff",
      "Resolve merge conflicts cleanly and write concise commit messages",
      "Use git log / git blame / git bisect to find when a regression was introduced"
    ],
    nextLevel: [
      "Interactive rebase basics, cherry-pick, pull request workflows, and .gitignore hygiene"
    ],
    practice: [
      "Practice resolving a merge conflict on a test branch and bisecting a simulated regression"
    ]
  },
  github_actions: {
    summary: "GitHub's built-in CI/CD platform configured via YAML workflows in .github/workflows/.",
    mustKnow: [
      "Read/write YAML workflows: on triggers, jobs, runs-on, steps, uses, run, env, secrets",
      "Use actions/upload-artifact for reports/traces and actions/cache for speed",
      "Control failure behavior with if: always() / if: failure() and matrix strategies"
    ],
    nextLevel: [
      "Create reusable workflows, concurrency groups, and pinned action SHAs for security"
    ],
    practice: [
      "Write a GitHub Actions workflow running Playwright/pytest across a matrix with artifact upload"
    ],
    resources: [
      { label: "GitHub Actions Docs", url: "https://docs.github.com/en/actions" }
    ]
  },
  gitlab_ci: {
    summary: "GitLab's integrated CI/CD pipeline engine defined via .gitlab-ci.yml.",
    mustKnow: [
      "Understand stages, jobs, rules/only, needs (DAG), variables, and runners",
      "Configure artifacts (when: always, expire_in, junit reports) and caching",
      "Inspect pipeline graphs and job logs for failed MR checks"
    ],
    nextLevel: [
      "Use parallel/matrix jobs and downstream/child pipelines for large test suites"
    ],
    practice: [
      "Draft a .gitlab-ci.yml with build, api-test, and ui-smoke stages publishing JUnit XML"
    ]
  },
  jenkins: {
    summary: "Widely used self-hosted CI/CD automation server running Declarative/Scripted Jenkinsfiles.",
    mustKnow: [
      "Read a Jenkinsfile: pipeline, agent, stages, steps, environment, post blocks",
      "Manage credentials safely, trigger parameterized builds, and inspect console output",
      "Archive test artifacts and publish JUnit/Allure reports"
    ],
    nextLevel: [
      "Configure parallel stages and Docker agents to isolate test environments"
    ],
    practice: [
      "Write a Declarative Jenkinsfile running tests inside Docker and archiving Allure/JUnit results"
    ]
  },
  azure_devops: {
    summary: "Microsoft's suite combining Boards, Repos, Pipelines, and Test Plans for enterprise delivery.",
    mustKnow: [
      "Navigate Azure Boards (work items/bugs), Repos (PRs), and YAML Pipelines",
      "Publish test results (PublishTestResults@2) and download pipeline artifacts",
      "Use variable groups and secret variables safely across stages"
    ],
    nextLevel: [
      "Link automated pipeline test runs to Azure Test Plans suites and release gates"
    ],
    practice: [
      "Outline an azure-pipelines.yml running tests and publishing JUnit/TRX results"
    ]
  },
  docker: {
    summary: "Container platform ensuring tests and apps run identically on local machines and CI agents.",
    mustKnow: [
      "Understand images vs. containers, Dockerfile basics, layers, ports, volumes, and env vars",
      "Use docker build, run, ps, logs, exec, stop, and docker compose up/down",
      "Run headless browser or API test suites inside containers cleanly"
    ],
    nextLevel: [
      "Multi-stage builds, healthchecks, .dockerignore, and debugging networking between containers"
    ],
    practice: [
      "Containerize a small pytest or Playwright suite with docker compose and export reports via volume"
    ],
    resources: [
      { label: "Docker Docs", url: "https://docs.docker.com/get-started/" }
    ]
  },
  kubernetes: {
    summary: "Container orchestration platform managing deployments, scaling, networking, and rollouts in cloud environments.",
    mustKnow: [
      "Core concepts: pod, deployment, service, ingress, configmap, secret, namespace",
      "Debug test envs with kubectl get pods, describe, logs, exec, and port-forward",
      "Recognize CrashLoopBackOff, ImagePullBackOff, and readiness/liveness probe failures"
    ],
    nextLevel: [
      "Run ephemeral test environments or Kubernetes-hosted test jobs/runners"
    ],
    practice: [
      "Practice inspecting pod status, events, and container logs using kubectl commands"
    ]
  },
  aws: {
    summary: "Amazon Web Services cloud platform hosting apps, databases, queues, logs, and serverless functions.",
    mustKnow: [
      "Know core services at a QA level: EC2, S3, RDS, Lambda, SQS/SNS, API Gateway, CloudWatch",
      "Inspect CloudWatch logs to debug backend/staging test failures",
      "Understand IAM least-privilege credentials and regions"
    ],
    nextLevel: [
      "Verify S3 uploads, SQS async processing, and Lambda triggers inside automated tests"
    ],
    practice: [
      "Trace a staging API request -> Lambda/ECS -> CloudWatch log stream -> S3/RDS artifact"
    ]
  },
  azure: {
    summary: "Microsoft's cloud platform commonly paired with .NET, enterprise SaaS, and Azure DevOps.",
    mustKnow: [
      "Recognize core services: App Service, AKS, Azure SQL, Blob Storage, Service Bus, Functions",
      "Use Application Insights / Log Analytics to investigate staging defects",
      "Understand resource groups, environments, and Key Vault secrets"
    ],
    nextLevel: [
      "Integrate cloud staging deployments with Azure Pipelines smoke gates"
    ],
    practice: [
      "Query Application Insights traces for failed HTTP 5xx requests in a time window"
    ]
  },
  gcp: {
    summary: "Google Cloud Platform providing compute, Kubernetes (GKE), BigQuery, Pub/Sub, and observability.",
    mustKnow: [
      "Recognize core services: Cloud Run, GKE, Cloud SQL, Cloud Storage, Pub/Sub, BigQuery",
      "Inspect Cloud Logging entries with severity/service filters to triage test failures",
      "Understand IAM service accounts and environment separation"
    ],
    nextLevel: [
      "Trigger smoke/regression jobs against ephemeral Cloud Run preview URLs"
    ],
    practice: [
      "Filter Cloud Logging by error severity and trace ID to isolate a backend issue"
    ]
  },
  linux: {
    summary: "Operating system underlying most CI runners, containers, and cloud servers — essential for CLI debugging.",
    mustKnow: [
      "Navigate filesystem, permissions (chmod/chown), pipes, redirects, grep, find, tail -f",
      "Check processes, memory/disk usage, env vars, and network calls (curl, ps, df, env)",
      "Write simple bash/shell scripts with proper exit codes for CI steps"
    ],
    nextLevel: [
      "Use ssh/scp safely, inspect systemd/journal logs, and troubleshoot port conflicts"
    ],
    practice: [
      "Write a short shell script that checks a health URL, runs tests, and exits non-zero on failure"
    ]
  },
  grafana: {
    summary: "Observability dashboard platform visualizing metrics from Prometheus, k6, InfluxDB, and cloud logs.",
    mustKnow: [
      "Read latency percentiles, error rates, throughput, and CPU/memory panels",
      "Filter dashboards by environment, service, and time range around test runs",
      "Spot regressions or anomalies immediately after deployments or load tests"
    ],
    nextLevel: [
      "Build or customize panels combining k6 load metrics with backend resource alerts"
    ],
    practice: [
      "Review a sample Grafana dashboard and describe 3 signals that indicate a bad release"
    ]
  },
  kibana: {
    summary: "Search and visualization UI for Elasticsearch logs used heavily in QA debugging and root-cause analysis.",
    mustKnow: [
      "Filter logs by timestamp, service, status code, environment, and correlation/trace ID",
      "Use basic KQL queries (field:value AND status>=500) to isolate exceptions quickly",
      "Attach relevant log excerpts/links directly to bug reports"
    ],
    nextLevel: [
      "Save reusable error-monitoring queries and spot spike patterns during regression runs"
    ],
    practice: [
      "Write KQL filters to isolate HTTP 5xx errors for one endpoint over the last hour"
    ]
  },
  sentry: {
    summary: "Error monitoring tool capturing frontend/backend exceptions, stack traces, breadcrumbs, and release regressions.",
    mustKnow: [
      "Read stack traces, user/browser context, breadcrumbs, and affected release versions",
      "Distinguish new regressions vs. known noise/environment errors",
      "Link Sentry issues cleanly into Jira bug tickets"
    ],
    nextLevel: [
      "Use release tags and source maps to pinpoint exact PRs causing client-side errors"
    ],
    practice: [
      "Walk through a Sentry issue and turn its breadcrumbs + trace into crisp repro steps"
    ]
  },
  maven: {
    summary: "Standard Java build and dependency management tool powering Selenium/RestAssured/JUnit/TestNG projects.",
    mustKnow: [
      "Understand pom.xml (dependencies, plugins, profiles, properties) and project layout",
      "Run mvn clean test, pass -D parameters, filter tests (-Dtest=...), and skip/run profiles",
      "Understand Surefire/Failsafe plugins for unit vs. integration test phases"
    ],
    nextLevel: [
      "Configure CI Maven caching and Allure/JUnit report plugins cleanly"
    ],
    practice: [
      "Run a filtered Maven test suite passing base URL via -D flag and generating XML reports"
    ]
  },
  terraform: {
    summary: "Infrastructure as Code (IaC) tool used to provision reproducible cloud environments, networks, and test infra.",
    mustKnow: [
      "Understand HCL basics, state files, plan vs. apply, and providers/modules",
      "Read a terraform plan diff to spot risky environment changes",
      "Recognize why ephemeral IaC test environments reduce drift and flakiness"
    ],
    nextLevel: [
      "Integrate terraform validate/fmt/plan checks into CI pipelines"
    ],
    practice: [
      "Explain what terraform plan checks before applying changes to a staging environment"
    ]
  },
  code_review: {
    summary: "Reviewing application and test PRs for clarity, reliability, edge-case coverage, and maintainability.",
    mustKnow: [
      "Look for flaky waits, hard-coded data/secrets, weak assertions, and duplicated logic",
      "Check whether new behavior has meaningful positive and negative test coverage",
      "Give concise, constructive, actionable feedback tied to risk"
    ],
    nextLevel: [
      "Review app PRs for testability hooks, error handling, and missing edge cases before merge"
    ],
    practice: [
      "Review an old test PR and leave 4 concrete improvements for reliability or readability"
    ]
  },

  // --- Domains ---
  fintech: {
    summary: "Financial technology products demanding high precision, auditability, security, and regulatory awareness.",
    mustKnow: [
      "Decimal/rounding precision, currency formatting, timezones, and idempotent operations",
      "Audit logs, strong auth/permissions, and strict PII/card-data handling",
      "Edge cases around failed, pending, reversed, and duplicate transactions"
    ],
    nextLevel: [
      "Familiarity with KYC/AML workflows, reconciliation, and regulatory reporting checks"
    ],
    practice: [
      "List 8 critical test cases for a multi-currency transfer feature"
    ]
  },
  banking_domain: {
    summary: "Core banking, accounts, loans, cards, and ledgers where accuracy, reconciliation, and compliance are non-negotiable.",
    mustKnow: [
      "Account balances, ledger debits/credits, rounding rules, cut-off times, and business days",
      "Role-based access, approval workflows (maker-checker), and audit trails",
      "Strong data masking and compliance boundaries in test environments"
    ],
    nextLevel: [
      "Batch/end-of-day processing checks and settlement reconciliation"
    ],
    practice: [
      "Draft a test checklist for ledger balance accuracy across debit, fee, and refund events"
    ]
  },
  payments_domain: {
    summary: "Payment processing, gateways, cards, refunds, chargebacks, and webhook-driven settlement flows.",
    mustKnow: [
      "Authorization, capture, void, refund, partial refund, and chargeback lifecycles",
      "Idempotency keys, asynchronous webhooks, duplicate callbacks, and declined-card codes",
      "PCI awareness: never log raw PAN/CVV; use gateway sandbox test cards"
    ],
    nextLevel: [
      "3DS/SCA authentication challenges, multi-currency FX fees, and payout reconciliation"
    ],
    practice: [
      "Write a state-transition test matrix for a payment from Pending -> Authorized -> Captured/Refunded"
    ]
  },
  b2b_saas: {
    summary: "Multi-tenant business software involving organizations, roles, billing plans, integrations, and admin workflows.",
    mustKnow: [
      "Tenant isolation (users in Org A must never see Org B data via UI or API)",
      "RBAC permissions (Owner/Admin/Member/Viewer), SSO, invites, and seat limits",
      "Subscription plans, trials, feature flags, upgrades/downgrades, and usage quotas"
    ],
    nextLevel: [
      "Backward compatibility across API versions, webhooks, and enterprise audit logs"
    ],
    practice: [
      "Create an RBAC + tenant-isolation test matrix for a B2B workspace API"
    ]
  },
  gaming_domain: {
    summary: "Real-time games and iGaming products requiring state-machine accuracy, math/RNG checks, and device performance.",
    mustKnow: [
      "State transitions, session recovery after disconnect, bonus/reward rules, and edge payouts",
      "Visual polish, frame pacing, audio/animation sync, and cross-device compatibility",
      "Currency/balance integrity under concurrent or interrupted actions"
    ],
    nextLevel: [
      "Compliance/certification basics (RNG fairness, responsible gaming limits, jurisdiction rules)"
    ],
    practice: [
      "Write test cases covering network disconnect mid-round and balance reconciliation on reconnect"
    ]
  },
  healthcare: {
    summary: "Clinical, telehealth, and health-data software with strict patient safety, privacy (HIPAA/GDPR), and traceability.",
    mustKnow: [
      "Strict data privacy and zero real patient PHI in lower test environments",
      "Audit logs, access controls, timestamp accuracy, and unambiguous error messages",
      "Traceability between requirements, test cases, results, and defect resolution"
    ],
    nextLevel: [
      "Awareness of validation documentation and regulated release sign-off processes"
    ],
    practice: [
      "Outline privacy and traceability checks for a patient record update workflow"
    ]
  },
  retail_ecommerce: {
    summary: "Online shopping flows covering catalog, search, cart, promotions, checkout, fulfillment, and returns.",
    mustKnow: [
      "Cart totals, taxes, discounts/coupons, stacking rules, shipping tiers, and stock limits",
      "Checkout edge cases: payment failures, concurrent last-item purchase, guest vs. account",
      "Mobile web usability, SEO/analytics events, and peak-traffic performance"
    ],
    nextLevel: [
      "Cross-channel sync between web, mobile, ERP/inventory, and order notifications"
    ],
    practice: [
      "Build a pricing/promo decision table covering coupons, free shipping, tax, and partial returns"
    ]
  },
  salesforce: {
    summary: "CRM platform configured with custom objects, flows, validation rules, permissions, and integrations.",
    mustKnow: [
      "Objects, fields, validation rules, profiles/permission sets, and sandbox refresh workflows",
      "Testing declarative Flows, approval processes, email alerts, and API integrations",
      "Understanding Salesforce governor limits and release cycles (3x/year)"
    ],
    nextLevel: [
      "End-to-end automation challenges (dynamic Lightning DOM, Shadow DOM, API data seeding)"
    ],
    practice: [
      "List key regression checks after modifying a Salesforce validation rule and permission set"
    ]
  },
  regulatory_compliance: {
    summary: "Building and testing systems that satisfy legal, security, privacy, or industry rules (GDPR, PCI, SOX, GxP).",
    mustKnow: [
      "Maintain traceable evidence linking requirements -> tests -> execution results -> approvals",
      "Verify audit logs, retention/deletion controls (GDPR), and access segregation",
      "Follow controlled change management and sign-off procedures"
    ],
    nextLevel: [
      "Prepare clear, audit-ready validation summaries without slowing agile delivery unnecessarily"
    ],
    practice: [
      "Create an evidence checklist mapping 3 compliance rules to automated/manual verification"
    ]
  },

  // --- Collaboration ---
  communication: {
    summary: "Clearly surfacing risks, bug impact, test progress, and clarifying questions across engineers, PMs, and stakeholders.",
    mustKnow: [
      "Write concise async updates: status, blockers, risks, and next action",
      "Tailor detail level: stack traces for devs, user/business impact for PMs",
      "Raise risks and requirement gaps early instead of surprising the team before release"
    ],
    nextLevel: [
      "Facilitate productive triage calls and align teams diplomatically on quality trade-offs"
    ],
    practice: [
      "Write a 5-line Friday release-readiness summary covering green checks, risks, and recommendation"
    ]
  },
  agile_scrum: {
    summary: "Delivering quality continuously inside iterative sprints alongside cross-functional Scrum/Kanban teams.",
    mustKnow: [
      "Participate actively in refinement, sprint planning, standups, reviews, and retrospectives",
      "Embed QA in the Definition of Ready (testable ACs) and Definition of Done (tested + automated)",
      "Collaborate closely with devs during the sprint to avoid end-of-sprint QA bottlenecks"
    ],
    nextLevel: [
      "Coach teams on story slicing, pair testing, and continuous improvement from retros"
    ],
    practice: [
      "List 3 concrete QA inputs you would bring to backlog refinement for an upcoming epic"
    ]
  },
  ownership: {
    summary: "Independently driving quality tasks from ambiguity to resolution without needing step-by-step micromanagement.",
    mustKnow: [
      "Proactively investigate failures, unblock missing data/access, and propose next steps",
      "Follow through on bug fixes, flaky tests, and post-release checks until verified closed",
      "Manage priorities clearly when multiple features compete for test time"
    ],
    nextLevel: [
      "Identify systemic team pain points (slow CI, brittle envs) and drive lasting improvements"
    ],
    practice: [
      "Pick one recurring QA friction point and propose a small concrete fix with measurable impact"
    ]
  },
  mentoring: {
    summary: "Helping teammates level up on testing practices, automation patterns, debugging, and engineering habits.",
    mustKnow: [
      "Give clear, empathetic code-review and bug-report feedback explaining the why",
      "Pair with junior QAs or devs on test design and locator/debugging techniques",
      "Document onboarding guides and troubleshooting playbooks"
    ],
    nextLevel: [
      "Shape team-wide learning sessions and grow independent ownership across engineers"
    ],
    practice: [
      "Write a short 1-page onboarding doc showing how to run and debug your test suite locally"
    ]
  },
  english_upper_intermediate: {
    summary: "Confident professional B2+ English for async specs, bug reports, interviews, demos, and technical discussions.",
    mustKnow: [
      "Explain complex bugs, root causes, and trade-offs clearly in written and spoken English",
      "Lead standup updates, sprint demos, and triage discussions without hesitation",
      "Handle technical interview questions using concise STAR-structured stories"
    ],
    nextLevel: [
      "Refine nuance and persuasion when negotiating scope, risks, or timelines with stakeholders"
    ],
    practice: [
      "Record a 2-minute spoken walkthrough of one bug you caught and how you prevented regressions"
    ]
  },
  english_intermediate: {
    summary: "Practical B1 English for reading documentation, writing clear tickets, and collaborating in daily team syncs.",
    mustKnow: [
      "Read requirements, technical docs, logs, and API specs accurately",
      "Write crisp bug reports, test steps, and Slack/Jira updates",
      "Communicate progress, blockers, and clarifying questions in standups"
    ],
    nextLevel: [
      "Build vocabulary for discussing test strategy, risk, and automation architecture confidently"
    ],
    practice: [
      "Write 3 bug reports and a sprint update in clear, simple English sentences"
    ]
  },

  // --- Other ---
  years_3_plus: {
    summary: "Mid-level readiness expectation: independent test execution, solid automation contributions, and reliable judgment.",
    mustKnow: [
      "Own feature testing end-to-end across manual, API, and automated layers",
      "Write maintainable tests independently and participate constructively in code reviews",
      "Communicate risks clearly and deliver reliably with minimal supervision"
    ],
    nextLevel: [
      "Prepare 4 concrete impact stories (bug prevented, flake reduced, CI sped up, feature shipped)"
    ],
    practice: [
      "Map your top 3 projects to measurable outcomes (time saved, escapes reduced, coverage gained)"
    ]
  },
  years_5_plus: {
    summary: "Senior readiness expectation: shaping test strategy, mentoring peers, and scaling reliable quality engineering.",
    mustKnow: [
      "Architect test frameworks and CI quality gates across multiple services or platforms",
      "Drive cross-team risk decisions, root-cause prevention, and automation ROI",
      "Mentor engineers and elevate quality standards beyond your own tickets"
    ],
    nextLevel: [
      "Articulate trade-offs between speed, reliability, cost, and business risk clearly in interviews"
    ],
    practice: [
      "Prepare a 5-minute system/test-strategy walkthrough from a real product you supported"
    ]
  },
  figma: {
    summary: "Design collaboration tool used by QA to compare implemented UI against specs, spacing, states, and responsive frames.",
    mustKnow: [
      "Inspect typography, spacing, colors, assets, and responsive breakpoints in Dev Mode",
      "Check interactive prototypes and alternate states (hover, disabled, empty, error, mobile)",
      "Leave clear, pinpoint QA comments linked directly to specific frames"
    ],
    nextLevel: [
      "Catch accessibility contrast, overflow, and localization length issues directly in design reviews"
    ],
    practice: [
      "Audit one implemented screen against its Figma frame and log spacing/state discrepancies"
    ]
  },
  // --- Additional Graph Skills ---
  quality_systems: {
    summary: "Formal Quality Management Systems (QMS) and internal/external audit readiness practices.",
    mustKnow: ["Understand SOPs, controlled documents, CAPA, and audit trails", "Keep objective execution evidence linked to approved requirements"],
    nextLevel: ["Prepare clear walkthrough evidence for ISO/GxP quality audits"],
    practice: ["Outline the artifacts an auditor asks for during a release review"]
  },
  degree_or_equivalent: {
    summary: "Foundational CS/engineering knowledge equivalent to a technical degree or proven practical experience.",
    mustKnow: ["Basic algorithms, data structures, HTTP/networking, databases, and debugging", "Ability to read unfamiliar code and technical specs quickly"],
    nextLevel: ["Connect software architecture decisions directly to testing risk"],
    practice: ["Summarize a complex system you tested in one crisp architecture diagram"]
  },
  problem_solving: {
    summary: "Breaking down ambiguous bugs, flaky tests, and system failures methodically until resolved.",
    mustKnow: ["Reproduce reliably, isolate variables, form hypotheses, and test one change at a time", "Use logs, diffs, and minimal repro steps instead of guessing"],
    nextLevel: ["Spot patterns across unrelated failures to fix root systemic causes"],
    practice: ["Walk through one tricky bug using problem -> hypotheses -> checks -> fix"]
  },
  gxp_validation: {
    summary: "Good Practice (GxP) & Computer System Validation (CSV) ensuring regulated life-sciences software is fit for intended use.",
    mustKnow: ["Understand IQ/OQ/PQ, URS traceability, and ALCOA+ data integrity principles", "Follow change control and deviation documentation strictly"],
    nextLevel: ["Apply risk-based validation (CSA) to focus rigor on patient-safety impact"],
    practice: ["Map a simple requirement through URS -> OQ script -> objective evidence"]
  },
  risk_management: {
    summary: "Identifying, rating, mitigating, and tracking technical and business quality risks continuously.",
    mustKnow: ["Rate likelihood x severity/impact objectively", "Document mitigations, owners, and residual risk clearly before release"],
    nextLevel: ["Integrate risk reviews into planning and change-control gates"],
    practice: ["Create a 5-row risk matrix for an upcoming feature release"]
  },
  cloud: {
    summary: "Working with cloud-hosted environments, managed services, logs, and ephemeral test infrastructure.",
    mustKnow: ["Understand regions, environments, IAM roles, secrets, storage, and managed databases", "Read cloud logs and metrics when staging tests fail"],
    nextLevel: ["Troubleshoot networking, autoscaling, and serverless async flows"],
    practice: ["Draw the cloud components serving one API endpoint in your target stack"]
  },
  software_validation: {
    summary: "Confirming software fulfills intended use and stakeholder needs in realistic operational environments.",
    mustKnow: ["Distinguish verification (built right) from validation (right thing built)", "Document objective evidence matching approved acceptance criteria"],
    nextLevel: ["Align validation rigor with risk and regulatory requirements"],
    practice: ["Write a short validation summary comparing intended use vs. actual evidence"]
  },
  capa: {
    summary: "Corrective and Preventive Actions (CAPA) process for fixing root causes of quality failures permanently.",
    mustKnow: ["Distinguish immediate containment, corrective action (fix cause), and preventive action (stop recurrence)", "Tie every CAPA to an owner, deadline, and effectiveness check"],
    nextLevel: ["Identify recurring deviation trends early before audits flag them"],
    practice: ["Draft a 1-page CAPA outline for a recurring escaped release defect"]
  },
  client_server: {
    summary: "Understanding request/response lifecycles, state management, and failure boundaries between clients and servers.",
    mustKnow: ["Trace user actions from UI -> HTTP/API -> server -> DB -> response -> UI render", "Spot mismatched validation between frontend and backend"],
    nextLevel: ["Debug caching, latency, concurrency, and retry edge cases across the wire"],
    practice: ["Test one form with client-side validation disabled to verify server-side enforcement"]
  },
  event_driven: {
    summary: "Testing asynchronous event-based systems using queues, streams, webhooks, or pub/sub messaging.",
    mustKnow: ["Verify event schema, delivery timing, ordering, duplicates, and dead-letter handling", "Assert eventual consistency cleanly rather than hard sleeps"],
    nextLevel: ["Simulate out-of-order, delayed, and poisoned events in automated suites"],
    practice: ["Design 4 async test cases for a webhook/event consumer flow"]
  },
  pharma_gxp: {
    summary: "Pharmaceutical and life-sciences domain governed by strict GxP, GMP, and data-integrity expectations.",
    mustKnow: ["Understand ALCOA+, electronic signatures (21 CFR Part 11/Annex 11), and audit trails", "Follow controlled SOPs and traceable test documentation"],
    nextLevel: ["Collaborate effectively with QA Compliance/CSV leads during release sign-off"],
    practice: ["List 4 controls required for electronic records and audit trails"]
  },
  automation_strategy: {
    summary: "Choosing what, where, and how to automate to maximize confidence while keeping maintenance low.",
    mustKnow: ["Apply the test pyramid: more unit/API checks, fewer focused UI E2E flows", "Evaluate automation ROI, stability, and team ownership before adding tools"],
    nextLevel: ["Define flake budgets, CI runtime targets, and migration roadmaps from manual checks"],
    practice: ["Prioritize 10 manual test cases into Automate Now / Later / Keep Manual"]
  },
  change_control: {
    summary: "Evaluating, approving, documenting, and verifying system changes safely before production release.",
    mustKnow: ["Assess impact scope, regression needs, rollback plans, and approvals", "Keep records traceable from change request through verification sign-off"],
    nextLevel: ["Streamline risk-based change reviews without sacrificing auditability"],
    practice: ["Fill out an impact assessment for a database schema change"]
  },
  fmea: {
    summary: "Failure Mode and Effects Analysis: systematically spotting how features can fail and prioritizing mitigations.",
    mustKnow: ["Score Severity, Occurrence, and Detection to compute risk priority (RPN)", "Turn top failure modes directly into test scenarios and alerts"],
    nextLevel: ["Run lightweight FMEA workshops during design reviews"],
    practice: ["Run a 5-row FMEA on a payment or login flow"]
  },
  networking_l2_l3: {
    summary: "Layer 2/3 networking fundamentals covering Ethernet switching, VLANs, IP routing, and packet troubleshooting.",
    mustKnow: ["Understand MAC/IP, subnetting, ARP, VLAN tagging, gateways, and routing tables", "Use ping, traceroute, tcpdump/Wireshark basics to isolate connectivity drops"],
    nextLevel: ["Validate failover, convergence, and ACL behavior across topologies"],
    practice: ["Trace a packet path across two VLANs through an L3 switch/router"]
  },
  privacy_security_testing: {
    summary: "Validating data privacy (GDPR minimization, consent, deletion) alongside core application security checks.",
    mustKnow: ["Verify PII masking in logs/URLs, access controls, consent toggles, and data export/deletion", "Check auth/authz boundaries and basic OWASP risks on APIs"],
    nextLevel: ["Automate auth/permission regression checks in API CI suites"],
    practice: ["Audit one endpoint response for over-exposed PII fields"]
  },
  quality_leadership: {
    summary: "Guiding quality vision, standards, hiring/mentoring, and risk communication across teams.",
    mustKnow: ["Align engineering and product on release risk and quality priorities", "Unblock QA bottlenecks and establish lightweight, effective standards"],
    nextLevel: ["Scale quality ownership across developers rather than acting as a single gatekeeper"],
    practice: ["Write a 1-paragraph quality charter for a cross-functional product squad"]
  },
  russian: {
    summary: "Russian language proficiency requested by teams operating across Russian-speaking markets or users.",
    mustKnow: ["Verify UI localization, typography, pluralization rules, and search behavior in Russian", "Communicate requirements and bug reports clearly when working in RU-speaking teams"],
    nextLevel: ["Maintain consistent glossary and bilingual technical terminology"],
    practice: ["Review a Russian-localized screen for truncation, plural forms, and phrasing"]
  },
  statistical_analysis: {
    summary: "Using statistics to interpret quality metrics, load-test percentiles, sampling, and defect trends accurately.",
    mustKnow: ["Understand mean vs. median vs. p95/p99, standard deviation, and sample size limits", "Spot misleading averages and random noise vs. real regressions"],
    nextLevel: ["Apply control charts or A/B confidence checks when assessing quality shifts"],
    practice: ["Compare mean vs. p95 latency on a skewed dataset and explain the difference"]
  },
  validation_documentation: {
    summary: "Authoring and reviewing URS, validation plans, test protocols (IQ/OQ/PQ), traceability matrices, and summary reports.",
    mustKnow: ["Link every URS item to test steps and objective execution evidence", "Write unambiguous expected results and clear deviation justifications"],
    nextLevel: ["Review protocols efficiently for completeness before execution starts"],
    practice: ["Build a minimal Requirements Traceability Matrix (RTM) for 5 requirements"]
  },
  analytical_thinking: {
    summary: "Decomposing complex behaviors, spotting subtle inconsistencies, and reasoning from evidence.",
    mustKnow: ["Question hidden assumptions in specs and edge cases", "Verify claims with direct data (logs, DB, API responses) rather than intuition"],
    nextLevel: ["Connect micro bugs to macro product or architectural risks"],
    practice: ["Break a complex requirement into inputs, rules, states, and failure modes"]
  },
  cookies_sessions: {
    summary: "Validating browser session persistence, cookie security flags, expiration, and logout behavior.",
    mustKnow: ["Understand HttpOnly, Secure, SameSite (Lax/Strict/None), Domain, Path, and Max-Age", "Test session timeout, concurrent tabs, logout invalidation, and cookie clearing"],
    nextLevel: ["Spot CSRF/session-fixation misconfigurations during auth testing"],
    practice: ["Inspect auth cookies in DevTools Application tab and check every security flag"]
  },
  data_integrity: {
    summary: "Ensuring data remains accurate, complete, consistent, and traceable across creation, updates, and integrations.",
    mustKnow: ["Check constraints, uniqueness, rounding, timezone consistency, and orphan records", "Apply ALCOA+ principles when testing regulated systems"],
    nextLevel: ["Automate periodic integrity assertions across tables and event streams"],
    practice: ["Write 3 SQL queries catching nulls, duplicates, or broken foreign keys"]
  },
  data_pipelines: {
    summary: "Verifying batch and streaming data pipelines from ingestion through transformation, storage, and downstream consumption.",
    mustKnow: ["Validate schema drift, row counts, deduplication, late-arriving data, and reruns", "Verify failure alerting and partial-load recovery"],
    nextLevel: ["Use automated data-quality checks (e.g. Great Expectations/dbt tests) in CI"],
    practice: ["List 5 edge-case test records (null, duplicate, huge string, bad date, future timestamp)"]
  },
  database_testing: {
    summary: "Directly testing schemas, constraints, queries, transactions, indexes, and stored procedures.",
    mustKnow: ["Verify CRUD persistence, foreign keys, cascades, defaults, and migration safety", "Check transaction rollback on mid-operation errors"],
    nextLevel: ["Inspect query plans for regression on large realistic datasets"],
    practice: ["Test a unique/FK constraint and verify clean error handling in the API"]
  },
  deviation_management: {
    summary: "Documenting, investigating, assessing impact, and closing unexpected test/process deviations.",
    mustKnow: ["Record exact facts, affected scope, root cause, and disposition cleanly", "Distinguish test-script errors, env issues, and genuine product defects"],
    nextLevel: ["Link recurring deviations to systemic CAPA improvements"],
    practice: ["Write a crisp deviation summary with immediate containment and impact"]
  },
  enterprise_apps: {
    summary: "Testing complex internal/B2B platforms featuring heavy workflows, integrations, SSO, and strict permissions.",
    mustKnow: ["Verify roles/approvals, bulk actions, exports, audit logs, and legacy integrations", "Coordinate test environments and shared sandbox data carefully"],
    nextLevel: ["Prioritize regression around cross-system integration seams"],
    practice: ["Map key integration touchpoints for a CRM + ERP + billing workflow"]
  },
  fintech_compliance: {
    summary: "Testing financial regulatory controls including KYC/AML, transaction monitoring, audit trails, and reporting.",
    mustKnow: ["Verify immutable audit logs, threshold checks, and access segregation", "Check sanctions/PEP/edge-case screening flows using synthetic test data"],
    nextLevel: ["Maintain complete traceability for regulatory inspections"],
    practice: ["List 5 compliance-focused test scenarios for customer onboarding"]
  },
  gmp: {
    summary: "Good Manufacturing Practice (GMP/cGMP) awareness for pharma/biotech systems impacting product quality.",
    mustKnow: ["Respect controlled procedures, ALCOA+ integrity, audit trails, and batch traceability", "Never bypass documented approval or deviation steps"],
    nextLevel: ["Understand how digital systems support lot release and exception review"],
    practice: ["Explain ALCOA+ in one sentence per letter for a QA interview"]
  },
  high_load: {
    summary: "Testing products serving heavy concurrent traffic with tight latency, availability, and scaling expectations.",
    mustKnow: ["Check bottlenecks, caching behavior, timeouts, graceful degradation, and rate limits", "Review p95/p99 latency and error spikes under realistic load"],
    nextLevel: ["Test failover, autoscaling ramp-up lag, and database connection pool exhaustion"],
    practice: ["Identify 4 failure risks when traffic jumps 10x in 2 minutes"]
  },
  medical_devices: {
    summary: "Quality expectations for regulated medical device software (IEC 62304, ISO 13485, risk controls).",
    mustKnow: ["Maintain strict requirements-to-test traceability and risk-control verification", "Follow design controls and objective evidence standards"],
    nextLevel: ["Distinguish safety classes and verification rigor accordingly"],
    practice: ["Trace a safety requirement to its automated/manual verification test"]
  },
  manual_to_automation: {
    summary: "Methodically converting high-value manual regression checks into stable, maintainable automated suites.",
    mustKnow: ["Audit manual cases first: prune obsolete steps and push permutations to API tests", "Pair automated scripts with clear reporting and CI runs before retiring manual checks"],
    nextLevel: ["Track saved regression hours and flake rates to prove migration value"],
    practice: ["Take 3 manual checklist items and design the right unit/API/UI test layer for each"]
  },
  regulatory_reporting: {
    summary: "Validating financial or compliance reports submitted to regulators for accuracy, schema, and timeliness.",
    mustKnow: ["Verify calculation formulas, totals, rounding, cut-off dates, and output file schemas (XML/XBRL/CSV)", "Reconcile report figures directly against source ledger tables"],
    nextLevel: ["Test amended/restated submissions and rejection-handling workflows"],
    practice: ["Draft a reconciliation checklist comparing source DB sums against an exported CSV report"]
  },
  traceability: {
    summary: "Maintaining bidirectional links between requirements, test cases, executions, automated specs, and defects.",
    mustKnow: ["Ensure every critical requirement has at least one linked test and result", "Update links cleanly when scope changes during sprints"],
    nextLevel: ["Automate traceability tagging between Jira keys and CI test reports"],
    practice: ["Tag 3 automated tests with requirement IDs and outline a coverage report"]
  },
  slot_mechanics: {
    summary: "Testing slot game math, reel states, paylines, bonuses, free spins, interrupts, and payout accuracy.",
    mustKnow: ["Verify bet/win/balance math, paytable rules, bonus triggers, and max-win caps", "Test disconnect/reload state recovery mid-spin and autoplay interruption"],
    nextLevel: ["Use seeded/forced RNG states in staging to verify rare bonus combinations"],
    practice: ["List 6 edge cases for free-spin re-triggers and mid-bonus disconnects"]
  },
  transformation_programs: {
    summary: "Coordinating QA across multi-team migrations, platform modernizations, and large phased rollouts.",
    mustKnow: ["Validate coexistence/parallel runs between legacy and new systems", "Keep stakeholders aligned on readiness gates, cutover plans, and rollback criteria"],
    nextLevel: ["Track cross-team dependencies and integration risks proactively"],
    practice: ["Draft a cutover smoke checklist comparing legacy vs. target outputs"]
  },
  network_protocols: {
    summary: "Validating VLAN, ACL, QoS, tunneling, and traffic-control behavior across network equipment.",
    mustKnow: ["Verify ACL permit/deny rules, VLAN isolation, QoS priority queues, and tunnel encapsulation", "Inspect counters and packet captures to confirm policy enforcement"],
    nextLevel: ["Automate multi-node topology checks and failover tests"],
    practice: ["Write positive and negative ACL test cases for two subnets"]
  },
  years_10_plus: {
    summary: "Principal/Staff-level scope: org-wide quality architecture, cross-team strategy, and engineering leadership.",
    mustKnow: ["Drive systemic reliability, test infrastructure, and quality culture across multiple squads", "Tie quality investments directly to business velocity and risk reduction"],
    nextLevel: ["Coach senior engineers and align leadership on pragmatic engineering trade-offs"],
    practice: ["Prepare 2 end-to-end transformation stories with measurable org impact"]
  },
  years_6_plus: {
    summary: "Senior/Lead-level scope: owning automation architecture, complex risk decisions, and team mentorship.",
    mustKnow: ["Lead test strategy, framework evolution, and CI reliability independently", "Mentor peers and influence architecture for better testability"],
    nextLevel: ["Balance rapid delivery against long-term maintainability and defect escape risk"],
    practice: ["Prepare a concise summary of a framework or CI process you improved end-to-end"]
  },
  ai_governance: {
    summary: "Understanding AI compliance, EU AI Act risk categories, transparency, logging, and safety guardrails.",
    mustKnow: ["Know risk-tiered obligations, human oversight expectations, and documentation needs", "Verify audit logging, bias/safety testing, and user disclosures"],
    nextLevel: ["Map product AI features to concrete evaluation and governance gates"],
    practice: ["List 4 test checks for transparency, fallback, and oversight on an AI feature"]
  },
  model_safety_testing: {
    summary: "Testing AI/ML models for robustness, prompt injection, toxicity, bias, and unsafe edge outputs.",
    mustKnow: ["Probe adversarial inputs, jailbreaks, out-of-distribution prompts, and refusal consistency", "Track false positives (over-blocking) alongside false negatives (unsafe leaks)"],
    nextLevel: ["Build repeatable red-team datasets to catch safety regressions after model updates"],
    practice: ["Write 6 adversarial prompts testing boundary enforcement for an assistant"]
  },
  alm_tools: {
    summary: "Application Lifecycle Management suites (ALM / ALM Octane) linking requirements, tests, runs, and defects.",
    mustKnow: ["Organize test hierarchies, execution suites, defects, and release milestones", "Export traceability and pass/fail status dashboards"],
    nextLevel: ["Integrate automated CI test results into ALM Octane pipelines"],
    practice: ["Map a requirement -> test -> run -> defect flow inside an ALM workspace"]
  },
  angular: {
    summary: "TypeScript-based SPA framework common in enterprise apps; helpful for UI debugging and stable locators.",
    mustKnow: ["Recognize async rendering, reactive forms, RxJS network calls, and routing states", "Inspect component state/DOM cleanly and wait on real UI states instead of sleeps"],
    nextLevel: ["Spot change-detection glitches and mock backend APIs in Playwright/Cypress"],
    practice: ["Automate a reactive form submission with validation error checks"]
  },
  app_store_release: {
    summary: "Preparing and verifying mobile app submissions for Apple App Store and Google Play release tracks.",
    mustKnow: ["Verify versioning/build numbers, release notes, signing, TestFlight/internal tracks, and upgrade paths", "Check store compliance basics (privacy labels, permissions prompts, deep links)"],
    nextLevel: ["Coordinate staged rollouts and crash monitoring (Crashlytics/Sentry) post-release"],
    practice: ["Create a pre-submission mobile release checklist covering upgrade + fresh install"]
  },
  aql_inspection: {
    summary: "Acceptable Quality Limit (AQL) statistical sampling used in manufacturing and hardware-adjacent QA.",
    mustKnow: ["Understand lot size, inspection level, critical/major/minor defects, and accept/reject thresholds"],
    nextLevel: ["Interpret sampling plans accurately to balance inspection cost and defect risk"],
    practice: ["Look up an AQL 2.5 plan for a sample lot and state the accept/reject numbers"]
  },
  argocd: {
    summary: "GitOps continuous delivery controller for Kubernetes syncing cluster state automatically from Git.",
    mustKnow: ["Read app Sync status (Synced/OutOfSync) and Health status (Healthy/Degraded/Progressing)", "Verify deployed image tag/revision matches the expected commit before testing"],
    nextLevel: ["Spot drift or failed rollout hooks quickly during staging triage"],
    practice: ["Inspect an Argo CD app diff to verify which version is live on staging"]
  },
  axiomsl: {
    summary: "Enterprise regulatory reporting platform (ControllerView / RegCloud) used by banks and financial institutions.",
    mustKnow: ["Understand data ingestion, aggregation rules, report validation checks, and workflow states", "Reconcile generated regulatory figures against source feeds"],
    nextLevel: ["Test rule-version upgrades and regression diffs across reporting periods"],
    practice: ["Document key regression checks for a regulatory report template update"]
  },
  bamboo: {
    summary: "Atlassian CI/CD server integrated with Jira and Bitbucket for build, test, and deployment plans.",
    mustKnow: ["Navigate build plans, stages, jobs, artifacts, and JUnit test result parsing", "Trigger parameterized staging test plans and inspect build logs"],
    nextLevel: ["Link failing builds directly to Jira issues/branches cleanly"],
    practice: ["Map a Bamboo plan running API + UI smoke tests after deployment"]
  },
  lot_release: {
    summary: "Regulated pharma/biotech QA workflow verifying complete batch records before releasing product lots.",
    mustKnow: ["Verify completeness of manufacturing/QC documentation, deviations, and approvals", "Ensure electronic records maintain integrity and traceability"],
    nextLevel: ["Spot missing signatures or unresolved exceptions before disposition"],
    practice: ["Draft a 6-item batch-record completeness checklist"]
  },
  cpp: {
    summary: "C/C++ languages used in embedded, desktop, gaming, networking, and performance-critical systems.",
    mustKnow: ["Read basic code, pointers/references, memory lifecycle, build errors, and compiler warnings", "Know common defect classes: buffer overflows, null derefs, memory leaks, UB"],
    nextLevel: ["Run tests with Sanitizers (ASan/UBSan) or GoogleTest basics"],
    practice: ["Write a small unit test catching an out-of-bounds or null-pointer edge case"]
  },
  circleci: {
    summary: "Cloud CI/CD platform configured via .circleci/config.yml with workflows, orbs, and parallelism.",
    mustKnow: ["Read config.yml: executors, jobs, steps, workflows, store_test_results, store_artifacts", "Use caching and test splitting for faster PR pipelines"],
    nextLevel: ["Use orbs and reusable commands cleanly across repositories"],
    practice: ["Outline a CircleCI workflow running Playwright with store_artifacts on failure"]
  },
  computer_system_validation: {
    summary: "Structured validation lifecycle (CSV/CSA) proving computerized systems comply with GxP rules.",
    mustKnow: ["Know V-model artifacts: URS, FS/DS, IQ/OQ/PQ, RTM, and VSR", "Verify audit trails, electronic signatures, and access control thoroughly"],
    nextLevel: ["Apply critical thinking to scale testing effort by patient/data risk"],
    practice: ["Draft a 4-row traceability matrix linking URS items to OQ test IDs"]
  },
  computer_vision: {
    summary: "Testing ML/vision products involving image/video inputs, detections, thresholds, and edge lighting.",
    mustKnow: ["Evaluate precision/recall/false-positive balance on curated labeled test sets", "Test varied lighting, angles, occlusions, resolutions, and corrupt/empty images"],
    nextLevel: ["Track model accuracy regressions and inference latency across releases"],
    practice: ["Build a 10-case edge-condition matrix for a document/object recognition flow"]
  },
  concurrent_user_journeys: {
    summary: "Testing multiple users acting simultaneously on shared resources to expose race conditions and locking bugs.",
    mustKnow: [
      "Test simultaneous edits, double-submits, last-item purchases, and shared-account updates",
      "Check optimistic/pessimistic locking, idempotency, and stale UI state refresh"
    ],
    nextLevel: ["Reproduce races programmatically using parallel API requests"],
    practice: ["Fire 5 concurrent POST/PATCH requests against one resource and verify state consistency"]
  },
  databricks: {
    summary: "Unified lakehouse platform (Spark/Delta Lake) for ETL pipelines, analytics, and ML workflows.",
    mustKnow: ["Query Delta tables with Spark SQL, verify row counts, schemas, and partition freshness", "Inspect job run logs and failed tasks cleanly"],
    nextLevel: ["Automate data-quality reconciliation checks against bronze/silver/gold layers"],
    practice: ["Write a SQL check comparing record counts across silver and gold tables"]
  },
  design_controls: {
    summary: "Regulated product development controls ensuring design inputs, outputs, verification, and changes stay aligned.",
    mustKnow: ["Confirm design inputs match verification tests and change records are complete", "Review objective evidence before phase-gate approvals"],
    nextLevel: ["Keep traceability clean across iterative software updates"],
    practice: ["Verify a sample design change updates both risk and test documentation"]
  },
  devsecops: {
    summary: "Embedding automated security checks (SAST, DAST, secrets, dependency scans) directly into CI/CD pipelines.",
    mustKnow: ["Recognize dependency audits, secret scanning, SAST, and DAST stages in CI", "Triage findings by exploitability/severity rather than ignoring noisy alerts"],
    nextLevel: ["Pin CI dependencies/actions and add basic security headers/auth checks to pipelines"],
    practice: ["Audit a project's dependency lockfile and list any critical CVEs to fix"]
  },
  system_architecture: {
    summary: "Reading high-level system diagrams to spot failure domains, bottlenecks, and optimal test boundaries.",
    mustKnow: ["Trace data across UI, API gateway, services, caches, queues, DBs, and 3rd parties", "Choose the cheapest reliable test layer for each architectural risk"],
    nextLevel: ["Advise engineers on testability hooks and failure isolation during design reviews"],
    practice: ["Annotate a system diagram with your top 5 risk points and test types"]
  },
  edge_cases: {
    summary: "Systematically probing extremes, rare combinations, malformed inputs, and unexpected user sequences.",
    mustKnow: ["Check empty/null/max-length inputs, special characters/Unicode, zero/negative numbers, timezones", "Test rapid double-clicks, back button, expired sessions, and partial network failures"],
    nextLevel: ["Prioritize edge cases by realistic likelihood and blast radius"],
    practice: ["Generate 10 high-signal edge cases for a date-range search + export feature"]
  },
  education_technology: {
    summary: "Testing LMS and EdTech platforms covering courses, grading, roles, accessibility, and live/media content.",
    mustKnow: ["Verify student/teacher/admin permissions, deadlines, timezones, and score calculations", "Check accessibility (WCAG), mobile usability, and reliable progress saving"],
    nextLevel: ["Test concurrent quiz submissions and media streaming under weak networks"],
    practice: ["Write test cases for a timed quiz covering auto-save, disconnect, and late submit"]
  },
  english_a2: {
    summary: "Elementary English level focused on understanding short technical phrases and writing brief clear notes.",
    mustKnow: ["Read basic UI labels, error messages, and simple ticket titles accurately", "Write short structured bug steps (Steps / Expected / Actual)"],
    nextLevel: ["Build everyday QA vocabulary to move comfortably toward B1"],
    practice: ["Write 3 short bug reports using simple present-tense sentences"]
  },
  erp: {
    summary: "Testing integrated Enterprise Resource Planning suites spanning finance, inventory, procurement, and orders.",
    mustKnow: ["Verify end-to-end document flows (order -> fulfillment -> invoice -> ledger)", "Check roles, master data consistency, batch jobs, and downstream integrations"],
    nextLevel: ["Protect critical business-cycle regressions during upgrades and config changes"],
    practice: ["Trace one order-to-cash flow across 3 ERP modules and list validation checks"]
  },
  external_systems: {
    summary: "Verifying integrations with third-party APIs, webhooks, hardware devices, or legacy partner feeds.",
    mustKnow: ["Test happy paths, timeouts, 429/5xx errors, schema changes, and retry/backoff logic", "Use sandboxes or deterministic mocks in CI so suites never flake on external outages"],
    nextLevel: ["Verify webhook signature validation and idempotent duplicate event handling"],
    practice: ["Mock a 503 and a delayed timeout from a 3rd-party API and check graceful UI/API handling"]
  },
  fiddler: {
    summary: "Debugging HTTP/HTTPS proxy (Fiddler / Charles / mitmproxy) for inspecting, modifying, and throttling traffic.",
    mustKnow: ["Capture desktop/mobile traffic, inspect headers/payloads, and filter by host", "Set breakpoints or auto-responders to simulate 4xx/5xx/slow responses"],
    nextLevel: ["Debug SSL pinning, mobile proxy setup, and complex auth redirect chains"],
    practice: ["Intercept one API response and mock an empty or 500 payload to verify UI error handling"]
  },
  fraud_detection: {
    summary: "Testing risk-scoring, velocity rules, identity checks, and fraud alert workflows accurately.",
    mustKnow: ["Test rule thresholds (boundary values), false positives, manual review queues, and audit logs", "Verify privacy/masking for sensitive identity signals"],
    nextLevel: ["Evaluate rule changes against historical replay sets safely"],
    practice: ["Design boundary test cases for a velocity rule (e.g., 3 failed logins/5 transactions)"]
  },
  german_language: {
    summary: "German language capability for DACH-market products, documentation, or stakeholder collaboration.",
    mustKnow: ["Verify German localization: longer string truncation, umlauts (ä/ö/ü/ß), number/date formats (1.234,56)", "Confirm accurate formal vs. informal tone across UI copy"],
    nextLevel: ["Communicate technical updates cleanly with German-speaking teams"],
    practice: ["Check a German-localized form for text overflow and locale decimal formatting"]
  },
  bigquery: {
    summary: "Google Cloud serverless data warehouse queried via standard SQL for large-scale analytics and QA validation.",
    mustKnow: ["Run SELECT/JOIN/GROUP BY queries with partition filters to control cost", "Verify schema types, nulls, duplicates, and daily load freshness"],
    nextLevel: ["Reconcile BigQuery reporting tables against operational source DB exports"],
    practice: ["Write a partitioned BigQuery query checking daily event counts for gaps"]
  },
  gxp_change_control: {
    summary: "Change control tailored to GxP-regulated systems ensuring validated state is preserved across updates.",
    mustKnow: ["Assess validated-system impact, required re-testing, approvals, and updated docs", "Record objective verification before promoting changes to production"],
    nextLevel: ["Scope targeted regression based on risk rather than re-running everything blindly"],
    practice: ["Draft a change-impact note explaining which validation scripts require rerun"]
  },
  hubspot: {
    summary: "CRM and marketing automation platform featuring contacts, deals, workflows, forms, and webhooks.",
    mustKnow: ["Test form submissions, lead routing, lifecycle stage transitions, and sync integrations", "Verify deduplication, field mappings, and permission boundaries"],
    nextLevel: ["Check API rate limits and retry behavior for CRM webhook syncs"],
    practice: ["Verify a web form creates one contact, sets stage, and triggers the expected email"]
  },
  device_debugging: {
    summary: "Capturing and interpreting iOS/Android device logs, crashes, and system diagnostics during mobile QA.",
    mustKnow: ["Use adb logcat / Android Studio Logcat and Xcode Console to pull crash/error traces", "Attach relevant log snippets, OS version, build number, and network state to bugs"],
    nextLevel: ["Inspect ANRs, memory pressure, and background kill events"],
    practice: ["Capture and filter adb logcat output for your test app's package name"]
  },
  juju: {
    summary: "Canonical's orchestration engine for deploying and managing software charms across clouds and OpenStack.",
    mustKnow: ["Read basic juju status, logs, relations, and config states", "Identify blocked/waiting units before running functional test suites"],
    nextLevel: ["Automate charm health verification inside CI test environments"],
    practice: ["Outline the checks to verify a deployed model is active and idle before testing"]
  },
  keyword_data_driven: {
    summary: "Structuring reusable test flows separated from external test datasets (CSV/JSON/Excel/fixtures).",
    mustKnow: ["Separate test logic from input/expected data matrices cleanly", "Use descriptive case names so failed parameterized rows are easy to diagnose"],
    nextLevel: ["Avoid overly abstract keyword layers that hide what tests actually verify"],
    practice: ["Refactor 4 repetitive tests into one clean data-driven test table"]
  },
  mpls_routing: {
    summary: "Service-provider routing and tunneling protocols (MPLS, BGP, OSPF, IS-IS) tested in telecom/networking QA.",
    mustKnow: ["Verify neighbor adjacencies, route propagation, prefix filtering, and label switching paths", "Test failover convergence and route-flap stability"],
    nextLevel: ["Automate topology checks and capture control-plane logs cleanly"],
    practice: ["List verification steps after simulating a primary link failure"]
  },
  multi_tenant_saas: {
    summary: "Validating strict data isolation, permissions, quotas, and customization across shared SaaS tenants.",
    mustKnow: ["Test cross-tenant access attempts via UI URLs, API IDs, search, exports, and webhooks", "Check per-tenant feature flags, billing limits, and branding overrides"],
    nextLevel: ["Add automated cross-tenant negative security tests to every PR suite"],
    practice: ["Write 5 negative API tests ensuring Tenant A tokens cannot read or mutate Tenant B IDs"]
  },
  murex: {
    summary: "Enterprise capital-markets trading, risk, and treasury platform (MX.3) used in banking QA.",
    mustKnow: ["Understand trade lifecycle states, downstream accounting/settlement feeds, and EOD batches", "Reconcile pricing/risk outputs cleanly across environments"],
    nextLevel: ["Test release upgrades and regression diffs across trade portfolios"],
    practice: ["Outline smoke checks for a trade booking -> validation -> downstream export flow"]
  },
  netconf_yang: {
    summary: "Model-driven network configuration and telemetry APIs (NETCONF, YANG models, gNMI) for automation.",
    mustKnow: ["Validate payloads against YANG schemas and verify running vs. candidate config diffs", "Check error handling for invalid configs and rollback behavior"],
    nextLevel: ["Automate streaming telemetry assertions using gNMI subscriptions"],
    practice: ["List positive and negative config-push checks for a YANG interface model"]
  },
  ai_nondeterminism: {
    summary: "Designing reliable tests for probabilistic AI/LLM features whose exact wording changes across runs.",
    mustKnow: ["Assert semantic invariants, JSON schema, citations, and policy bounds — not exact strings", "Measure pass rates across repeated runs (e.g., 3–5 trials) to detect regressions"],
    nextLevel: ["Separate deterministic pipeline tests (mocked LLM) from live eval runs"],
    practice: ["Replace a brittle exact-match LLM assertion with 3 reliable rubric/schema checks"]
  },
  openstack: {
    summary: "Open-source private cloud platform providing compute (Nova), networking (Neutron), and storage (Cinder/Swift).",
    mustKnow: ["Recognize core services and verify VM/network/volume lifecycle flows via CLI/dashboard", "Inspect service logs and quotas when provisioning fails"],
    nextLevel: ["Automate smoke checks covering instance launch, floating IP, and cleanup"],
    practice: ["List the steps to verify a newly provisioned VM can reach an external endpoint"]
  },
  oracle: {
    summary: "Enterprise relational database used widely in banking, telecom, ERP, and regulated backends.",
    mustKnow: ["Write Oracle SQL (JOINs, GROUP BY, ROWNUM/FETCH FIRST, NVL, date formats)", "Verify constraints, PL/SQL side effects, and transactional consistency"],
    nextLevel: ["Read basic execution plans to flag full-table scans on large batch queries"],
    practice: ["Write a query using NVL and FETCH FIRST to inspect the latest 10 failed records"]
  },
  product_quality: {
    summary: "Holistic view of user value spanning functionality, UX clarity, reliability, performance, and accessibility.",
    mustKnow: ["Advocate for the end user during planning, not only after code is written", "Catch confusing flows and paper-cut friction alongside functional bugs"],
    nextLevel: ["Combine telemetry, support feedback, and QA findings into roadmap priorities"],
    practice: ["Review one feature from a first-time user perspective and note 3 polish wins"]
  },
  ai_prompting: {
    summary: "Crafting clear, structured prompts and systematically verifying AI outputs for accuracy and completeness.",
    mustKnow: ["Provide role, goal, constraints, examples, and expected output format", "Fact-check outputs, test edge cases, and watch for hallucinations or fabricated APIs"],
    nextLevel: ["Version-control reusable prompt templates and evaluate them on fixed test cases"],
    practice: ["Iterate a weak prompt into a structured one with output schema and verify 3 test inputs"]
  },
  test_observability: {
    summary: "Making automated suites debuggable via traces, logs, metrics, flake tracking, and failure dashboards.",
    mustKnow: ["Attach screenshots, video, console/network logs, and trace links to every CI failure", "Track pass rate, runtime, and top flaky specs over time"],
    nextLevel: ["Correlate E2E test run IDs directly with backend distributed traces"],
    practice: ["Add structured failure artifacts and run-time metrics to your main test suite"]
  },
  react_spa: {
    summary: "Component-based single-page apps requiring smart async waiting, route handling, and state verification.",
    mustKnow: ["Understand client-side routing, async data fetches, loading skeletons, and error boundaries", "Use accessible semantic locators instead of generated CSS class hashes"],
    nextLevel: ["Debug stale state, hydration mismatches, and failed API calls via DevTools/React DevTools"],
    practice: ["Verify a React flow across hard refresh, deep link, back button, and mocked API error"]
  },
  salesforce_development: {
    summary: "Reading and verifying custom Salesforce Apex code, Lightning Web Components (LWC), and Flows.",
    mustKnow: ["Understand Apex triggers/unit test coverage requirements, SOQL basics, and governor limits", "Inspect LWC behavior and declarative Flow decision branches"],
    nextLevel: ["Spot bulkification bugs (queries/DML inside loops) during code reviews"],
    practice: ["Check a trigger scenario with 200 bulk records instead of only 1 record"]
  },
  omni_studio: {
    summary: "Salesforce OmniStudio tools (OmniScripts, FlexCards, DataRaptors, Integration Procedures) for guided flows.",
    mustKnow: ["Verify step navigation, conditional visibility, DataRaptor mappings, and validation messages", "Test preview vs. deployed portal behavior across user profiles"],
    nextLevel: ["Validate Integration Procedure JSON payloads and error paths cleanly"],
    practice: ["Map test cases for a multi-step OmniScript covering Save/Resume and validation errors"]
  },
  six_sigma: {
    summary: "Process-improvement methodology (DMAIC, Lean) focused on reducing defects, waste, and variation.",
    mustKnow: ["Understand DMAIC (Define, Measure, Analyze, Improve, Control) and waste reduction", "Use data to verify whether a process fix actually lowered defect rates"],
    nextLevel: ["Apply Pareto charts/5-Whys to focus QA effort on the vital few defect sources"],
    practice: ["Group your last 20 bugs by category to spot the top 2 root causes"]
  },
  snowflake: {
    summary: "Cloud data platform for SQL analytics, data sharing, warehouses, and automated pipeline testing.",
    mustKnow: ["Write Snowflake SQL, check table row counts, freshness, schemas, and Variant JSON fields", "Verify warehouse sizes/filters so QA queries stay fast and cost-aware"],
    nextLevel: ["Reconcile transformed Snowflake views against source ingestion tables"],
    practice: ["Query a JSON VARIANT column and check for nulls/unexpected keys"]
  },
  test_estimation: {
    summary: "Providing realistic, risk-aware time estimates covering design, execution, automation, triage, and retesting.",
    mustKnow: ["Factor in environment setup, test data, bug verification, and unknowns/buffer", "Communicate assumptions clearly and revise estimates when scope shifts"],
    nextLevel: ["Use historical velocity and risk complexity rather than optimistic gut feel"],
    practice: ["Break a feature test estimate into setup, execution, bug buffer, and automation"]
  },
  twilio: {
    summary: "Cloud communications APIs for SMS, voice, verification codes (OTP), and webhook delivery callbacks.",
    mustKnow: ["Use Twilio test credentials/magic numbers instead of spamming real phones in CI", "Test delivery failure codes, invalid numbers, rate limits, and webhook status callbacks"],
    nextLevel: ["Verify OTP expiration, resend throttling, and international formatting (E.164)"],
    practice: ["Design 5 negative test cases for an SMS OTP verification flow"]
  },
  uft_one: {
    summary: "OpenText UFT One (formerly QTP) enterprise automation tool for legacy desktop, SAP, and web apps.",
    mustKnow: ["Understand Object Repository, Actions, DataTables, and VBScript test steps", "Recognize trade-offs compared to modern open-source Playwright/Selenium stacks"],
    nextLevel: ["Maintain modular reusable libraries and clean recovery scenarios"],
    practice: ["Document how to decouple object identification from test data in a legacy suite"]
  },
  visual_design_review: {
    summary: "Checking implemented UI closely against design mockups for alignment, typography, contrast, and states.",
    mustKnow: ["Compare spacing, font weights, colors, icons, hover/focus/disabled states, and mobile layout", "Bundle related minor visual tweaks clearly instead of filing noisy duplicates"],
    nextLevel: ["Spot design-system inconsistencies and accessibility contrast issues early"],
    practice: ["Compare one built screen against its mockup and log 3 clear side-by-side diffs"]
  },
  ukrainian_or_russian: {
    summary: "Bilingual Ukrainian/Russian capability for localized products, user support, or team communication.",
    mustKnow: ["Verify Cyrillic rendering, localization completeness, pluralization, and mixed-language edge cases", "Communicate clearly and maintain consistent product terminology"],
    nextLevel: ["Catch untranslated fallback strings and locale date/currency mistakes"],
    practice: ["Review a localized screen for missing translations and string overflow"]
  },
  utilities_domain: {
    summary: "Energy, water, and utility software covering metering, billing cycles, tariffs, outages, and compliance.",
    mustKnow: ["Verify meter reading validation, estimated vs. actual billing, tariff changes, and proration", "Check alert flows and historical usage reporting accuracy"],
    nextLevel: ["Test DST/timezone transitions and bulk billing-run edge cases"],
    practice: ["Write boundary test cases for a tiered tariff billing calculation"]
  },
  vbscript: {
    summary: "Legacy scripting language mainly encountered in UFT One / QTP suites and Windows admin automation.",
    mustKnow: ["Read variables, loops, conditionals, functions, error handling (On Error), and file/COM ops", "Maintain or safely translate legacy scripts when migrating to modern frameworks"],
    nextLevel: ["Isolate business logic clearly when planning UFT-to-Playwright/Python migrations"],
    practice: ["Read a legacy VBScript function and rewrite its logic cleanly as Python or JS"]
  },
  warehouse_systems: {
    summary: "Warehouse, transport, and order management platforms (WMS/TMS/OMS) running inventory and fulfillment flows.",
    mustKnow: ["Verify stock allocation, picking/packing, partial shipments, returns, and carrier labels", "Check synchronization across inventory counts, orders, and tracking webhooks"],
    nextLevel: ["Test barcode/scanner edge cases, concurrent allocations, and batch manifest jobs"],
    practice: ["Trace a partial-shipment + return flow and verify inventory counts at each step"]
  },
  zendesk: {
    summary: "Customer support CRM handling tickets, macros, SLA rules, triggers, automations, and API integrations.",
    mustKnow: ["Verify ticket routing, status transitions, SLA timers, macros, and role permissions", "Check email/webhook integrations and customer-facing vs. internal note visibility"],
    nextLevel: ["Test automated trigger ordering to prevent conflicting updates or loops"],
    practice: ["Verify a support escalation trigger fires without exposing internal notes to the customer"]
  }
};
