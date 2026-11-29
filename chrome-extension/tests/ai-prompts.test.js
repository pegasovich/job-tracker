const test = require("node:test");
const assert = require("node:assert/strict");

const {
  DEFAULT_RESUME_PROFILE,
  getAvailableModels,
  callGeminiApi,
  handleAnswerScreeningQuestion,
  detectTextLanguage,
  buildCoverLetterPrompt,
  buildScreeningQuestionPrompt,
  asksForPersonalAutomationDetails,
  asksAboutTestingTools,
  isPortfolioLinksQuestion,
  extractCandidateLinks,
  buildPortfolioLinksAnswer,
  stripCodeFences,
  cleanCoverLetterResponse
} = require("../background.js");

test("detectTextLanguage identifies English, Ukrainian, and Russian accurately", () => {
  assert.equal(
    detectTextLanguage("General QA Engineer\nRequirements: 4+ years in QA, Playwright + TypeScript, Postman, SQL."),
    "en"
  );
  assert.equal(
    detectTextLanguage("Шукаємо досвідченого QA Automation інженера для тестування веб-додатків та API."),
    "uk"
  );
  assert.equal(
    detectTextLanguage("Ищем опытного QA Automation инженера для тестирования веб-приложений и API."),
    "ru"
  );
});

test("buildCoverLetterPrompt enforces English for English vacancies in auto mode", () => {
  const prompt = buildCoverLetterPrompt({
    vacancyTitle: "General QA Engineer (Web3 / Blockchain)",
    company: "Devico",
    vacancyText: "Requirements: 4+ years of professional experience in QA; Playwright + TypeScript; API testing (Postman, Swagger); SQL.",
    userProfile: DEFAULT_RESUME_PROFILE,
    language: "auto",
    tone: "concise"
  });

  assert.match(prompt, /STRICTLY in English/i);
  assert.match(prompt, /Devico/);
  assert.match(prompt, /Playwright \+ TypeScript/);
  assert.match(prompt, /Barclays Capital/);
  assert.match(prompt, /Quest Software/);
});

test("buildCoverLetterPrompt enforces Ukrainian for Ukrainian vacancies in auto mode", () => {
  const prompt = buildCoverLetterPrompt({
    vacancyTitle: "QA Automation Engineer",
    company: "ExampleTech",
    vacancyText: "Потрібен досвідчений тестувальник для автоматизації тестування на Python та Playwright, робота з REST API і SQL.",
    userProfile: DEFAULT_RESUME_PROFILE,
    language: "auto",
    tone: "concise"
  });

  assert.match(prompt, /STRICTLY in Ukrainian/i);
});

test("buildScreeningQuestionPrompt includes open job posting and matches question language", () => {
  const prompt = buildScreeningQuestionPrompt({
    questionText: "Describe your experience with Playwright and API testing.",
    vacancyTitle: "Senior QA Engineer",
    company: "Devico",
    vacancyText: "We use Playwright, Postman, Swagger, and PostgreSQL for Web3 compliance workflows.",
    userProfile: DEFAULT_RESUME_PROFILE,
    language: "auto"
  });

  assert.match(prompt, /STRICTLY in English/i);
  assert.match(prompt, /Web3 compliance workflows/);
  assert.match(prompt, /Oleg Kryvokobylskyi/);
});

test("automation experience questions require concrete project, stack, and test coverage", () => {
  const question = "Which automated tests have you personally written on a real project? Framework, language and what they covered.";
  assert.equal(asksForPersonalAutomationDetails(question), true);

  const prompt = buildScreeningQuestionPrompt({
    questionText: question,
    vacancyTitle: "Quality Assurance Engineer",
    company: "Cikumas",
    vacancyText: "Playwright, TypeScript or Python; use of AI agents in daily QA.",
    userProfile: DEFAULT_RESUME_PROFILE,
    language: "auto"
  });

  assert.match(prompt, /2–3 concrete examples from the candidate profile/);
  assert.match(prompt, /framework and language, and the actual test scope/);
  assert.match(prompt, /Do not give a vague answer/);
});

test("testing tool questions require a grounded workflow and a complete explanation", () => {
  const question = "What have you built or set up yourself to make your testing easier: a script, a small tool, a bot, a vibe-coded app, an AI workflow? What does it do and why did you make it?";
  assert.equal(asksAboutTestingTools(question), true);

  const prompt = buildScreeningQuestionPrompt({
    questionText: question,
    vacancyTitle: "Quality Assurance Engineer",
    company: "Cikumas",
    vacancyText: "Daily use of AI agents in QA.",
    userProfile: DEFAULT_RESUME_PROFILE,
    language: "auto"
  });

  assert.match(prompt, /Use only scripts, tools, or workflows actually described/);
  assert.match(prompt, /do not invent a standalone app, bot, implementation/);
  assert.match(prompt, /complete, finished sentences/);
});

