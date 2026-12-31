const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");

const script = fs.readFileSync(path.join(__dirname, "..", "gmail-auto-open.js"), "utf8");

function loadScript({ hash = "", rows = [], searchValue = "", mains = null, sessionMap = new Map() } = {}) {
  const hashListeners = [];
  const observers = [];
  const clearedTimers = [];

  const defaultRow = rows;
  const visibleMains = mains || [
    {
      getAttribute: () => null,
      closest: () => null,
      querySelectorAll: selector => (selector === "tr.zA" ? defaultRow : [])
    }
  ];

  class FakeMutationObserver {
    constructor(callback) {
      this.callback = callback;
      this.disconnected = false;
      observers.push(this);
    }
    observe() {}
    disconnect() {
      this.disconnected = true;
    }
  }

  class FakeMouseEvent {
    constructor(type, init) {
      this.type = type;
      this.init = init;
    }
  }

  const context = {
    module: { exports: {} },
    MutationObserver: FakeMutationObserver,
    MouseEvent: FakeMouseEvent,
    setTimeout: () => 42,
    clearTimeout: id => clearedTimers.push(id),
    document: {
      documentElement: {},
      querySelectorAll: selector => (selector === 'div[role="main"]' ? visibleMains : []),
      querySelector: () => (searchValue ? { value: searchValue } : null)
    },
    window: {
      location: { hash },
      sessionStorage: {
        getItem: key => (sessionMap.has(key) ? sessionMap.get(key) : null),
        setItem: (key, val) => sessionMap.set(key, val)
      },
      getComputedStyle: () => ({ display: "block", visibility: "visible" }),
      addEventListener: (event, fn) => {
        if (event === "hashchange") hashListeners.push(fn);
      }
    }
  };

  vm.runInNewContext(script, context, { filename: "gmail-auto-open.js" });

  return {
    exports: context.module.exports,
    observers,
    clearedTimers,
    sessionMap,
    setHash(nextHash) {
      context.window.location.hash = nextHash;
      hashListeners.forEach(fn => fn());
    },
    setRows(nextRows) {
      defaultRow.length = 0;
      defaultRow.push(...nextRows);
    }
  };
}

function makeRow() {
  const clicks = [];
  const target = {
    events: [],
    dispatchEvent(evt) {
      this.events.push(evt.type);
    },
    click() {
      clicks.push("target");
    }
  };
  return {
    clicks,
    target,
    getAttribute: () => null,
    closest: () => null,
    querySelector: selector => (selector === ".bog, .y6, td.xY" ? target : null)
  };
}

test("parseRfc822SearchHash extracts message id from encoded and plain hashes", () => {
  const { exports } = loadScript();
  assert.equal(
    exports.parseRfc822SearchHash("#search/rfc822msgid%3A20261228230323.64bccb338667f1e0%40careers.tufin.com"),
    "20261228230323.64bccb338667f1e0@careers.tufin.com"
  );
  assert.equal(
    exports.parseRfc822SearchHash("#search/rfc822msgid:%3Cabc%40example.com%3E"),
    "abc@example.com"
  );
  assert.equal(exports.parseRfc822SearchHash("#search/from%3Arecruiter%40example.com"), "");
  assert.equal(exports.parseRfc822SearchHash("#search/rfc822msgid%3Aabc%40example.com/FMfcgz123"), "");
  assert.equal(exports.parseRfc822SearchHash("#inbox"), "");
});

test("clicks the single visible result immediately when search matches", () => {
  const row = makeRow();
  const harness = loadScript({
    hash: "#search/rfc822msgid%3Aabc%40careers.tufin.com",
    searchValue: "rfc822msgid:abc@careers.tufin.com",
    rows: [row]
  });

  assert.equal(row.clicks.length, 1);
  assert.deepEqual(row.target.events, ["mousedown", "mouseup"]);
  assert.equal(harness.observers.length, 0);
});

test("does not click when more than one row is present", () => {
  const row1 = makeRow();
  const row2 = makeRow();
  loadScript({
    hash: "#search/rfc822msgid%3Aabc%40careers.tufin.com",
    searchValue: "rfc822msgid:abc@careers.tufin.com",
    rows: [row1, row2]
  });

  assert.equal(row1.clicks.length, 0);
  assert.equal(row2.clicks.length, 0);
});

test("waits with MutationObserver until single row appears and disconnects after click", () => {
  const harness = loadScript({
    hash: "#search/rfc822msgid%3Alater%40example.com",
    searchValue: "rfc822msgid:later@example.com",
    rows: []
  });

  assert.equal(harness.observers.length, 1);
  assert.equal(harness.observers[0].disconnected, false);

  const row = makeRow();
  harness.setRows([row]);
  harness.observers[0].callback();

  assert.equal(row.clicks.length, 1);
  assert.equal(harness.observers[0].disconnected, true);
});

test("does not reopen the same message id again after navigating back", () => {
  const row1 = makeRow();
  const sessionMap = new Map();
  const harness = loadScript({
    hash: "#search/rfc822msgid%3Aonce%40example.com",
    searchValue: "rfc822msgid:once@example.com",
    rows: [row1],
    sessionMap
  });
  assert.equal(row1.clicks.length, 1);

  const row2 = makeRow();
  harness.setRows([row2]);
  harness.setHash("#search/rfc822msgid%3Aonce%40example.com/FMfcgz123");
  harness.setHash("#search/rfc822msgid%3Aonce%40example.com");
  assert.equal(row2.clicks.length, 0);
});

test("does not click stale row when search input contains a different query", () => {
  const row = makeRow();
  loadScript({
    hash: "#search/rfc822msgid%3Anew%40example.com",
    searchValue: "rfc822msgid:old@example.com",
    rows: [row]
  });

  assert.equal(row.clicks.length, 0);
});
