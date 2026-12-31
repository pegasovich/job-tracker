(function () {
  "use strict";

  const SESSION_KEY_PREFIX = "job-tracker-gmail-auto-opened:";
  const OBSERVER_TIMEOUT_MS = 15000;
  const handledInMemory = new Set();

  let activeObserver = null;
  let activeTimer = null;

  function parseRfc822SearchHash(hash) {
    if (!hash || typeof hash !== "string") return "";
    const match = hash.match(/^#search\/([^/?#]+)$/);
    if (!match) return "";
    let query;
    try {
      query = decodeURIComponent(match[1]).trim();
    } catch {
      return "";
    }
    const idMatch = query.match(/^rfc822msgid:(\S+)$/i);
    if (!idMatch) return "";
    const messageId = idMatch[1].replace(/^<|>$/g, "").trim();
    if (!messageId || /\s/.test(messageId)) return "";
    return messageId;
  }

  function storageKey(messageId) {
    return `${SESSION_KEY_PREFIX}${messageId.toLowerCase()}`;
  }

  function wasAlreadyOpened(messageId) {
    const key = storageKey(messageId);
    if (handledInMemory.has(key)) return true;
    try {
      return window.sessionStorage && window.sessionStorage.getItem(key) === "1";
    } catch {
      return false;
    }
  }

  function markOpened(messageId) {
    const key = storageKey(messageId);
    handledInMemory.add(key);
    try {
      if (window.sessionStorage) {
        window.sessionStorage.setItem(key, "1");
      }
    } catch {
      // Ignore storage errors in restricted contexts.
    }
  }

  function isElementVisible(el) {
    if (!el) return false;
    if (el.getAttribute && el.getAttribute("aria-hidden") === "true") return false;
    if (el.closest && el.closest('[aria-hidden="true"]')) return false;
    if (window.getComputedStyle) {
      const style = window.getComputedStyle(el);
      if (style && (style.display === "none" || style.visibility === "hidden")) {
        return false;
      }
    }
    return true;
  }

  function findVisibleSearchRows() {
    const mains = Array.from(document.querySelectorAll('div[role="main"]')).filter(isElementVisible);
    for (const main of mains) {
      const zRows = Array.from(main.querySelectorAll("tr.zA")).filter(isElementVisible);
      if (zRows.length > 0) return zRows;
      const roleRows = Array.from(main.querySelectorAll('tr[role="row"]')).filter(isElementVisible);
      if (roleRows.length > 0) return roleRows;
    }
    return [];
  }

  function searchInputMatches(messageId) {
    const input = document.querySelector('input[name="q"], input[aria-label*="Search mail" i]');
    if (!input || !input.value) return true;
    const value = String(input.value).toLowerCase();
    return value.includes(messageId.toLowerCase());
  }

  function clickRow(row) {
    const target = row.querySelector(".bog, .y6, td.xY") || row;
    const MouseEvt = typeof MouseEvent === "function" ? MouseEvent : null;
    if (MouseEvt && typeof target.dispatchEvent === "function") {
      target.dispatchEvent(new MouseEvt("mousedown", { bubbles: true, cancelable: true }));
      target.dispatchEvent(new MouseEvt("mouseup", { bubbles: true, cancelable: true }));
    }
    if (typeof target.click === "function") {
      target.click();
    } else if (MouseEvt && typeof target.dispatchEvent === "function") {
      target.dispatchEvent(new MouseEvt("click", { bubbles: true, cancelable: true }));
    }
  }

  function stopWatching() {
    if (activeObserver) {
      activeObserver.disconnect();
      activeObserver = null;
    }
    if (activeTimer) {
      clearTimeout(activeTimer);
      activeTimer = null;
    }
  }

  function tryOpenSingleResult(messageId) {
    if (parseRfc822SearchHash(window.location.hash).toLowerCase() !== messageId.toLowerCase()) {
      stopWatching();
      return false;
    }
    if (wasAlreadyOpened(messageId)) {
      stopWatching();
      return false;
    }
    if (!searchInputMatches(messageId)) {
      return false;
    }
    const rows = findVisibleSearchRows();
    if (rows.length !== 1) {
      return false;
    }
    markOpened(messageId);
    stopWatching();
    clickRow(rows[0]);
    return true;
  }

  function handleHashChange() {
    stopWatching();
    const messageId = parseRfc822SearchHash(window.location.hash);
    if (!messageId || wasAlreadyOpened(messageId)) return;

    if (tryOpenSingleResult(messageId)) return;

    if (typeof MutationObserver !== "function" || !document.documentElement) return;
    activeObserver = new MutationObserver(() => {
      tryOpenSingleResult(messageId);
    });
    activeObserver.observe(document.documentElement, {
      childList: true,
      subtree: true,
      attributes: true,
      attributeFilter: ["style", "class", "aria-hidden"]
    });
    activeTimer = setTimeout(stopWatching, OBSERVER_TIMEOUT_MS);
  }

  if (typeof window !== "undefined" && typeof document !== "undefined") {
    window.addEventListener("hashchange", handleHashChange);
    handleHashChange();
  }

  if (typeof module !== "undefined" && module.exports) {
    module.exports = { parseRfc822SearchHash };
  }
})();
