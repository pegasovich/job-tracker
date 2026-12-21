const assert = require("node:assert/strict");
const test = require("node:test");

const {
  isExcludedPersonalField,
  extractQuestionContext,
  classifyFieldType,
  extractJobDetails,
  writeToField,
  formatLocationCity,
  isLocationCityCombobox,
  getStandardSelectMatchKeywords,
  findBestOptionMatch
} = require("../content.js");

test("isExcludedPersonalField avoids false positives on screening questions while blocking personal fields", () => {
  assert.equal(
    isExcludedPersonalField("Please tell us about your experience designing AWS infrastructure.", { name: "question_1", id: "question_1" }),
    false
  );
  assert.equal(
    isExcludedPersonalField("How do you address production incident response and log file triage?", { name: "question_2", id: "question_2" }),
    false
  );
  assert.equal(
    isExcludedPersonalField("Describe your open source and cURL API testing experience.", { name: "question_3", id: "question_3" }),
    false
  );

  assert.equal(isExcludedPersonalField("LinkedIn Profile", { name: "linkedin", id: "linkedin" }), true);
  assert.equal(isExcludedPersonalField("Phone", { name: "phone", id: "phone" }), true);
  assert.equal(isExcludedPersonalField("Address", { name: "address", id: "address" }), true);

  assert.equal(
    classifyFieldType("Links to your work", { tagName: "TEXTAREA", id: "answer_text_12", name: "answer_text_12", getAttribute: () => null }, "djinni.co"),
    "screening_question"
  );
});

test("extractQuestionContext does not leak multi-field wrapper labels or extension toolbars across fields", () => {
  const originalDocument = global.document;
  const originalCSS = global.CSS;

  const q1Label = { innerText: "Please describe AWS experience", closest: () => null };
  const q2Label = { innerText: "Which IaC tools and Terraform level?", closest: () => null };

  const toolbarNode = {
    classList: { contains: cls => cls === "job-ai-container" },
    getAttribute: () => null,
    innerText: "Перегенерировать ❓ old text",
    previousElementSibling: q2Label
  };

  const ta1 = {
    id: "q_1",
    name: "question_1",
    labels: [q1Label],
    previousElementSibling: null,
    parentElement: null,
    getAttribute: () => null
  };

  const multiFieldGroup = {
    matches: sel => sel.includes("[class*='field']"),
    querySelectorAll: sel => sel.includes("textarea") ? [ta1, { id: "q_2" }] : [q1Label, q2Label],
    parentElement: null
  };

  const ta2 = {
    id: "q_2",
    name: "question_2",
    labels: [],
    previousElementSibling: toolbarNode,
    parentElement: multiFieldGroup,
    getAttribute: () => null
  };

  global.CSS = { escape: v => v };
  global.document = {
    querySelector: () => null,
    getElementById: () => null
  };

  try {
    assert.equal(extractQuestionContext(ta1), "Please describe AWS experience");
    assert.equal(extractQuestionContext(ta2), "Which IaC tools and Terraform level?");
  } finally {
    global.document = originalDocument;
    global.CSS = originalCSS;
  }
});

test("writeToField uses native prototype setter and dispatches input/change/blur events", () => {
  const originalTextarea = global.HTMLTextAreaElement;
  const originalInputEvent = global.InputEvent;
  const originalEvent = global.Event;

  class FakeTextArea {}
  let nativeCalls = 0;
  Object.defineProperty(FakeTextArea.prototype, "value", {
    get() { return this._val || ""; },
    set(v) {
      nativeCalls += 1;
      this._val = String(v);
    },
    configurable: true
  });
  class FakeEvent {
    constructor(type) { this.type = type; }
  }

  global.HTMLTextAreaElement = FakeTextArea;
  global.InputEvent = FakeEvent;
  global.Event = FakeEvent;

  try {
    const events = [];
    const ta = Object.create(FakeTextArea.prototype);
    ta.tagName = "TEXTAREA";
    ta.scrollHeight = 180;
    ta.style = { setProperty() {} };
    ta.dispatchEvent = ev => events.push(ev.type);

    writeToField({ type: "textarea", inputEl: ta }, "Terraform level: basic exposure.");
    assert.equal(nativeCalls, 1);
    assert.equal(ta.value, "Terraform level: basic exposure.");
    assert.deepEqual(events, ["input", "change", "blur", "autosize:update"]);
  } finally {
    global.HTMLTextAreaElement = originalTextarea;
    global.InputEvent = originalInputEvent;
    global.Event = originalEvent;
  }
});

