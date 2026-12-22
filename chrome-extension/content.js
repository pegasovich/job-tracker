// Content script for Job Apply AI Assistant
// Supports: Cover letters, Screening questions, and Form Autofill (Greenhouse, Lever, DOU, Djinni, etc.)

(() => {
  const PROCESSED_ATTR = "data-job-ai-attached";

  // Standard personal / contact fields that should NEVER receive AI generation buttons
  const UNAMBIGUOUS_EXCLUDED_KEYWORDS = [
    "first name", "first_name", "firstname", "given name", "forename", "имя", "ім'я",
    "last name", "last_name", "lastname", "family name", "surname", "фамилия", "прізвище",
    "full name", "fullname", "полное имя", "фио",
    "email", "e-mail", "почта", "пошта",
    "phone", "mobile", "tel", "telephone", "телефон",
    "resume", "cv", "резюме", "attach", "upload",
    "postal", "zip", "город", "місто", "адрес",
    "linkedin", "github", "website", "social",
    "salary", "зарплата", "compensation",
    "hear about", "how did you hear", "referred", "referral"
  ];

  // Words like "address", "state", "location", "file", "source", or "link" are excluded
  // for short personal/contact inputs, but allowed inside real screening questions.
  const CONTEXTUAL_EXCLUDED_KEYWORDS = [
    "address", "city", "location", "country", "state", "file", "portfolio", "url", "link", "source"
  ];

  const ESSAY_QUESTION_HINTS = /\b(?:describe|explain|experience|tell us|how\s+(?:do|did|have|would)|what\s+(?:tools?|frameworks?|experience|have)|which\s+(?:tools?|platforms?|automated)|why\s+(?:do|are|did|would)|please\s+(?:share|provide|detail|elaborate)|расскажите|опишите|какой\s+опыт|розкажіть|опишіть|який\s+досвід)\b/i;

  function escapeRegex(value) {
    return String(value || "").replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  }

  function hasWholeKeyword(text, keyword) {
    if (!text) return false;
    const pattern = new RegExp(`(?<![\\p{L}\\p{N}_])${escapeRegex(keyword)}(?![\\p{L}\\p{N}_])`, "iu");
    return pattern.test(text);
  }

  function isExcludedPersonalField(qContext, el) {
    const qLower = (qContext || "").toLowerCase();
    const idOrName = `${el?.name || ""} ${el?.id || ""}`.toLowerCase().replace(/[_-]+/g, " ");

    if (
      UNAMBIGUOUS_EXCLUDED_KEYWORDS.some(kw => hasWholeKeyword(qLower, kw) || hasWholeKeyword(idOrName, kw))
    ) {
      return true;
    }

    if (CONTEXTUAL_EXCLUDED_KEYWORDS.some(kw => hasWholeKeyword(idOrName, kw))) {
      return true;
    }

    const qWords = qLower.trim().split(/\s+/).filter(Boolean).length;
    if (
      qWords <= 8 &&
      !ESSAY_QUESTION_HINTS.test(qLower) &&
      CONTEXTUAL_EXCLUDED_KEYWORDS.some(kw => hasWholeKeyword(qLower, kw))
    ) {
      return true;
    }

    return false;
  }

  // Observe DOM for dynamic forms (SPA navigation, modal dialogs)
  let scanTimeout = null;
  if (typeof MutationObserver !== "undefined" && typeof document !== "undefined" && (document.documentElement || document.body)) {
    const observer = new MutationObserver(() => {
      if (scanTimeout) clearTimeout(scanTimeout);
      scanTimeout = setTimeout(scanAndInject, 300);
    });

    observer.observe(document.documentElement || document.body, { childList: true, subtree: true });
  }

  // Djinni and ATS application forms can mount after the initial page load. Retry briefly
  // until fields are attached; the observer handles any later SPA or modal additions.
  let startupAttempts = 0;
  function scanUntilFieldsAreReady() {
    const shouldRetry = scanAndInject();
    startupAttempts += 1;
    if (shouldRetry && startupAttempts < 20) {
      setTimeout(scanUntilFieldsAreReady, 500);
    }
  }
  if (typeof document !== "undefined" && typeof window !== "undefined") {
    scanUntilFieldsAreReady();
  }

  function scanAndInject() {
    const fields = findApplicationFields();

    for (const field of fields) {
      const anchor = field.anchor;
      if (anchor.hasAttribute(PROCESSED_ATTR)) continue;
      try {
        if (injectFieldToolbar(field)) {
          anchor.setAttribute(PROCESSED_ATTR, "true");
        }
      } catch (error) {
        // Keep the field unmarked so the next observer/startup scan can retry it.
        console.warn("[JobApplyAI] Could not attach a field toolbar; retrying on the next scan.", error);
      }
    }

    // Djinni recruiter questions each have their own controls; skip the generic ATS banner there.
    if ((fields.length >= 2 && !window.location.hostname.includes("djinni.co")) || isGreenhousePage()) {
      injectTopFormBanner(fields);
    }

    return fields.length === 0 || fields.some(field => !field.anchor.hasAttribute(PROCESSED_ATTR));
  }

  function isGreenhousePage() {
    return (
      window.location.hostname.includes("greenhouse.io") ||
      Boolean(document.querySelector("#application_form, .application-form, form[action*='greenhouse']"))
    );
  }

  /**
   * Identifies all application inputs & textareas
   */
  function findApplicationFields() {
    const results = [];
    const hostname = window.location.hostname;

    // ─── 1. All visible <textarea> elements (Essay questions / Cover letter) ───
    const allTextareas = document.querySelectorAll("textarea");
    for (const ta of allTextareas) {
      if (ta.classList.contains("hidden") || ta.style.display === "none") continue;
      if (ta.offsetParent === null && ta.offsetHeight === 0) continue;
      if (ta.offsetWidth < 80 && ta.offsetHeight < 25) continue;

      const qContext = extractQuestionContext(ta);
      const fieldType = classifyFieldType(qContext, ta, hostname);

      // Do NOT attach to blacklisted personal fields
      if (!fieldType || fieldType === "excluded_personal") continue;

      results.push({
        type: "textarea",
        fieldType,
        questionText: qContext,
        anchor: ta,
        textarea: ta,
        inputEl: ta,
        editableEl: null,
        container: ta.parentElement
      });
    }

    // ─── 2. Single-line <input> fields ONLY for degree_result or school_rationale ───
    // NEVER attach to generic input[type="text"] (First Name, Email, etc.)
    const allInputs = document.querySelectorAll(
      'input[type="text"]:not([data-job-ai-attached]), input:not([type]):not([data-job-ai-attached])'
    );
    for (const inp of allInputs) {
      if (inp.classList.contains("hidden") || inp.style.display === "none") continue;
      if (inp.offsetParent === null && inp.offsetHeight === 0) continue;

      const qContext = extractQuestionContext(inp);
      const fieldType = classifyFieldType(qContext, inp, hostname);

      // STRICT CHECK: For single-line inputs, ONLY attach if it's explicitly degree_result or school_rationale
      if (fieldType === "degree_result" || fieldType === "school_rationale") {
        results.push({
          type: "input",
          fieldType,
          questionText: qContext,
          anchor: inp,
          textarea: null,
          inputEl: inp,
          editableEl: null,
          container: inp.parentElement
        });
      }
    }

    // ─── 3. Rich-text editors (contenteditable divs) ───
    const richTextContainers = document.querySelectorAll(
      '[data-controller="forms--rich-text-component"], ' +
      '.rich-text-component, ' +
      '[data-controller*="rich-text"]'
    );
    for (const container of richTextContainers) {
      const hiddenTa = container.querySelector("textarea");
      const editable = container.querySelector('[contenteditable="true"], .fr-element, .fr-view, .ql-editor, .ProseMirror, [role="textbox"]');
      if (!editable && !hiddenTa) continue;

      const qContext = extractQuestionContext(container);
      const fieldType = classifyFieldType(qContext, container, hostname);

      if (!fieldType || fieldType === "excluded_personal") continue;

      results.push({
        type: "richtext",
        fieldType,
        questionText: qContext,
        anchor: container,
        textarea: hiddenTa,
        inputEl: null,
        editableEl: editable,
        container: container
      });
    }

    return results;
  }

  function isExtensionUiNode(node) {
    return Boolean(node?.classList?.contains("job-ai-container") || node?.classList?.contains("job-ai-form-banner"));
  }

  function isValidationErrorNode(node) {
    if (!node) return false;
    if (node.getAttribute?.("role") === "alert") return true;
    const className = typeof node.className === "string" ? node.className : "";
    return /(?:^|\s|[-_])error(?:$|[\s-_])/i.test(className);
  }

  function getCleanNodeText(node) {
    if (!node) return "";
    if (typeof node.cloneNode === "function" && node.querySelector?.(".job-ai-container, .job-ai-form-banner, [role='alert']")) {
      const clone = node.cloneNode(true);
      clone.querySelectorAll?.(".job-ai-container, .job-ai-form-banner, [role='alert'], .error, .field-error").forEach(n => n.remove());
      return clone.innerText ?? clone.textContent ?? "";
    }
    return node.innerText ?? node.textContent ?? "";
  }

  function normalizeQuestionText(raw) {
    return String(raw || "")
      .replace(/\s+/g, " ")
      .replace(/\s*\*+\s*$/g, "")
      .trim();
  }

  function findSingleFieldWrapper(el) {
    const wrapperSelector = ".field, .form-group, .form-field, .application-question, [class*='question'], [class*='field']";
    let curr = el?.parentElement || null;
    for (let depth = 0; depth < 4 && curr; depth++) {
      const matchesWrapper = typeof curr.matches === "function" ? curr.matches(wrapperSelector) : false;
      if (matchesWrapper) {
        const controls = curr.querySelectorAll
          ? curr.querySelectorAll('textarea, input:not([type="hidden"]):not([type="submit"]):not([type="button"]):not([type="reset"]), select, [contenteditable="true"]')
          : [];
        if (controls.length <= 1) {
          return curr;
        }
        // Multi-field group wrapper reached; do not cross into sibling questions.
        return null;
      }
      curr = curr.parentElement || null;
    }
    return null;
  }

  /**
   * Extracts question or prompt text associated with an element
   */
  function extractQuestionContext(el) {
    let text = "";

    // 1. Native HTML labels
    if (el.labels && el.labels.length > 0) {
      text = Array.from(el.labels).map(getCleanNodeText).filter(Boolean).join(" ");
    }

    // 2. Explicit label[for="id"]
    if (!text && el.id && typeof CSS !== "undefined" && CSS.escape) {
      const labelEl = document.querySelector(`label[for="${CSS.escape(el.id)}"]`);
      if (labelEl) text = getCleanNodeText(labelEl);
    }

    // 3. aria-labelledby
    if (!text) {
      const labelledBy = el.getAttribute?.("aria-labelledby");
      if (labelledBy) {
        text = labelledBy
          .split(/\s+/)
          .map(id => getCleanNodeText(document.getElementById(id)))
          .filter(Boolean)
          .join(" ");
      }
    }

    // 4. Single-field parent / wrapper label (ignoring multi-question containers & injected AI toolbars)
    if (!text) {
      const fieldWrapper = findSingleFieldWrapper(el);
      if (fieldWrapper) {
        const labelCandidates = fieldWrapper.querySelectorAll("label, .label, legend, h3, h4, strong");
        const validLabel = Array.from(labelCandidates).find(
          candidate => candidate !== el && !candidate.closest?.(".job-ai-container, .job-ai-form-banner")
        );
        if (validLabel) {
          text = getCleanNodeText(validLabel);
          const descCandidates = fieldWrapper.querySelectorAll("p, .description, .field-description, [class*='description'], [class*='hint'], [class*='helper']");
          const extraDesc = Array.from(descCandidates)
            .filter(node => node !== validLabel && !node.closest?.(".job-ai-container, .job-ai-form-banner") && !isValidationErrorNode(node))
            .map(getCleanNodeText)
            .map(normalizeQuestionText)
            .find(desc => desc && desc.length <= 350 && !text.includes(desc) && !/^this field is required/i.test(desc));
          if (extraDesc) {
            text = `${text} ${extraDesc}`;
          }
        } else if (typeof fieldWrapper.cloneNode === "function") {
          const clone = fieldWrapper.cloneNode(true);
          clone.querySelectorAll?.(
            ".job-ai-container, .job-ai-form-banner, textarea, input, select, button, [role='alert'], .error, .field-error"
          ).forEach(n => n.remove());
          text = (clone.innerText ?? clone.textContent ?? "").substring(0, 400);
        }
      }
    }

    // 5. Preceding sibling (skipping our injected AI container & error nodes)
    if (!text) {
      let sib = el.previousElementSibling;
      while (sib && (isExtensionUiNode(sib) || isValidationErrorNode(sib))) {
        sib = sib.previousElementSibling;
      }
      if (sib) {
        text = getCleanNodeText(sib);
      }
    }

    // 6. aria-describedby (for helpful prompt text when no label was found)
    if (!text) {
      const describedBy = el.getAttribute?.("aria-describedby");
      if (describedBy) {
        text = describedBy
          .split(/\s+/)
          .map(id => document.getElementById(id))
          .filter(node => node && !isValidationErrorNode(node))
          .map(getCleanNodeText)
          .filter(Boolean)
          .join(" ");
      }
    }

    // 7. Attributes (aria-label, placeholder, name)
    if (!text) {
      text = el.getAttribute?.("aria-label") || el.getAttribute?.("placeholder") || el.name || "";
    }

    return normalizeQuestionText(text);
  }

  /**
   * Classify field into cover_letter, degree_result, school_rationale, or screening_question
   */
  function classifyFieldType(qContext, el, hostname) {
    const qLower = (qContext || "").toLowerCase();
    const idOrName = ((el.name || "") + " " + (el.id || "")).toLowerCase();
    const combined = qLower + " " + idOrName;

    // Djinni recruiter questionnaire fields are free-text answers, even when their prompt
    // mentions links, salary, or other words that appear in the contact-field blacklist.
    if (hostname.includes("djinni.co") && /^answer_text_\d+$/.test(el.id || "")) {
      return "screening_question";
    }

    // Check blacklist first
    if (isExcludedPersonalField(qContext, el)) {
      return "excluded_personal";
    }

    // 1. Degree result / GPA question
    if (
      combined.includes("degree result") ||
      combined.includes("expected result") ||
      combined.includes("bachelor's university degree") ||
      combined.includes("bachelor's degree") ||
      combined.includes("gpa score") ||
      combined.includes("grading system")
    ) {
      return "degree_result";
    }

    // 2. High school rationale / evidence
    if (
      combined.includes("high school performance") ||
      combined.includes("rationale or evidence") ||
      combined.includes("high school selections") ||
      combined.includes("sat or act scores")
    ) {
      return "school_rationale";
    }

    // 3. Cover letter / General application message
    const coverKeywords = [
      "cover letter", "cover_letter", "сопроводительное", "супровідн",
      "напишите немного о себе", "чому вакансія вам підходить",
      "почему вакансия вам подходит", "letter of motivation", "motivation letter"
    ];
    if (coverKeywords.some(k => combined.includes(k))) {
      return "cover_letter";
    }

    // DOU or Djinni reply fields
    if (hostname.includes("dou.ua") && (el.name === "message" || el.id?.includes("message") || el.closest(".reply, #reply-form"))) {
      return "cover_letter";
    }
    if (hostname.includes("djinni.co") && (el.name === "message" || el.closest(".inbox-thread--reply-form"))) {
      return "cover_letter";
    }

    // 4. Any other application textarea
    if (el.tagName === "TEXTAREA" || el.getAttribute("contenteditable") === "true") {
      return "screening_question";
    }

    return null;
  }

  function extractCleanContainerText(el) {
    if (!el) return "";
    if (typeof el.cloneNode !== "function") {
      return (el.innerText ?? el.textContent ?? "").trim();
    }
    const clone = el.cloneNode(true);
    clone.querySelectorAll?.(
      "form, #application, #application_form, .application--form, .job-ai-container, .job-ai-form-banner, nav, header, footer, aside"
    ).forEach(node => node.remove());
    return (clone.innerText ?? clone.textContent ?? "").trim();
  }

  function extractGreenhouseCompany() {
    const explicit = document.querySelector(".company-name, .job__company, [class*='company-name']")?.innerText?.trim();
    if (explicit) return explicit;

    const ogSite = document.querySelector('meta[property="og:site_name"]')?.getAttribute("content")?.trim();
    if (ogSite && !/^greenhouse$/i.test(ogSite)) return ogSite;

    const pageTitle = (document.title || "").replace(/\s*[|\-–—]\s*greenhouse\s*$/i, "").trim();
    const atMatch = pageTitle.match(/\bat\s+([^|\-–—]+)$/i);
    if (atMatch?.[1]) return atMatch[1].trim();

    const pathMatch = (window.location?.pathname || "").match(/^\/([^/]+)\/jobs\//);
    if (pathMatch?.[1]) return pathMatch[1].replace(/[-_]+/g, " ").trim();

    return "";
  }

  function extractJobDetails() {
    let title = "";
    let company = "";
    let description = "";

    const hostname = window.location.hostname;

    if (hostname.includes("greenhouse.io")) {
      title = document.querySelector(".job__title h1, .job__title, .app-title, h1.app-title, h1")?.innerText?.trim() || "";
      company = extractGreenhouseCompany();
      const candidateSelectors = [
        ".job__description",
        "#job-post .body",
        "#content .body",
        '[data-qa="job-description"]',
        ".job-description",
        "#job-post",
        "#content"
      ];
      for (const selector of candidateSelectors) {
        const text = extractCleanContainerText(document.querySelector(selector));
        if (text.length >= 80) {
          description = text;
          break;
        }
        if (!description && text) description = text;
      }
      if (description.length < 80) {
        const fallbackTexts = Array.from(document.querySelectorAll('[class*="description"], main, article'))
          .map(extractCleanContainerText)
          .filter(Boolean)
          .sort((a, b) => b.length - a.length);
        if (fallbackTexts[0] && fallbackTexts[0].length > description.length) {
          description = fallbackTexts[0];
        }
      }
    } else if (hostname.includes("dou.ua")) {
      title = document.querySelector(".b-vacancy h1.g-h2, h1.g-h2, h1")?.innerText?.trim() || "";
      company = document.querySelector(".b-vacancy .info .l-n a, .company a")?.innerText?.trim() || "";
      const primaryDescEl = document.querySelector(".b-typo.vacancy-section, .vacancy-section");
      if (primaryDescEl) {
        description = primaryDescEl.innerText.trim();
      } else {
        const wrapperEl = document.querySelector(".b-vacancy");
        if (wrapperEl) {
          const clone = wrapperEl.cloneNode(true);
          clone.querySelectorAll("form, .reply, #reply-form, #apply, .b-similar, .similar-vacancies, .job-ai-container, .job-ai-form-banner").forEach(el => el.remove());
          description = clone.innerText.trim();
        }
      }
    } else if (hostname.includes("djinni.co")) {
      title = document.querySelector("h1")?.innerText?.trim() || "";
      company = document.querySelector(".job-details--title, .company-name")?.innerText?.trim() || "";
      description = document.querySelector(".job-description")?.innerText?.trim() || "";
    } else if (hostname.includes("linkedin.com")) {
      title = document.querySelector(".job-details-jobs-unified-top-card__job-title, h1")?.innerText?.trim() || "";
      company = document.querySelector(".job-details-jobs-unified-top-card__company-name")?.innerText?.trim() || "";
      description = document.querySelector(".jobs-description, #job-details")?.innerText?.trim() || "";
    } else if (hostname.includes("lever.co")) {
      title = document.querySelector(".posting-headline h2, h1")?.innerText?.trim() || "";
      company = document.title.split("-")[0]?.trim() || "";
      const descEl = document.querySelector('[data-qa="job-description"], .posting-page .content, .section-wrapper');
      description = descEl ? extractCleanContainerText(descEl) : "";
    } else {
      title = document.querySelector("h1")?.innerText?.trim() || document.title || "";
      const descEl = document.querySelector('[data-qa="job-description"], [class*="job-description"], [class*="vacancy"], main, article, #content') || document.body;
      description = extractCleanContainerText(descEl).substring(0, 6000);
    }

    return {
      title: title.replace(/\s+/g, " "),
      company: company.replace(/\s+/g, " "),
      description: description.substring(0, 6000)
    };
  }

  function setNativeControlValue(el, value) {
    const prototype = el.tagName === "TEXTAREA"
      ? (typeof HTMLTextAreaElement !== "undefined" ? HTMLTextAreaElement.prototype : null)
      : (typeof HTMLInputElement !== "undefined" ? HTMLInputElement.prototype : null);
    const setter = prototype ? Object.getOwnPropertyDescriptor(prototype, "value")?.set : null;
    if (setter) setter.call(el, value);
    else el.value = value;

    const inputEvent = typeof InputEvent === "function"
      ? new InputEvent("input", { bubbles: true, inputType: "insertText", data: value })
      : new Event("input", { bubbles: true });
    el.dispatchEvent(inputEvent);
    el.dispatchEvent(new Event("change", { bubbles: true }));
    el.dispatchEvent(new Event("blur", { bubbles: true }));
  }

  function readFieldText(field) {
    if (field.inputEl) return field.inputEl.value || "";
    if (field.editableEl) return field.editableEl.innerText || field.editableEl.textContent || "";
    if (field.textarea) return field.textarea.value || "";
    return "";
  }

  function writeToField(field, text) {
    if (field.inputEl) {
      setNativeControlValue(field.inputEl, text);

      // If it's a textarea, auto-expand
      if (field.inputEl.tagName === "TEXTAREA") {
        field.inputEl.dispatchEvent(new Event("autosize:update", { bubbles: true }));
        field.inputEl.style?.setProperty("min-height", "140px", "important");
        const targetHeight = Math.min(Math.max((field.inputEl.scrollHeight || 0) + 20, 140), 500);
        field.inputEl.style?.setProperty("height", `${targetHeight}px`, "important");
      }
    }

    if (field.type === "richtext" && field.editableEl) {
      const htmlContent = text
        .split("\n\n")
        .map(p => `<p>${escapeHtml(p).replace(/\n/g, "<br>")}</p>`)
        .join("");

      field.editableEl.innerHTML = htmlContent;
      field.editableEl.dispatchEvent(new Event("input", { bubbles: true }));
      field.editableEl.dispatchEvent(new Event("change", { bubbles: true }));
      field.editableEl.dispatchEvent(new Event("blur", { bubbles: true }));
      field.editableEl.dispatchEvent(new Event("focus", { bubbles: true }));

      if (field.textarea) {
        setNativeControlValue(field.textarea, text);
      }
    }
  }

  function injectFieldToolbar(field) {
    if (!field.anchor.isConnected || !field.anchor.parentNode) return false;

    const container = document.createElement("div");
    container.className = "job-ai-container";

    const isCover = field.fieldType === "cover_letter";
    const isDegree = field.fieldType === "degree_result";
    const isSchool = field.fieldType === "school_rationale";
    const isTemplateEligible = isCover || field.fieldType === "screening_question";

    let btnLabel = isCover ? "✨ Написать Cover Letter" : "✨ Сгенерировать ответ";
    let quickFillBtn = "";
    const templatesBtn = isTemplateEligible
      ? `<button type="button" class="job-ai-btn-templates" title="Вставить готовый ответ">📋</button>`
      : "";

    if (isDegree) {
      quickFillBtn = `<button type="button" class="job-ai-btn-quickfill" data-action="fill-degree">⚡ Вставить диплом и GPA</button>`;
    } else if (isSchool) {
      quickFillBtn = `<button type="button" class="job-ai-btn-quickfill" data-action="fill-school">⚡ Вставить обоснование оценок</button>`;
    }

    let questionBadge = "";
    if (!isCover && field.questionText) {
      const shortQ = field.questionText.length > 50 ? field.questionText.substring(0, 47) + "..." : field.questionText;
      questionBadge = `<span class="job-ai-question-pill" title="${escapeHtml(field.questionText)}">❓ ${escapeHtml(shortQ)}</span>`;
    }

    container.innerHTML = `
      <div class="job-ai-bar">
        <div class="job-ai-left">
          <button type="button" class="job-ai-btn-generate">
            <span class="job-ai-btn-text">${btnLabel}</span>
          </button>
          ${quickFillBtn}
          ${questionBadge}
          ${templatesBtn}
          <button type="button" class="job-ai-btn-settings" title="Настройки">⚙️</button>
        </div>
        <div class="job-ai-status"></div>
      </div>
      <div class="job-ai-modal" style="display: none;"></div>
    `;

    // Insert before the anchor element
    field.anchor.parentNode.insertBefore(container, field.anchor);

    const btnGenerate = container.querySelector(".job-ai-btn-generate");
    const btnText = container.querySelector(".job-ai-btn-text");
    const btnTemplates = container.querySelector(".job-ai-btn-templates");
    const btnSettings = container.querySelector(".job-ai-btn-settings");
    const statusEl = container.querySelector(".job-ai-status");
    const modalEl = container.querySelector(".job-ai-modal");
    const btnQuickFill = container.querySelector(".job-ai-btn-quickfill");

    // Quickfill click
    if (btnQuickFill) {
      btnQuickFill.addEventListener("click", async () => {
        const stored = await getSafeStorage(["degreeResult", "schoolRationale"]);
        if (!stored) return;
        if (isDegree) {
          const val = stored.degreeResult || "Bachelor of Engineering (B.E.) in Computer Science, NTUU KPI. Result: 4.8 out of 5.0 (Equivalent to First-Class Honours / Top 5% of class).";
          writeToField(field, val);
          statusEl.className = "job-ai-status success";
          statusEl.textContent = "✅ Диплом вставлен!";
        } else if (isSchool) {
          const val = stored.schoolRationale || "I graduated from secondary school in Ukraine with an above-average academic standing, consistently placing in the top 20–25% (upper quartile) of my graduating cohort. Under the Ukrainian national educational grading system, my Certificate of Complete General Secondary Education reflected strong results across STEM disciplines, achieving an overall GPA of 4.3 out of 5.0 (equivalent to B+ / First-Class standing), with top marks in Mathematics, Physics, and native language.\n\nFurthermore, in the nation-wide state matriculation and entrance examinations (DPA / state testing), my scores in Mathematics and Physics ranked in the upper quartile nationally (top 20%). This above-average performance secured my competitive admission into the selective Bachelor of Science in Computer Science program at the National Technical University of Ukraine 'Kyiv Polytechnic Institute' (NTUU KPI) — Ukraine's premier technical university, which admits applicants through a rigorous, high-cut-off national entrance competition.";
          writeToField(field, val);
          statusEl.className = "job-ai-status success";
          statusEl.textContent = "✅ Обоснование вставлено!";
        }
      });
    }

    if (btnTemplates) {
      btnTemplates.addEventListener("click", async () => {
        if (modalEl.style.display === "block" && modalEl.dataset.mode === "templates") {
          modalEl.style.display = "none";
          return;
        }
        const stored = await getSafeStorage(["questionBankText"]);
        if (!stored) return;
        const templates = parseQuestionBank(stored.questionBankText || "");
        if (templates.length === 0) {
          statusEl.className = "job-ai-status";
          statusEl.textContent = "Добавьте шаблоны в настройках расширения (📋 Question Bank).";
          return;
        }
        modalEl.dataset.mode = "templates";
        modalEl.style.display = "block";
        modalEl.innerHTML = `
          <strong>📋 Готовые ответы (клик вставит в поле):</strong>
          <div class="job-ai-template-list">
            ${templates
              .map(
                (item, idx) =>
                  `<button type="button" class="job-ai-template-item" data-template-idx="${idx}">${escapeHtml(item.label)}</button>`
              )
              .join("")}
          </div>
          <button type="button" class="job-ai-close-modal" style="margin-top: 6px; padding: 3px 8px; font-size: 11px; cursor: pointer; border-radius: 4px; background: #334155; color: white; border: 1px solid #64748b;">Закрыть</button>
        `;
        modalEl.querySelectorAll(".job-ai-template-item").forEach(btn => {
          btn.addEventListener("click", () => {
            const idx = Number(btn.getAttribute("data-template-idx"));
            const chosen = templates[idx];
            if (!chosen) return;
            writeToField(field, chosen.answer);
            modalEl.style.display = "none";
            statusEl.className = "job-ai-status success";
            statusEl.textContent = "✅ Шаблон вставлен";
          });
        });
        modalEl.querySelector(".job-ai-close-modal")?.addEventListener("click", () => {
          modalEl.style.display = "none";
        });
      });
    }

    btnSettings.addEventListener("click", () => {
      if (modalEl.style.display === "none" || modalEl.dataset.mode === "templates") {
        modalEl.dataset.mode = "settings";
        modalEl.style.display = "block";
        modalEl.innerHTML = `
          <strong>💡 Настройки расширения:</strong><br>
          Нажмите на иконку расширения <b>Job Apply AI</b> в панели браузера Chrome (значок пазла 🧩 или ✨) для редактирования опыта, диплома или API ключа.
          <br><br>
          <button type="button" class="job-ai-close-modal" style="padding: 3px 8px; font-size: 11px; cursor: pointer; border-radius: 4px; background: #334155; color: white; border: 1px solid #64748b;">Закрыть</button>
        `;
        modalEl.querySelector(".job-ai-close-modal").addEventListener("click", () => {
          modalEl.style.display = "none";
        });
      } else {
        modalEl.style.display = "none";
      }
    });

    let hasGenerated = false;

    btnGenerate.addEventListener("click", async () => {
      const details = extractJobDetails();
      const latestQuestion = extractQuestionContext(field.anchor) || field.questionText;
      if (latestQuestion) {
        field.questionText = latestQuestion;
        const pillEl = container.querySelector(".job-ai-question-pill");
        if (pillEl) {
          const shortQ = latestQuestion.length > 50 ? latestQuestion.substring(0, 47) + "..." : latestQuestion;
          pillEl.title = latestQuestion;
          pillEl.textContent = `❓ ${shortQ}`;
        }
      }
      const isPortfolioLinksQuestion = /\b(?:links?|repos?|repositories|repository|portfolio|work samples?)\b/i.test(field.questionText || "");
      const isRegenerate = hasGenerated;
      const previousAnswer = isRegenerate ? readFieldText(field).trim().slice(0, 1200) : "";

      btnGenerate.disabled = true;
      btnText.textContent = isCover ? "Генерирую отклик..." : isPortfolioLinksQuestion ? "Подбираю ссылки..." : "Генерирую ответ...";
      statusEl.className = "job-ai-status";
      statusEl.innerHTML = isPortfolioLinksQuestion
        ? '<span class="job-ai-spinner"></span> Беру ссылки из профиля...'
        : '<span class="job-ai-spinner"></span> Gemini формирует ответ...';
      modalEl.style.display = "none";

      let requiresPageReload = false;
      try {
        let response;
        if (isCover) {
          response = await chrome.runtime.sendMessage({
            action: "generate_cover_letter",
            vacancyTitle: details.title,
            company: details.company,
            vacancyText: details.description,
            regenerate: isRegenerate,
            previousAnswer
          });
        } else {
          response = await chrome.runtime.sendMessage({
            action: "answer_screening_question",
            questionText: field.questionText,
            vacancyTitle: details.title,
            company: details.company,
            vacancyText: details.description,
            regenerate: isRegenerate,
            previousAnswer
          });
        }

        if (response && response.success) {
          writeToField(field, response.text);
          hasGenerated = true;

          statusEl.className = "job-ai-status success";
          statusEl.textContent = `✅ Готово! (${response.modelUsed || "Gemini"})`;
          btnText.textContent = "Перегенерировать";
        } else {
          statusEl.className = "job-ai-status error";
          statusEl.textContent = "❌ Ошибка генерации";
          btnText.textContent = "Попробовать снова";

          modalEl.style.display = "block";
          modalEl.innerHTML = `
            <div style="display: flex; justify-content: space-between; align-items: flex-start; gap: 8px;">
              <div>
                <strong style="color: #f87171;">Ошибка:</strong> ${escapeHtml(response?.error || "Неизвестная ошибка")}
              </div>
              <button type="button" class="job-ai-close-modal" style="background: none; border: none; color: #94a3b8; cursor: pointer; font-size: 14px; padding: 0 4px;">✕</button>
            </div>
          `;
          modalEl.querySelector(".job-ai-close-modal")?.addEventListener("click", () => {
            modalEl.style.display = "none";
          });
        }
      } catch (err) {
        const errorMessage = err?.message || String(err);
        if (/extension context invalidated/i.test(errorMessage)) {
          requiresPageReload = true;
          statusEl.className = "job-ai-status error";
          statusEl.textContent = "❌ Расширение перезагрузилось";
          btnText.textContent = "Обновите страницу (F5)";
          modalEl.style.display = "block";
          modalEl.textContent = "Обновите вкладку (F5), затем снова нажмите генерацию. Запрос прервался; текст в поле мог остаться от предыдущей попытки и не является результатом этого запроса.";
        } else {
          statusEl.className = "job-ai-status error";
          statusEl.textContent = "❌ Ошибка расширения";
          btnText.textContent = "Попробовать снова";
          modalEl.style.display = "block";
          modalEl.innerHTML = `<strong>Ошибка:</strong> ${escapeHtml(errorMessage)}`;
        }
      } finally {
        btnGenerate.disabled = requiresPageReload;
      }
    });

    return true;
  }

  /**
   * Injects top banner for questionnaires (Greenhouse / Canonical style)
   */
  function injectTopFormBanner(fields) {
    if (document.querySelector(".job-ai-form-banner")) return;

    const form = document.querySelector("#application_form, form, .application-form") || document.body;
    const banner = document.createElement("div");
    banner.className = "job-ai-form-banner";

    banner.innerHTML = `
      <div class="job-ai-form-banner-header">
        <div class="job-ai-form-banner-title">
          <span>✨</span>
          <span>Job Apply AI Assistant — Анкета работодателя</span>
        </div>
      </div>
      <div class="job-ai-form-banner-body">
        <div class="job-ai-form-banner-desc">
          Обнаружена анкета вакансии. Вы можете в 1 клик заполнить стандартные поля (диплом, школу, согласие на поездки).
        </div>
        <div class="job-ai-form-banner-actions">
          <button type="button" class="job-ai-btn-autofill-all">⚡ Автозаполнить стандартные поля</button>
        </div>
      </div>
      <div class="job-ai-banner-status" style="margin-top: 6px; font-size: 12px; font-weight: 500;"></div>
    `;

    form.parentNode.insertBefore(banner, form);

    const btnAutofill = banner.querySelector(".job-ai-btn-autofill-all");
    const statusEl = banner.querySelector(".job-ai-banner-status");

    btnAutofill.addEventListener("click", async () => {
      btnAutofill.disabled = true;
      const count = await autofillCanonicalStandardFields();
      statusEl.style.color = "#4ade80";
      statusEl.textContent = `✅ Заполнено полей: ${count} (Контакты, LinkedIn, GitHub/Website, Degree, School, Travel, Agreement). Нажмите ✨ на вопросе по тестированию для генерации ответа по опыту.`;
      setTimeout(() => {
        btnAutofill.disabled = false;
      }, 2000);
    });
  }

  /**
   * Safe storage fetch helper to prevent 'Extension context invalidated' errors
   */
  async function getSafeStorage(keys) {
    try {
      if (!chrome.runtime?.id) {
        alert("Расширение Job Apply AI было обновлено в браузере. Пожалуйста, перезагрузите страницу вакансии (нажмите F5).");
        return null;
      }
      return await chrome.storage.sync.get(keys);
    } catch (e) {
      alert("Расширение Job Apply AI было обновлено в браузере. Пожалуйста, перезагрузите страницу вакансии (нажмите F5).");
      return null;
    }
  }

  /**
   * Autofills known standard fields on Canonical/Greenhouse forms
   */
  async function autofillCanonicalStandardFields() {
    const stored = await getSafeStorage([
      "degreeResult",
      "schoolRationale",
      "travelCommitment",
      "candidateLinkedin",
      "candidateGithub",
      "candidatePhone",
      "candidateEmail",
      "candidateCountry",
      "firstName",
      "lastName",
      "candidateLocation"
    ]);

    if (!stored) return 0;

    const defaultDegree = "Bachelor of Engineering (B.E.) in Computer Science, National Technical University of Ukraine 'Kyiv Polytechnic Institute' (NTUU KPI). Degree result: 4.8 out of 5.0 (Grading system: 5-point scale where 5 is Excellent / Equivalent to First-Class Honours / Top 5% of class).";
    const defaultSchool = "I graduated from secondary school in Ukraine with an above-average academic standing, consistently placing in the top 20–25% (upper quartile) of my graduating cohort. Under the Ukrainian national educational grading system, my Certificate of Complete General Secondary Education reflected strong results across STEM disciplines, achieving an overall GPA of 4.3 out of 5.0 (equivalent to B+ / First-Class standing), with top marks in Mathematics, Physics, and native language.\n\nFurthermore, in the nation-wide state matriculation and entrance examinations (DPA / state testing), my scores in Mathematics and Physics ranked in the upper quartile nationally (top 20%). This above-average performance secured my competitive admission into the selective Bachelor of Science in Computer Science program at the National Technical University of Ukraine 'Kyiv Polytechnic Institute' (NTUU KPI) — Ukraine's premier technical university, which admits applicants through a rigorous, high-cut-off national entrance competition.";
    const defaultGithub = stored.candidateGithub || "https://github.com/pegasovich";
    const defaultLinkedin = stored.candidateLinkedin || "https://www.linkedin.com/in/oleg-kryvokobylskyi/";
    const firstName = stored.firstName || "Oleg";
    const lastName = stored.lastName || "Kryvokobylskyi";
    const email = stored.candidateEmail || "pegasovich@gmail.com";
    const phone = stored.candidatePhone || "+353 83 395 9693";
    const country = stored.candidateCountry || "Ireland";
    const locationCity = formatLocationCity(stored.candidateLocation, country);

    let filledCount = 0;

    // 1. Textareas and inputs (skip React-Select combobox inputs; handled in step 3)
    const allInputs = document.querySelectorAll("input, textarea");
    for (const el of allInputs) {
      if (isExcludedAutofillInput(el)) continue;
      const qContext = extractQuestionContext(el).toLowerCase();
      const idOrName = ((el.name || "") + " " + (el.id || "")).toLowerCase();

      // First Name / Preferred First Name
      if (
        qContext.includes("first name") ||
        qContext.includes("given name") ||
        idOrName.includes("first_name") ||
        idOrName.includes("firstname")
      ) {
        setNativeControlValue(el, firstName);
        filledCount++;
        continue;
      }

      // Last Name
      if (
        qContext.includes("last name") ||
        qContext.includes("family name") ||
        qContext.includes("surname") ||
        idOrName.includes("last_name") ||
        idOrName.includes("lastname")
      ) {
        setNativeControlValue(el, lastName);
        filledCount++;
        continue;
      }

      // Email
      if (
        qContext.includes("email") ||
        idOrName.includes("email")
      ) {
        setNativeControlValue(el, email);
        filledCount++;
        continue;
      }

      // Phone (keep full international format, e.g. +353 83 395 9693)
      if (
        (qContext.includes("phone") ||
          qContext.includes("mobile") ||
          qContext.includes("telephone") ||
          idOrName.includes("phone") ||
          idOrName.includes("mobile")) &&
        !qContext.includes("country") &&
        !qContext.includes("dial code") &&
        !qContext.includes("phone code")
      ) {
        setNativeControlValue(el, phone);
        filledCount++;
        continue;
      }

      // Degree result
      if (qContext.includes("degree result") || qContext.includes("bachelor's university degree") || qContext.includes("expected result")) {
        setNativeControlValue(el, stored.degreeResult || defaultDegree);
        filledCount++;
        continue;
      }

      // School rationale
      if (qContext.includes("rationale or evidence") || qContext.includes("high school performance selections") || qContext.includes("high school performance")) {
        setNativeControlValue(el, stored.schoolRationale || defaultSchool);
        filledCount++;
        continue;
      }

      // Website / GitHub
      if (qContext === "website" || qContext.includes("website") || qContext.includes("portfolio") || idOrName.includes("website")) {
        setNativeControlValue(el, defaultGithub);
        filledCount++;
        continue;
      }

      // LinkedIn Profile
      if (qContext.includes("linkedin") || idOrName.includes("linkedin")) {
        setNativeControlValue(el, defaultLinkedin);
        filledCount++;
        continue;
      }

      // School / University input
      if (
        (qContext === "school" || qContext.includes("school") || idOrName.includes("school") || qContext.includes("university")) &&
        !qContext.includes("high school")
      ) {
        if (!el.value) {
          setNativeControlValue(el, "National Technical University of Ukraine 'Kyiv Polytechnic Institute'");
          filledCount++;
        }
        continue;
      }

      // Degree input
      if (
        (qContext === "degree" || idOrName.includes("degree")) &&
        !qContext.includes("degree result") &&
        !qContext.includes("expected result")
      ) {
        if (!el.value) {
          setNativeControlValue(el, "Bachelor's Degree");
          filledCount++;
        }
        continue;
      }

      // Discipline / Major input
      if (
        qContext === "discipline" ||
        qContext.includes("discipline") ||
        qContext.includes("major") ||
        idOrName.includes("discipline") ||
        idOrName.includes("major")
      ) {
        if (!el.value) {
          setNativeControlValue(el, "Computer Science");
          filledCount++;
        }
      }
    }

    // 2. Native <select> dropdowns
    const allSelects = document.querySelectorAll("select");
    for (const sel of allSelects) {
      const qContext = extractQuestionContext(sel).toLowerCase();
      const idOrName = ((sel.name || "") + " " + (sel.id || "")).toLowerCase();
      const matchKeywords = getStandardSelectMatchKeywords(qContext, idOrName, country);
      if (matchKeywords && selectDropdownValue(sel, matchKeywords)) {
        filledCount++;
      }
    }

    // 3. React-Select comboboxes (used by job-boards.greenhouse.io)
    const comboboxInputs = document.querySelectorAll('input[role="combobox"]');
    for (const combo of comboboxInputs) {
      if (combo.disabled || combo.readOnly) continue;
      if (combo.offsetParent === null && combo.offsetHeight === 0) continue;

      const qContext = extractQuestionContext(combo).toLowerCase();
      const idOrName = ((combo.name || "") + " " + (combo.id || "")).toLowerCase();

      if (isLocationCityCombobox(qContext, idOrName)) {
        const selected = await selectReactComboboxOption(combo, [
          locationCity.toLowerCase(),
          "cahersiveen, ireland",
          "cahersiveen, county kerry, ireland",
          "cahersiveen, co. kerry, ireland",
          "cahersiveen"
        ], { searchQuery: locationCity, waitMs: 1500 });
        if (selected) filledCount++;
        continue;
      }

      const matchKeywords = getStandardSelectMatchKeywords(qContext, idOrName, country);
      if (matchKeywords) {
        const selected = await selectReactComboboxOption(combo, matchKeywords);
        if (selected) filledCount++;
      }
    }

    // 4. Radio inputs (in case Voluntary Self-Identification uses radios)
    const allRadios = document.querySelectorAll("input[type='radio']");
    for (const radio of allRadios) {
      const qContext = extractQuestionContext(radio).toLowerCase();
      const parentContext = (radio.closest(".field, .form-group, fieldset")?.innerText || "").toLowerCase();
      const labelText = (radio.labels?.[0]?.innerText || radio.parentElement?.innerText || "").toLowerCase().trim();
      const combinedQ = qContext + " " + parentContext;

      // Hispanic/Latino -> No
      if (combinedQ.includes("hispanic")) {
        if (labelText === "no" || labelText.startsWith("no")) {
          radio.checked = true;
          radio.dispatchEvent(new Event("change", { bubbles: true }));
          radio.dispatchEvent(new Event("click", { bubbles: true }));
          filledCount++;
        }
      }

      // Veteran -> Not a veteran
      if (combinedQ.includes("veteran")) {
        if (labelText.includes("not a protected veteran") || labelText.includes("i am not") || labelText === "no") {
          radio.checked = true;
          radio.dispatchEvent(new Event("change", { bubbles: true }));
          radio.dispatchEvent(new Event("click", { bubbles: true }));
          filledCount++;
        }
      }

      // Gender -> Male
      if (combinedQ.includes("gender")) {
        if (labelText === "male") {
          radio.checked = true;
          radio.dispatchEvent(new Event("change", { bubbles: true }));
          radio.dispatchEvent(new Event("click", { bubbles: true }));
          filledCount++;
        }
      }

      // Disability -> No
      if (combinedQ.includes("disability")) {
        if (labelText.includes("do not have a disability") || labelText.includes("no, i don't") || labelText === "no" || labelText.startsWith("no")) {
          radio.checked = true;
          radio.dispatchEvent(new Event("change", { bubbles: true }));
          radio.dispatchEvent(new Event("click", { bubbles: true }));
          filledCount++;
        }
      }
    }

    return filledCount;
  }

  function isExcludedAutofillInput(el) {
    if (!el || el.disabled || el.readOnly) return true;
    const type = (el.type || "").toLowerCase();
    if (["hidden", "file", "checkbox", "radio", "submit", "button", "reset", "password"].includes(type)) return true;
    if (el.getAttribute?.("role") === "combobox" || el.classList?.contains("select__input")) return true;
    return false;
  }

  function formatLocationCity(rawLocation, country) {
    const raw = String(rawLocation || "").trim();
    if (!raw) return `Cahersiveen, ${country || "Ireland"}`;
    const parts = raw.split(",").map(part => part.trim()).filter(Boolean);
    if (parts.length >= 2) {
      return `${parts[0]}, ${parts[parts.length - 1]}`;
    }
    return raw;
  }

  function isLocationCityCombobox(qContext, idOrName) {
    return (
      qContext.includes("location (city)") ||
      qContext === "location" ||
      idOrName.includes("candidate-location") ||
      idOrName.includes("candidate_location")
    );
  }

  function getStandardSelectMatchKeywords(qContext, idOrName, country = "Ireland") {
    const q = String(qContext || "").toLowerCase();
    const id = String(idOrName || "").toLowerCase();
    const countryLower = String(country || "Ireland").toLowerCase();

    // School / University dropdown
    if (
      (q === "school" || q.includes("school") || id.includes("school") || q.includes("university")) &&
      !q.includes("high school")
    ) {
      return [
        "national technical university of ukraine",
        "kyiv polytechnic institute",
        "ntuu kpi",
        "kpi"
      ];
    }

    // Degree dropdown
    if (
      (q === "degree" || id.includes("degree")) &&
      !q.includes("degree result") &&
      !q.includes("expected result")
    ) {
      return [
        "bachelor's degree",
        "bachelor of science",
        "bachelor of engineering",
        "bachelor",
        "b.s.",
        "b.e."
      ];
    }

    // Discipline / Major dropdown
    if (
      q === "discipline" ||
      q.includes("discipline") ||
      q.includes("major") ||
      id.includes("discipline") ||
      id.includes("major")
    ) {
      return [
        "computer science",
        "software engineering",
        "computer engineering",
        "information technology"
      ];
    }

    // Recruitment Privacy Notice & Policy
    if (
      q.includes("privacy notice") ||
      q.includes("privacy policy") ||
      q.includes("agree to canonical's recruitment")
    ) {
      return ["acknowledge/confirm", "acknowledge", "confirm", "agree", "yes"];
    }

    // Nationality / Please indicate your nationality
    if (q.includes("nationality") || id.includes("nationality")) {
      return ["ukrainian", "ukraine"];
    }

    // Gender / Which gender do you identify as?
    if (q.includes("gender do you identify as") || q === "gender" || id.includes("gender")) {
      return ["male", "man"];
    }

    // Are you Hispanic/Latino? (MUST precede race/ethnicity because some IDs include 'ethnicity')
    if (q.includes("hispanic/latino") || q.includes("hispanic or latino") || q.includes("hispanic")) {
      return ["no", "no, not hispanic or latino", "not hispanic or latino"];
    }

    // Race or ethnicity / Please indicate your race or ethnicity / Please identify your race
    if (
      q.includes("race or ethnicity") ||
      q.includes("identify your race") ||
      /\brace\b/.test(q) ||
      id.includes("race") ||
      id.includes("ethnicity")
    ) {
      return ["white / european", "white (not hispanic or latino)", "white", "european"];
    }

    // Veteran Status
    if (q.includes("veteran status") || q.includes("protected veteran") || q.includes("veteran")) {
      return ["i am not a protected veteran", "not a protected veteran", "not a veteran", "no"];
    }

    // Disability Status
    if (q.includes("disability status") || q.includes("disability")) {
      return [
        "no, i do not have a disability and have not had one in the past",
        "no, i don't have a disability",
        "no, i do not have a disability",
        "no"
      ];
    }

    // In which country do you currently work?
    if (q.includes("currently work") || q.includes("current location")) {
      return [countryLower, "ireland", "irl", "ie"];
    }

    // Country / phone dial code dropdown
    if (q === "country" || q.includes("country") || id.includes("country")) {
      return [`${countryLower} +353`, `${countryLower} (+353)`, countryLower, "ireland", "+353", "irl", "ie"];
    }

    // "During this application process I agree to use only my own words..."
    if (q.includes("use only my own words") || q.includes("disqualify my application") || q.includes("plagiarism")) {
      return ["yes", "да", "agree", "true"];
    }

    // Travel commitment (2-4 times a year, 1-2 weeks)
    if (q.includes("meet in person 2-4 times") || q.includes("international travel") || q.includes("commit to this")) {
      return ["yes", "да", "agree", "true"];
    }

    // High school mathematics performance
    if (q.includes("mathematics at high school") || q.includes("math at high school")) {
      return ["top 25%", "above average (top 20-25%)", "above average (top 25%)", "above average", "top 20%", "top 10%", "top 5%"];
    }

    // High school native language performance
    if (q.includes("native language at high school") || q.includes("language at high school")) {
      return ["top 25%", "above average (top 20-25%)", "above average (top 25%)", "above average", "top 20%", "top 10%", "top 5%"];
    }

    return null;
  }

  function findBestOptionMatch(items, matchKeywords, getText, getValue = () => "") {
    const normalizedKeywords = (matchKeywords || []).map(kw => String(kw || "").toLowerCase().trim()).filter(Boolean);
    if (!normalizedKeywords.length || !items?.length) return null;

    // 1. Exact match by keyword priority (so "white / european" beats "white", "i am not a protected veteran" beats "no")
    for (const kw of normalizedKeywords) {
      const exact = items.find(item => {
        const text = String(getText(item) || "").toLowerCase().trim();
        const val = String(getValue(item) || "").toLowerCase().trim();
        return text === kw || val === kw;
      });
      if (exact) return exact;
    }

    // 2. Starts-with / word-boundary / substring match (avoid matching "ie" inside "vietnam")
    for (const kw of normalizedKeywords) {
      const partial = items.find(item => {
        const text = String(getText(item) || "").toLowerCase().trim();
        if (!text) return false;
        if (kw.length <= 2) {
          return hasWholeKeyword(text, kw);
        }
        return text.includes(kw);
      });
      if (partial) return partial;
    }

    return null;
  }

  function sleep(ms) {
    return new Promise(resolve => setTimeout(resolve, ms));
  }

  function dispatchPointerClick(el) {
    if (!el) return;
    const opts = { bubbles: true, cancelable: true };
    if (typeof PointerEvent === "function") {
      el.dispatchEvent(new PointerEvent("pointerdown", opts));
    }
    el.dispatchEvent(new MouseEvent("mousedown", opts));
    if (typeof PointerEvent === "function") {
      el.dispatchEvent(new PointerEvent("pointerup", opts));
    }
    el.dispatchEvent(new MouseEvent("mouseup", opts));
    if (typeof el.click === "function") el.click();
    else el.dispatchEvent(new MouseEvent("click", opts));
  }

  function getReactSelectOptions(combo) {
    const controlledId = combo.getAttribute?.("aria-controls") || combo.getAttribute?.("aria-owns");
    if (controlledId) {
      const listbox = document.getElementById(controlledId);
      if (listbox) {
        const scoped = Array.from(listbox.querySelectorAll('[role="option"], .select__option'));
        if (scoped.length) return scoped;
      }
    }
    const shell = combo.closest?.(".select-shell, .select, .field, .form-group");
    if (shell) {
      const scoped = Array.from(shell.querySelectorAll('.select__menu [role="option"], .select__option, [role="listbox"] [role="option"]'));
      if (scoped.length) return scoped;
    }
    return Array.from(document.querySelectorAll('.select__menu [role="option"], .select__option'));
  }

  function getReactSelectCurrentValues(combo) {
    const control = combo.closest?.(".select__control");
    if (!control) return [];
    const values = [];
    const single = control.querySelector(".select__single-value");
    if (single?.textContent?.trim()) values.push(single.textContent.trim().toLowerCase());
    control.querySelectorAll(".select__multi-value__label").forEach(node => {
      if (node.textContent?.trim()) values.push(node.textContent.trim().toLowerCase());
    });
    return values;
  }

  function hasMatchingCurrentValue(currentValues, matchKeywords) {
    if (!currentValues?.length) return false;
    return Boolean(findBestOptionMatch(currentValues, matchKeywords, v => v));
  }

  async function selectReactComboboxOption(combo, matchKeywords, options = {}) {
    const currentValues = getReactSelectCurrentValues(combo);
    if (hasMatchingCurrentValue(currentValues, matchKeywords)) {
      return false;
    }

    const control = combo.closest?.(".select__control") || combo;
    const waitMs = options.waitMs || 400;
    const searchQuery = options.searchQuery || "";

    dispatchPointerClick(control);
    if (typeof combo.focus === "function") combo.focus();
    combo.dispatchEvent(new KeyboardEvent("keydown", { key: "ArrowDown", code: "ArrowDown", bubbles: true }));

    let matchedOption = null;
    const startedAt = Date.now();
    let typedSearch = false;

    while (Date.now() - startedAt < waitMs) {
      const visibleOptions = getReactSelectOptions(combo);
      matchedOption = findBestOptionMatch(visibleOptions, matchKeywords, opt => opt.textContent || "");
      if (matchedOption) break;

      if (searchQuery && !typedSearch && Date.now() - startedAt >= 80) {
        setNativeControlValue(combo, searchQuery);
        typedSearch = true;
      }

      await sleep(60);
    }

    if (matchedOption) {
      dispatchPointerClick(matchedOption);
      // Close menu if still open (e.g. multi-select dropdowns like Nationality)
      combo.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", code: "Escape", bubbles: true }));
      return true;
    }

    combo.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", code: "Escape", bubbles: true }));
    return false;
  }

  function selectDropdownValue(selectEl, matchKeywords) {
    const options = Array.from(selectEl.options || []);
    const opt = findBestOptionMatch(options, matchKeywords, item => item.text || "", item => item.value || "");
    if (!opt) return false;

    if (selectEl.multiple) {
      opt.selected = true;
    } else {
      selectEl.value = opt.value;
    }

    // Visual update for Select2 (used by legacy Greenhouse)
    const wrapper = selectEl.closest?.(".field, .form-group, div");
    const rendered = wrapper?.querySelector?.(".select2-selection__rendered, .select2-chosen");
    if (rendered) {
      rendered.textContent = opt.text;
    }

    selectEl.dispatchEvent(new Event("change", { bubbles: true }));
    selectEl.dispatchEvent(new Event("input", { bubbles: true }));
    try {
      const evt = new CustomEvent("select2:select", { bubbles: true });
      selectEl.dispatchEvent(evt);
    } catch (e) {}

    return true;
  }

  function parseQuestionBank(rawText) {
    const entries = [];
    for (const line of String(rawText || "").split(/\r?\n/)) {
      const sepIndex = line.indexOf("::");
      if (sepIndex === -1) continue;
      const label = line.slice(0, sepIndex).trim();
      const answer = line.slice(sepIndex + 2).trim();
      if (!label || !answer) continue;
      entries.push({ label, answer });
      if (entries.length >= 20) break;
    }
    return entries;
  }

  function escapeHtml(text) {
    return String(text || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  if (typeof module !== "undefined" && module.exports) {
    module.exports = {
      isExcludedPersonalField,
      extractQuestionContext,
      classifyFieldType,
      extractJobDetails,
      writeToField,
      formatLocationCity,
      isLocationCityCombobox,
      getStandardSelectMatchKeywords,
      findBestOptionMatch,
      selectDropdownValue,
      parseQuestionBank
    };
  }
})();