test("portfolio link answers use only profile links and resolve the saved GitHub handle", () => {
  assert.equal(isPortfolioLinksQuestion("Links to your work: a repo with your autotests."), true);
  assert.deepEqual(extractCandidateLinks(DEFAULT_RESUME_PROFILE), [
    "https://github.com/pegasovich",
    "https://github.com/pegasovich/job-tracker"
  ]);

  const answer = buildPortfolioLinksAnswer(DEFAULT_RESUME_PROFILE);
  assert.match(answer, /GitHub profile: https:\/\/github\.com\/pegasovich\b/);
  assert.match(answer, /QA automation project: https:\/\/github\.com\/pegasovich\/job-tracker\b/);
  assert.match(answer, /Gemini-powered Chrome extension/);
  assert.match(answer, /AI-assisted QA:.*LLMs.*log triage\/RCA/s);
  assert.doesNotMatch(answer, /username|playwright-python-framework|csharp-specflow-automation/i);
  assert.deepEqual(extractCandidateLinks("GitHub: pegasovich"), ["https://github.com/pegasovich"]);
  assert.equal(buildPortfolioLinksAnswer("QA Engineer with Python and Playwright experience"), "");
});

test("link questions return the saved GitHub links without calling Gemini", async () => {
  const originalChrome = global.chrome;
  let userProfile = "QA Engineer with Python and Playwright experience";
  let candidateOtherContactDetails = "LinkedIn: https://www.linkedin.com/in/oleg-kryvokobylskyi/\nGitHub: https://github.com/pegasovich";
  global.chrome = {
    storage: {
      sync: {
        get: async () => ({ userProfile, candidateOtherContactDetails })
      }
    }
  };

  try {
    const result = await handleAnswerScreeningQuestion({
      questionText: "Links to your work: a repo with your autotests, a pet project, your AI setup."
    });

    assert.equal(result.success, true);
    assert.equal(result.modelUsed, "Saved profile");
    assert.match(result.text, /https:\/\/github\.com\/pegasovich\b/);
    assert.match(result.text, /https:\/\/github\.com\/pegasovich\/job-tracker\b/);
    assert.match(result.text, /Gemini-powered Chrome extension/);
    assert.match(result.text, /AI-assisted QA/);
    assert.doesNotMatch(result.text, /linkedin\.com/);
    assert.doesNotMatch(result.text, /username|playwright-python-framework|csharp-specflow-automation/i);

    userProfile = "QA Engineer with Python and Playwright experience";
    candidateOtherContactDetails = "";
    const missingLinks = await handleAnswerScreeningQuestion({
      questionText: "Links to your work: a repo with your autotests."
    });
    assert.equal(missingLinks.success, false);
    assert.match(missingLinks.error, /Добавьте GitHub или портфолио/);
  } finally {
    if (originalChrome === undefined) delete global.chrome;
    else global.chrome = originalChrome;
  }
});

test("cleanCoverLetterResponse strips markdown fences and draft headings", () => {
  assert.equal(cleanCoverLetterResponse("```text\nFinal Answer:\nHello world\n```"), "Hello world");
});

test("stripCodeFences removes outer markdown fences without altering prose", () => {
  assert.equal(stripCodeFences("```markdown\nI automated API tests with PyTest.\n```"), "I automated API tests with PyTest.");
  assert.equal(stripCodeFences("Final choice: Python and Playwright."), "Final choice: Python and Playwright.");
});

test("Gemini API requests pass API key via x-goog-api-key header instead of URL query", async () => {
  const calls = [];
  const originalFetch = global.fetch;
  global.fetch = async (url, options = {}) => {
    calls.push({ url: String(url), options });
    if (String(url).includes(":generateContent")) {
      return {
        ok: true,
        json: async () => ({
          candidates: [{ content: { parts: [{ text: "Ready answer" }] } }]
        })
      };
    }
    return {
      ok: true,
      json: async () => ({
        models: [{ name: "models/gemini-2.0-flash", supportedGenerationMethods: ["generateContent"] }]
      })
    };
  };

  try {
    const models = await getAvailableModels("secret-test-key-12345");
    assert.deepEqual(models, ["gemini-2.0-flash"]);

    const reply = await callGeminiApi("secret-test-key-12345", "gemini-2.0-flash", "Hello");
    assert.equal(reply.text, "Ready answer");

    assert.equal(calls.length, 2);
    for (const call of calls) {
      assert.equal(call.url.includes("secret-test-key-12345"), false);
      assert.equal(call.url.includes("?key="), false);
      assert.equal(call.options.headers["x-goog-api-key"], "secret-test-key-12345");
    }
  } finally {
    global.fetch = originalFetch;
  }
});