test("extractJobDetails reads Greenhouse page metadata cleanly without leaking form text", () => {
  const originalDocument = global.document;
  const originalWindow = global.window;

  const descriptionNode = {
    innerText: "Build AWS and Terraform infrastructure. Full description text exceeding eighty characters for reliable extraction."
  };

  global.window = {
    location: { hostname: "job-boards.greenhouse.io", pathname: "/hoopsecurity/jobs/4182095009" }
  };
  global.document = {
    title: "Job Application for Senior DevOps Engineer at Hoop Security | Greenhouse",
    querySelector: sel => {
      if (sel.includes("h1")) return { innerText: "Senior DevOps Engineer" };
      if (sel.includes(".job__description")) return descriptionNode;
      return null;
    },
    querySelectorAll: () => []
  };

  try {
    const details = extractJobDetails();
    assert.equal(details.title, "Senior DevOps Engineer");
    assert.equal(details.company, "Hoop Security");
    assert.match(details.description, /Build AWS and Terraform infrastructure/);
  } finally {
    global.document = originalDocument;
    global.window = originalWindow;
  }
});

test("formatLocationCity and isLocationCityCombobox normalize Cahersiveen, Ireland", () => {
  assert.equal(formatLocationCity("Cahersiveen, Co. Kerry, Ireland", "Ireland"), "Cahersiveen, Ireland");
  assert.equal(formatLocationCity("", "Ireland"), "Cahersiveen, Ireland");
  assert.equal(isLocationCityCombobox("location (city)", "candidate-location"), true);
  assert.equal(isLocationCityCombobox("current city", "city"), false);
});

test("getStandardSelectMatchKeywords and findBestOptionMatch map Greenhouse/Canonical fields accurately", () => {
  const cases = [
    {
      q: "country",
      id: "country",
      options: ["Vietnam +84", "United Kingdom +44", "Ireland +353"],
      expected: "Ireland +353"
    },
    {
      q: "please confirm that you have read and agree to canonical's recruitment privacy notice and privacy policy.",
      id: "question_1",
      options: ["Decline", "Acknowledge/Confirm"],
      expected: "Acknowledge/Confirm"
    },
    {
      q: "which gender do you identify as?",
      id: "question_2",
      options: ["Female", "Male", "Prefer not to say"],
      expected: "Male"
    },
    {
      q: "please indicate your nationality:",
      id: "question_3",
      options: ["Irish", "Ukrainian", "British"],
      expected: "Ukrainian"
    },
    {
      q: "please indicate your race or ethnicity:",
      id: "question_4",
      options: ["White", "White / European", "Asian"],
      expected: "White / European"
    },
    {
      q: "are you hispanic/latino?",
      id: "hispanic_ethnicity",
      options: ["Yes", "No", "Decline To Self Identify"],
      expected: "No"
    },
    {
      q: "please identify your race",
      id: "race",
      options: ["Asian", "White", "Black or African American"],
      expected: "White"
    },
    {
      q: "veteran status",
      id: "veteran_status",
      options: ["I identify as one or more of the classifications of a protected veteran", "I am not a protected veteran", "I don't wish to answer"],
      expected: "I am not a protected veteran"
    },
    {
      q: "disability status",
      id: "disability_status",
      options: [
        "Yes, I have a disability, or have had one in the past",
        "No, I do not have a disability and have not had one in the past",
        "I do not want to answer"
      ],
      expected: "No, I do not have a disability and have not had one in the past"
    }
  ];

  for (const tc of cases) {
    const keywords = getStandardSelectMatchKeywords(tc.q, tc.id, "Ireland");
    assert.ok(keywords, `expected keywords for "${tc.q}"`);
    const match = findBestOptionMatch(tc.options, keywords, opt => opt);
    assert.equal(match, tc.expected, `mismatch for "${tc.q}"`);
  }
});
