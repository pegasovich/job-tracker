const test = require("node:test");
const assert = require("node:assert/strict");

const { parseQuestionBank } = require("../content.js");

test("parseQuestionBank parses valid Label :: Answer lines and preserves extra :: in answer", () => {
  const raw = [
    "  Work rights  ::  Stamp 4 / EU Work Rights, no sponsorship needed.  ",
    "Links :: GitHub::https://github.com/pegasovich",
    "",
    "line without delimiter",
    ":: missing label",
    "missing answer ::   ",
    "   ",
    "Notice :: Available after notice period."
  ].join("\n");

  const result = parseQuestionBank(raw);
  assert.deepEqual(result, [
    { label: "Work rights", answer: "Stamp 4 / EU Work Rights, no sponsorship needed." },
    { label: "Links", answer: "GitHub::https://github.com/pegasovich" },
    { label: "Notice", answer: "Available after notice period." }
  ]);
});

test("parseQuestionBank caps output at 20 entries and handles empty input", () => {
  assert.deepEqual(parseQuestionBank(""), []);
  assert.deepEqual(parseQuestionBank(null), []);

  const manyLines = Array.from({ length: 25 }, (_, i) => `Q${i + 1} :: Answer ${i + 1}`).join("\r\n");
  const result = parseQuestionBank(manyLines);
  assert.equal(result.length, 20);
  assert.deepEqual(result[0], { label: "Q1", answer: "Answer 1" });
  assert.deepEqual(result[19], { label: "Q20", answer: "Answer 20" });
});
