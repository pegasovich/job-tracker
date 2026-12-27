const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");

const {
  DEFAULT_RESUME_PROFILE,
  FORBIDDEN_AI_PHRASES,
  buildStyleRulesSection,
  getAvailableModels,
  getThinkingConfigForModel,
  callGeminiApi,
  handleGenerateCoverLetter,
  handleAnswerScreeningQuestion,
  detectTextLanguage,
  buildCoverLetterPrompt,
  buildScreeningQuestionPrompt,
  asksForPersonalAutomationDetails,
  asksAboutTestingTools,
  asksAboutEducation,
  isPortfolioLinksQuestion,
  extractCandidateLinks,
  buildPortfolioLinksAnswer,
  stripCodeFences,
  cleanCoverLetterResponse,
  looksTruncatedAnswer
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
  assert.equal(isPortfolioLinksQuestion("How do you link test cases to defects in Jira?"), false);
  assert.deepEqual(extractCandidateLinks(DEFAULT_RESUME_PROFILE), [
    "https://github.com/pegasovich",
    "https://github.com/pegasovich/job-tracker"
  ]);

  const answer = buildPortfolioLinksAnswer(DEFAULT_RESUME_PROFILE);
  assert.match(answer, /GitHub profile: https:\/\/github\.com\/pegasovich\b/);
  assert.match(answer, /QA automation project: https:\/\/github\.com\/pegasovich\/job-tracker\b/);
  assert.match(answer, /Gemini-powered Chrome extension/);
  assert.match(answer, /AI-assisted QA:.*Claude Code.*review the code/s);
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

test("screening prompt enforces direct question answering, anti-hallucination, and regeneration variation", () => {
  const prompt = buildScreeningQuestionPrompt({
    questionText: "Which infrastructure-as-code tools and CI/CD platforms have you used? Please include your level of experience with Terraform.",
    vacancyTitle: "Senior DevOps Engineer",
    company: "Hoop Security",
    vacancyText: "We run AWS, Terraform, Kubernetes, Docker, and GitHub Actions.",
    userProfile: DEFAULT_RESUME_PROFILE,
    language: "auto"
  });

  assert.equal(asksAboutEducation("Which infrastructure-as-code tools and CI/CD platforms have you used?"), false);
  assert.equal(asksAboutEducation("What was your Bachelor's degree GPA?"), true);
  assert.match(prompt, /QUESTION WRITTEN ABOVE THIS FIELD/);
  assert.match(prompt, /NEVER begin with a generic career-timeline opener/);
  assert.match(prompt, /NEVER copy tools or skills mentioned in <job> or <question>/);
  assert.doesNotMatch(prompt, /ADDITIONAL CANDIDATE EDUCATION FACTS/);

  const regenPrompt = buildScreeningQuestionPrompt({
    questionText: "Please briefly describe your hands-on experience designing and operating AWS cloud infrastructure.",
    vacancyTitle: "Senior DevOps Engineer",
    company: "Hoop Security",
    vacancyText: "AWS cloud infrastructure",
    userProfile: DEFAULT_RESUME_PROFILE,
    language: "auto",
    regenerate: true,
    previousAnswer: "Over my 10+ years in QA, I worked on cloud-hosted infrastructure."
  });

  assert.match(regenPrompt, /REGENERATION REQUEST/);
  assert.match(regenPrompt, /<previous_draft>/);
  assert.match(regenPrompt, /Over my 10\+ years in QA/);
});

test("getAvailableModels filters non-text models and prioritizes modern flash models", async () => {
  const originalFetch = global.fetch;
  global.fetch = async () => ({
    ok: true,
    json: async () => ({
      models: [
        { name: "models/gemini-2.0-flash-exp-image-generation", supportedGenerationMethods: ["generateContent"] },
        { name: "models/gemini-2.5-flash-preview-tts", supportedGenerationMethods: ["generateContent"] },
        { name: "models/gemma-3-27b-it", supportedGenerationMethods: ["generateContent"] },
        { name: "models/gemini-flash-latest", supportedGenerationMethods: ["generateContent"] },
        { name: "models/gemini-2.0-flash", supportedGenerationMethods: ["generateContent"] },
        { name: "models/gemini-2.5-flash", supportedGenerationMethods: ["generateContent"] }
      ]
    })
  });

  try {
    const models = await getAvailableModels("models-filter-key-99999");
    assert.deepEqual(models, ["gemini-2.5-flash", "gemini-2.0-flash", "gemini-flash-latest"]);
    assert.deepEqual(getThinkingConfigForModel("gemini-2.5-flash"), { thinkingBudget: 0 });
    assert.deepEqual(getThinkingConfigForModel("gemini-3-flash-preview"), { thinkingLevel: "minimal" });
    assert.equal(getThinkingConfigForModel("gemini-flash-latest"), null);
    assert.equal(getThinkingConfigForModel("gemini-2.0-flash"), null);
  } finally {
    global.fetch = originalFetch;
  }
});

test("callGeminiApi uses generous output budget, higher regen temperature, and falls back on MAX_TOKENS", async () => {
  const originalFetch = global.fetch;
  const originalChrome = global.chrome;
  const requests = [];

  global.chrome = {
    storage: {
      sync: {
        get: async () => ({
          geminiApiKey: "fallback-test-key-12345",
          userProfile: DEFAULT_RESUME_PROFILE,
          geminiModel: "gemini-flash-latest"
        })
      }
    }
  };

  global.fetch = async (url, options = {}) => {
    const target = String(url);
    if (target.includes("/models?")) {
      return { ok: true, json: async () => ({ models: [] }) };
    }
    if (target.endsWith("/models")) {
      return {
        ok: true,
        json: async () => ({
          models: [
            { name: "models/gemini-flash-latest", supportedGenerationMethods: ["generateContent"] },
            { name: "models/gemini-2.5-flash", supportedGenerationMethods: ["generateContent"] }
          ]
        })
      };
    }

    const body = JSON.parse(options.body);
    requests.push({ url: target, body });

    if (target.includes("gemini-flash-latest")) {
      return {
        ok: true,
        json: async () => ({
          candidates: [
            {
              finishReason: "MAX_TOKENS",
              content: { parts: [{ text: "Throughout my career across enterprise environments," }] }
            }
          ]
        })
      };
    }

    return {
      ok: true,
      json: async () => ({
        candidates: [
          {
            finishReason: "STOP",
            content: { parts: [{ text: "I do not have direct production Terraform experience; my CI/CD work uses GitHub Actions and Azure DevOps." }] }
          }
        ]
      })
    };
  };

  try {
    const result = await handleAnswerScreeningQuestion({
      questionText: "Which infrastructure-as-code tools and CI/CD platforms have you used? Please include your level of experience with Terraform.",
      vacancyTitle: "DevOps Engineer",
      company: "Hoop Security",
      vacancyText: "Terraform and AWS",
      regenerate: true,
      previousAnswer: "Old draft"
    });

    assert.equal(result.success, true);
    assert.equal(result.modelUsed, "gemini-2.5-flash");
    assert.match(result.text, /GitHub Actions and Azure DevOps/);
    assert.equal(requests.length, 2);
    assert.equal(requests[0].body.generationConfig.maxOutputTokens, 4096);
    assert.equal(requests[0].body.generationConfig.temperature, 0.85);
    assert.equal(requests[0].body.generationConfig.thinkingConfig, undefined);
    assert.deepEqual(requests[1].body.generationConfig.thinkingConfig, { thinkingBudget: 0 });
  } finally {
    global.fetch = originalFetch;
    if (originalChrome === undefined) delete global.chrome;
    else global.chrome = originalChrome;
  }
});

test("callGeminiApi retries without thinkingConfig on HTTP 400 and handleGenerateCoverLetter supports regeneration", async () => {
  const originalFetch = global.fetch;
  const originalChrome = global.chrome;
  const bodies = [];

  global.chrome = {
    storage: {
      sync: {
        get: async () => ({
          geminiApiKey: "retry-thinking-key-12345",
          userProfile: DEFAULT_RESUME_PROFILE,
          geminiModel: "gemini-2.5-flash"
        })
      }
    }
  };

  global.fetch = async (url, options = {}) => {
    if (String(url).endsWith("/models")) {
      return {
        ok: true,
        json: async () => ({
          models: [{ name: "models/gemini-2.5-flash", supportedGenerationMethods: ["generateContent"] }]
        })
      };
    }

    const body = JSON.parse(options.body);
    bodies.push(body);
    if (body.generationConfig.thinkingConfig) {
      return {
        ok: false,
        status: 400,
        statusText: "Bad Request",
        json: async () => ({ error: { message: "Unknown name \"thinkingConfig\" at 'generation_config'" } })
      };
    }

    return {
      ok: true,
      json: async () => ({
        candidates: [{ finishReason: "STOP", content: { parts: [{ text: "Fresh cover letter variation." }] } }]
      })
    };
  };

  try {
    const result = await handleGenerateCoverLetter({
      vacancyTitle: "QA Automation Engineer",
      company: "Hoop Security",
      vacancyText: "Python, PyTest, CI/CD",
      regenerate: true,
      previousAnswer: "Previous cover letter draft"
    });

    assert.equal(result.success, true);
    assert.equal(result.text, "Fresh cover letter variation.");
    assert.equal(bodies.length, 2);
    assert.deepEqual(bodies[0].generationConfig.thinkingConfig, { thinkingBudget: 0 });
    assert.equal(bodies[1].generationConfig.thinkingConfig, undefined);
    assert.equal(bodies[1].generationConfig.temperature, 0.85);
    assert.match(bodies[1].contents[0].parts[0].text, /<previous_draft>\s*Previous cover letter draft/);
  } finally {
    global.fetch = originalFetch;
    if (originalChrome === undefined) delete global.chrome;
    else global.chrome = originalChrome;
  }
});

test("looksTruncatedAnswer detects mid-sentence cutoffs and falls back to the next model even on STOP", async () => {
  assert.equal(
    looksTruncatedAnswer("My most intensive operational security experience took place in the FinTech / Investment Banking domain, where the assets at"),
    true
  );
  assert.equal(looksTruncatedAnswer("My experience spans FinTech platforms, including"), false);
  assert.equal(looksTruncatedAnswer("I have not led incident response against nation-state threat actors, though I verified trading systems at Barclays Capital."), false);
  assert.equal(looksTruncatedAnswer("GitHub profile: https://github.com/pegasovich"), false);

  const originalFetch = global.fetch;
  const originalChrome = global.chrome;

  global.chrome = {
    storage: {
      sync: {
        get: async () => ({
          geminiApiKey: "truncated-stop-key-12345",
          userProfile: DEFAULT_RESUME_PROFILE,
          geminiModel: "gemini-flash-latest"
        })
      }
    }
  };

  global.fetch = async url => {
    const target = String(url);
    if (target.endsWith("/models")) {
      return {
        ok: true,
        json: async () => ({
          models: [
            { name: "models/gemini-flash-latest", supportedGenerationMethods: ["generateContent"] },
            { name: "models/gemini-2.5-flash", supportedGenerationMethods: ["generateContent"] }
          ]
        })
      };
    }

    if (target.includes("gemini-flash-latest")) {
      return {
        ok: true,
        json: async () => ({
          candidates: [
            {
              finishReason: "STOP",
              content: {
                parts: [{
                  text: "My most intensive operational security experience took place in the FinTech / Investment Banking domain, where the assets at"
                }]
              }
            }
          ]
        })
      };
    }

    return {
      ok: true,
      json: async () => ({
        candidates: [
          {
            finishReason: "STOP",
            content: {
              parts: [{
                text: "I have not led dedicated cyber-security incident response against sophisticated threat actors. My closest high-stakes work was QA verification for Barclays Capital electronic trading platforms."
              }]
            }
          }
        ]
      })
    };
  };

  try {
    const result = await handleAnswerScreeningQuestion({
      questionText: "Please describe your most intensive cyber-security operational experience.",
      vacancyTitle: "Staff Security Engineer",
      company: "Canonical"
    });

    assert.equal(result.success, true);
    assert.equal(result.modelUsed, "gemini-2.5-flash");
    assert.match(result.text, /Barclays Capital electronic trading platforms\.$/);
  } finally {
    global.fetch = originalFetch;
    if (originalChrome === undefined) delete global.chrome;
    else global.chrome = originalChrome;
  }
});

test("buildStyleRulesSection always includes forbidden AI phrases and toggles Stop Slop and custom terms", () => {
  const defaultRules = buildStyleRulesSection();
  for (const phrase of FORBIDDEN_AI_PHRASES) {
    assert.ok(defaultRules.includes(`"${phrase}"`), `expected forbidden phrase: ${phrase}`);
  }
  assert.doesNotMatch(defaultRules, /STOP SLOP STYLE/);
  assert.doesNotMatch(defaultRules, /DO NOT USE these words\/phrases/);

  const customRules = buildStyleRulesSection({
    stopSlop: true,
    doNotUseTerms: "passionate, synergy, \n rockstar , "
  });
  assert.match(customRules, /STOP SLOP STYLE:.*active voice.*em dashes \(—\)/);
  assert.match(customRules, /DO NOT USE these words\/phrases: passionate, synergy, rockstar\./);
});

test("Stop Slop and do-not-use terms apply to both cover letter and screening prompts from storage", async () => {
  const directCoverPrompt = buildCoverLetterPrompt({
    vacancyTitle: "QA Automation Engineer",
    company: "Acme",
    vacancyText: "Python, PyTest, Playwright",
    userProfile: DEFAULT_RESUME_PROFILE,
    language: "auto",
    tone: "concise",
    stopSlop: true,
    doNotUseTerms: "passionate, synergy, "
  });
  assert.match(directCoverPrompt, /FORBIDDEN AI WORDS AND CLICHES/);
  assert.match(directCoverPrompt, /STOP SLOP STYLE/);
  assert.match(directCoverPrompt, /DO NOT USE these words\/phrases: passionate, synergy\./);

  const directScreeningPrompt = buildScreeningQuestionPrompt({
    questionText: "Describe your Playwright experience.",
    vacancyTitle: "QA Automation Engineer",
    company: "Acme",
    vacancyText: "Python, PyTest, Playwright",
    userProfile: DEFAULT_RESUME_PROFILE,
    language: "auto",
    stopSlop: true,
    doNotUseTerms: "passionate, synergy, "
  });
  assert.match(directScreeningPrompt, /FORBIDDEN AI WORDS AND CLICHES/);
  assert.match(directScreeningPrompt, /STOP SLOP STYLE/);
  assert.match(directScreeningPrompt, /DO NOT USE these words\/phrases: passionate, synergy\./);

  const originalFetch = global.fetch;
  const originalChrome = global.chrome;
  const capturedPrompts = [];

  global.chrome = {
    storage: {
      sync: {
        get: async () => ({
          geminiApiKey: "style-rules-test-key-12345",
          userProfile: DEFAULT_RESUME_PROFILE,
          geminiModel: "gemini-2.5-flash",
          stopSlop: true,
          doNotUseTerms: "passionate, synergy, "
        })
      }
    }
  };

  global.fetch = async (url, options = {}) => {
    if (String(url).endsWith("/models")) {
      return {
        ok: true,
        json: async () => ({
          models: [{ name: "models/gemini-2.5-flash", supportedGenerationMethods: ["generateContent"] }]
        })
      };
    }
    const body = JSON.parse(options.body);
    capturedPrompts.push(body.contents[0].parts[0].text);
    return {
      ok: true,
      json: async () => ({
        candidates: [{ finishReason: "STOP", content: { parts: [{ text: "Direct grounded answer." }] } }]
      })
    };
  };

  try {
    const coverRes = await handleGenerateCoverLetter({
      vacancyTitle: "QA Automation Engineer",
      company: "Acme",
      vacancyText: "Python, PyTest"
    });
    const screenRes = await handleAnswerScreeningQuestion({
      questionText: "Describe your PyTest experience.",
      vacancyTitle: "QA Automation Engineer",
      company: "Acme",
      vacancyText: "Python, PyTest"
    });

    assert.equal(coverRes.success, true);
    assert.equal(screenRes.success, true);
    assert.equal(capturedPrompts.length, 2);
    for (const prompt of capturedPrompts) {
      assert.match(prompt, /STOP SLOP STYLE/);
      assert.match(prompt, /DO NOT USE these words\/phrases: passionate, synergy\./);
    }
  } finally {
    global.fetch = originalFetch;
    if (originalChrome === undefined) delete global.chrome;
    else global.chrome = originalChrome;
  }
});

test("popup and background use the same default profile without unsupported claims", () => {
  const popupSource = fs.readFileSync(path.join(__dirname, "../popup.js"), "utf8");
  const popupProfile = popupSource.match(/const DEFAULT_PROFILE = `([^`]*)`;/)[1];
  assert.equal(popupProfile, DEFAULT_RESUME_PROFILE);

  const generatedAnswer = buildPortfolioLinksAnswer(DEFAULT_RESUME_PROFILE);
  for (const text of [DEFAULT_RESUME_PROFILE, generatedAnswer]) {
    assert.doesNotMatch(text, /self-healing|log triage|synthetic|EU Work Rights/i);
  }
  assert.match(DEFAULT_RESUME_PROFILE, /Playwright with Python is used in a personal project/);
  assert.doesNotMatch(DEFAULT_RESUME_PROFILE, /commercial stack:[^.]*Playwright/);
});
