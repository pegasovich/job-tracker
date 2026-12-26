(() => {
  "use strict";

  const PROGRESS_STORAGE_KEY = "qa_skills_atlas_progress_v1";
  const STATUS_ORDER = ["not_started", "learning", "confident", "skip"];
  const STATUS_LABELS = {
    not_started: "Not started",
    learning: "Learning",
    confident: "Confident",
    skip: "Skip",
  };
  const PROGRESS_COLORS = {
    not_started: "#7f889e",
    learning: "#a99aff",
    confident: "#86edca",
    skip: "#434a5c",
  };

  const colors = {
    testing: "#86edca",
    automation: "#73b9ff",
    languages: "#b59aff",
    api_data: "#5fe0d0",
    delivery: "#ffb47d",
    domains: "#f18fb8",
    collaboration: "#e8c276",
    other: "#b1bdd4",
  };
  const categoryNames = {
    testing: "Testing",
    automation: "Automation",
    languages: "Languages & Code",
    api_data: "API & Data",
    delivery: "CI/CD & Infra",
    domains: "Domains & Products",
    collaboration: "Collaboration",
    other: "Other",
  };
  const categoryIcons = {
    testing: "◉", automation: "⌘", languages: "{ }", api_data: "↔",
    delivery: "⌁", domains: "◌", collaboration: "◎", other: "✳",
  };
  const levelNames = { required: "Required", preferred: "Preferred", mentioned: "Mentioned" };

  const canvas = document.querySelector("#graph-canvas");
  const graphPanel = document.querySelector(".graph-panel");
  const graphStage = document.querySelector("#graph-stage");
  const graphLegend = document.querySelector("#graph-legend");
  const ctx = canvas.getContext("2d");
  const search = document.querySelector("#search");
  const categoryFilters = document.querySelector("#category-filters");
  const statusFilters = document.querySelector("#status-filters");
  const sortSelect = document.querySelector("#sort-select");
  const listView = document.querySelector("#list-view");
  const emptyState = document.querySelector("#graph-empty");
  const coverageNote = document.querySelector("#coverage-note");
  const tooltip = document.querySelector("#graph-tooltip");
  const detailContent = document.querySelector("#detail-content");
  const importFile = document.querySelector("#import-file");
  const importProgressFile = document.querySelector("#import-progress-file");
  const zoomLevel = document.querySelector("#zoom-level");
  const zoomSlider = document.querySelector("#zoom-slider");

  const skillGuides = () => window.QA_SKILL_GUIDES || {};

  let graphData = null;
  let activeCategory = "all";
  let activeStatus = "all";
  let sortMode = "frequency";
  let colorMode = "domain";
  let view = "graph";
  let activeDetailTab = "scope";
  let currentSkillId = "";
  let yaw = -0.36;
  let pitch = 0.18;
  let zoom = 1;
  let pointer = null;
  let dragStart = null;
  let selectedNodeId = "";
  let hoveredNodeId = "";
  let renderedNodes = [];
  let frameHandle = 0;
  let lastDraw = 0;
  let notesSaveTimer = 0;
  const ZOOM_MIN = 0.55;
  const ZOOM_MAX = 5;
  const ZOOM_STEP = 1.15;

  const escapeHtml = (value) => String(value ?? "").replace(/[&<>"']/g, (char) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  })[char]);

  function emptyProgressStore() {
    return { version: 1, skills: {} };
  }

  function sanitizeProgressStore(raw) {
    if (!raw || typeof raw !== "object" || !raw.skills || typeof raw.skills !== "object") {
      return emptyProgressStore();
    }
    const clean = { version: 1, skills: {} };
    for (const [skillId, entry] of Object.entries(raw.skills)) {
      if (!skillId || !entry || typeof entry !== "object") continue;
      const status = STATUS_ORDER.includes(entry.status) ? entry.status : "not_started";
      const checks = {};
      if (entry.checks && typeof entry.checks === "object") {
        for (const [key, val] of Object.entries(entry.checks)) {
          if (val) checks[String(key)] = true;
        }
      }
      const notes = typeof entry.notes === "string" ? entry.notes : "";
      const lastReviewed = typeof entry.lastReviewed === "string" ? entry.lastReviewed : "";
      if (status !== "not_started" || Object.keys(checks).length || notes.trim() || lastReviewed) {
        clean.skills[skillId] = { status, checks, notes, lastReviewed };
      }
    }
    return clean;
  }

  function loadProgress() {
    try {
      const saved = window.localStorage.getItem(PROGRESS_STORAGE_KEY);
      if (!saved) return emptyProgressStore();
      return sanitizeProgressStore(JSON.parse(saved));
    } catch {
      return emptyProgressStore();
    }
  }

  let progressStore = loadProgress();

  function saveProgress() {
    try {
      window.localStorage.setItem(PROGRESS_STORAGE_KEY, JSON.stringify(progressStore));
    } catch {
      /* storage unavailable or quota exceeded */
    }
  }

  function getSkillProgress(skillId) {
    const entry = progressStore.skills[skillId];
    return {
      status: entry && STATUS_ORDER.includes(entry.status) ? entry.status : "not_started",
      checks: entry && entry.checks && typeof entry.checks === "object" ? entry.checks : {},
      notes: entry && typeof entry.notes === "string" ? entry.notes : "",
      lastReviewed: entry && typeof entry.lastReviewed === "string" ? entry.lastReviewed : "",
    };
  }

  function updateSkillProgress(skillId, patch) {
    const current = getSkillProgress(skillId);
    const next = {
      status: patch.status !== undefined ? patch.status : current.status,
      checks: patch.checks !== undefined ? patch.checks : current.checks,
      notes: patch.notes !== undefined ? patch.notes : current.notes,
      lastReviewed: patch.lastReviewed !== undefined ? patch.lastReviewed : current.lastReviewed,
    };
    if (
      next.status === "not_started"
      && !Object.values(next.checks).some(Boolean)
      && !next.notes.trim()
      && !next.lastReviewed
    ) {
      delete progressStore.skills[skillId];
    } else {
      progressStore.skills[skillId] = next;
    }
    saveProgress();
  }

  function getGuide(skill) {
    const catalog = skillGuides();
    const curated = catalog[skill.id];
    if (curated) {
      return {
        summary: curated.summary || skill.description || "",
        mustKnow: Array.isArray(curated.mustKnow) ? curated.mustKnow : [],
        nextLevel: Array.isArray(curated.nextLevel) ? curated.nextLevel : [],
        practice: Array.isArray(curated.practice) ? curated.practice : [],
        resources: Array.isArray(curated.resources) ? curated.resources : [],
        isFallback: false,
      };
    }
    const evidenceBullets = [...new Set(
      (skill.sources || [])
        .map((src) => String(src.evidence || "").trim())
        .filter((text) => text && !/^Listed in the posting|^Mentioned in the posting/i.test(text)),
    )].slice(0, 4);
    return {
      summary: skill.description || `Requirement seen in ${skill.sourceCount} tracked QA/SDET vacancies.`,
      mustKnow: evidenceBullets.length
        ? evidenceBullets
        : [`Core fundamentals and practical usage of ${skill.name}`],
      nextLevel: [`Explain trade-offs and real-world debugging patterns for ${skill.name}`],
      practice: [`Build a concise example or test checklist demonstrating ${skill.name}`],
      resources: [],
      isFallback: true,
    };
  }

  function guideItems(guide) {
    const items = [];
    guide.mustKnow.forEach((text, idx) => items.push({ key: `m${idx}`, section: "mustKnow", text }));
    guide.nextLevel.forEach((text, idx) => items.push({ key: `n${idx}`, section: "nextLevel", text }));
    guide.practice.forEach((text, idx) => items.push({ key: `p${idx}`, section: "practice", text }));
    return items;
  }

  function skillProgressStats(skill) {
    const entry = getSkillProgress(skill.id);
    const guide = getGuide(skill);
    const items = guideItems(guide);
    const total = items.length;
    const done = items.filter((item) => Boolean(entry.checks[item.key])).length;
    const pct = entry.status === "confident"
      ? 100
      : total ? Math.round((done / total) * 100) : 0;
    return { status: entry.status, done, total, pct, hasNotes: Boolean(entry.notes.trim()) };
  }

  function pairedSkills(skill) {
    if (!graphData) return [];
    const targetIds = new Set((skill.sources || []).map((source) => source.id));
    if (!targetIds.size) return [];
    const scores = [];
    for (const other of graphData.skills) {
      if (other.id === skill.id) continue;
      let shared = 0;
      for (const src of other.sources || []) {
        if (targetIds.has(src.id)) shared += 1;
      }
      if (shared > 0) scores.push({ skill: other, shared });
    }
    scores.sort((a, b) => b.shared - a.shared || b.skill.sourceCount - a.skill.sourceCount);
    return scores.slice(0, 6);
  }

  function hash(value) {
    let result = 2166136261;
    for (const char of String(value)) result = Math.imul(result ^ char.charCodeAt(0), 16777619);
    return result >>> 0;
  }

  function seeded(value) {
    let seed = hash(value) || 1;
    return () => {
      seed = (seed * 1664525 + 1013904223) >>> 0;
      return seed / 4294967296;
    };
  }

  function currentLevels() {
    return new Set([...document.querySelectorAll(".check-row input:checked")].map((input) => input.value));
  }

  function visibleSkills() {
    if (!graphData) return [];
    const query = search.value.trim().toLocaleLowerCase();
    const levels = currentLevels();
    return graphData.skills.filter((skill) => {
      if (activeCategory !== "all" && skill.category !== activeCategory) return false;
      if (activeStatus !== "all" && getSkillProgress(skill.id).status !== activeStatus) return false;
      if (query && !`${skill.name} ${categoryNames[skill.category] || ""}`.toLocaleLowerCase().includes(query)) return false;
      return skill.sources.some((source) => levels.has(source.level));
    });
  }

  function visibleSources(skills) {
    const ids = new Set(skills.flatMap((skill) => skill.sources.map((source) => source.id)));
    return graphData.sources.filter((source) => ids.has(source.id));
  }

  function nodeColor(node) {
    if (node.type === "source") return colors.other;
    if (node.type === "category") return colors[node.category] || colors.other;
    if (colorMode === "progress") {
      const status = getSkillProgress(node.skill.id).status;
      return PROGRESS_COLORS[status] || PROGRESS_COLORS.not_started;
    }
    const levels = new Set(node.skill.sources.map((source) => source.level));
    if (levels.has("required")) return colors[node.category] || colors.other;
    if (levels.has("preferred")) return "#b59aff";
    return "#e8c276";
  }

  function updateLegend() {
    if (!graphLegend) return;
    if (colorMode === "progress") {
      graphLegend.innerHTML = [
        `<span><i class="legend-swatch confident"></i>Confident</span>`,
        `<span><i class="legend-swatch learning"></i>Learning</span>`,
        `<span><i class="legend-swatch not-started"></i>Not started</span>`,
        `<span><i class="legend-swatch skip"></i>Skip</span>`,
      ].join("");
    } else {
      graphLegend.innerHTML = [
        `<span><i class="legend-swatch must"></i>Required</span>`,
        `<span><i class="legend-swatch nice"></i>Preferred</span>`,
        `<span><i class="legend-swatch source"></i>Vacancy</span>`,
      ].join("");
    }
  }

  function layoutNodes(skills, sources) {
    const activeCategories = [...new Set(skills.map((skill) => skill.category))];
    const categoryNodes = activeCategories.map((category, index) => {
      const angle = (Math.PI * 2 * index) / Math.max(activeCategories.length, 1) - Math.PI / 2;
      return {
        id: `category:${category}`, type: "category", category, label: categoryNames[category] || category,
        x: Math.cos(angle) * 112, y: Math.sin(angle) * 89, z: (index % 2 ? 40 : -40), size: 7,
      };
    });
    const categoryById = new Map(categoryNodes.map((node) => [node.category, node]));
    const skillNodes = skills.map((skill) => {
      const center = categoryById.get(skill.category) || { x: 0, y: 0, z: 0 };
      const rand = seeded(skill.id);
      const theta = rand() * Math.PI * 2;
      const phi = Math.acos(2 * rand() - 1);
      const radius = 30 + rand() * 62;
      return {
        id: `skill:${skill.id}`, type: "skill", category: skill.category, label: skill.name, skill,
        x: center.x + radius * Math.sin(phi) * Math.cos(theta),
        y: center.y + radius * Math.sin(phi) * Math.sin(theta),
        z: center.z + radius * Math.cos(phi),
        size: Math.min(10, 4 + Math.sqrt(skill.sourceCount) * 1.8),
      };
    });
    const sourceNodes = sources.map((source, index) => {
      const angle = (Math.PI * 2 * index) / Math.max(sources.length, 1) + 0.4;
      const rand = seeded(source.id);
      const cardKeys = Array.isArray(source.jiraKeys) && source.jiraKeys.length
        ? source.jiraKeys : source.jiraKey ? [source.jiraKey] : [];
      return {
        id: `source:${source.id}`, type: "source", source, category: "other",
        label: cardKeys.length > 1 ? `${cardKeys[0]} +${cardKeys.length - 1}` : cardKeys[0] || source.company,
        x: Math.cos(angle) * (210 + rand() * 12),
        y: Math.sin(angle) * (155 + rand() * 18),
        z: (rand() - 0.5) * 150,
        size: 4.2,
      };
    });
    const nodes = [...categoryNodes, ...skillNodes, ...sourceNodes];
    const links = [];
    for (const skillNode of skillNodes) {
      links.push({ source: `category:${skillNode.category}`, target: skillNode.id, type: "category", weight: skillNode.skill.sourceCount });
      for (const source of skillNode.skill.sources) {
        links.push({ source: skillNode.id, target: `source:${source.id}`, type: source.level, weight: 1 });
      }
    }
    return { nodes, links };
  }

  function viewportScale(width, height) {
    return Math.max(0.85, Math.min(width / 520, height / 410));
  }

  function project(node, width, height) {
    const cy = Math.cos(yaw), sy = Math.sin(yaw);
    const cp = Math.cos(pitch), sp = Math.sin(pitch);
    const rx = node.x * cy - node.z * sy;
    const rz = node.x * sy + node.z * cy;
    const ry = node.y * cp - rz * sp;
    const z = node.y * sp + rz * cp;
    const perspective = 460 / (460 + z);
    const fitScale = viewportScale(width, height);
    const totalScale = perspective * fitScale * zoom;
    return {
      x: width / 2 + rx * totalScale,
      y: height / 2 + ry * totalScale,
      scale: totalScale,
      perspectiveScale: perspective,
      z,
    };
  }

  function draw(now = 0) {
    if (!graphData || view !== "graph") return;
    frameHandle = requestAnimationFrame(draw);
    if (now - lastDraw < 28) return;
    lastDraw = now;
    const bounds = canvas.getBoundingClientRect();
    const width = bounds.width, height = bounds.height;
    if (!width || !height) return;
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    if (canvas.width !== Math.round(width * dpr) || canvas.height !== Math.round(height * dpr)) {
      canvas.width = Math.round(width * dpr);
      canvas.height = Math.round(height * dpr);
    }
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, width, height);

    const skills = visibleSkills();
    const sources = visibleSources(skills);
    const { nodes, links } = layoutNodes(skills, sources);
    renderedNodes = nodes.map((node) => ({ ...node, projected: project(node, width, height) }));
    const projectedById = new Map(renderedNodes.map((node) => [node.id, node]));

    for (const link of links) {
      const a = projectedById.get(link.source), b = projectedById.get(link.target);
      if (!a || !b) continue;
      const color = link.type === "required" ? "134,237,202" : link.type === "preferred" ? "169,154,255" : link.type === "mentioned" ? "232,194,118" : "132,146,180";
      const alpha = link.type === "category" ? .08 + Math.min(link.weight, 8) * .012 : .12;
      ctx.beginPath();
      ctx.moveTo(a.projected.x, a.projected.y);
      ctx.lineTo(b.projected.x, b.projected.y);
      ctx.strokeStyle = `rgba(${color},${alpha * Math.min(a.projected.perspectiveScale, b.projected.perspectiveScale)})`;
      ctx.lineWidth = link.type === "category" ? 1 : .75;
      ctx.stroke();
    }

    const ordered = [...renderedNodes].sort((a, b) => b.projected.z - a.projected.z);
    const topSkillIds = new Set([...skills].sort((a, b) => b.sourceCount - a.sourceCount).slice(0, 10).map((skill) => `skill:${skill.id}`));
    for (const node of ordered) {
      const { x, y, scale } = node.projected;
      const radius = Math.max(2.2, node.size * scale);
      const color = nodeColor(node);
      const selected = node.id === selectedNodeId;
      const hovered = node.id === hoveredNodeId;
      ctx.beginPath();
      ctx.arc(x, y, radius + (selected ? 3 : hovered ? 1.8 : 0), 0, Math.PI * 2);
      ctx.fillStyle = `${color}19`;
      ctx.fill();
      ctx.beginPath();
      ctx.arc(x, y, radius, 0, Math.PI * 2);
      ctx.fillStyle = color;
      const dimSkip = colorMode === "progress" && node.type === "skill" && getSkillProgress(node.skill.id).status === "skip";
      ctx.globalAlpha = dimSkip ? 0.35 : Math.max(.45, Math.min(1, scale + .28));
      ctx.shadowColor = color;
      ctx.shadowBlur = selected || hovered ? 22 : node.type === "category" ? 12 : 7;
      ctx.fill();
      ctx.shadowBlur = 0;
      ctx.globalAlpha = 1;

      if (colorMode === "progress" && node.type === "skill") {
        const stats = skillProgressStats(node.skill);
        if (stats.pct > 0 && stats.status !== "skip") {
          ctx.beginPath();
          ctx.arc(x, y, radius + 2.2, -Math.PI / 2, -Math.PI / 2 + (Math.PI * 2 * stats.pct) / 100);
          ctx.strokeStyle = stats.status === "confident" ? "#86edca" : "#cfc6ff";
          ctx.lineWidth = 1.6;
          ctx.stroke();
        }
      }

      const showLabel = selected || hovered || node.type === "category" || (node.type === "skill" && topSkillIds.has(node.id));
      if (showLabel) {
        const labelScale = Math.min(1.65, Math.sqrt(Math.max(1, scale)));
        const labelSize = node.type === "source" ? 9 : 10;
        const labelFont = node.type === "source" || node.type === "category" ? "'DM Mono', monospace" : "'DM Sans', sans-serif";
        ctx.font = `${Math.round(labelSize * labelScale)}px ${labelFont}`;
        ctx.textAlign = "center";
        ctx.textBaseline = "top";
        ctx.fillStyle = node.type === "category" ? "rgba(218,224,242,.70)" : node.type === "source" ? "rgba(255,194,143,.88)" : "rgba(234,239,250,.91)";
        ctx.fillText(node.label, x, y + radius + 5, 130 * labelScale);
      }
    }
    document.querySelector("#visible-count").textContent = String(skills.length);
    document.querySelector("#graph-summary").textContent = `${nodes.length} nodes · ${links.length} links`;
  }

  function stopDraw() {
    if (frameHandle) cancelAnimationFrame(frameHandle);
    frameHandle = 0;
  }

  function updateStats() {
    const sources = graphData?.sources || [];
    const skills = graphData?.skills || [];
    document.querySelector("#stat-vacancies").textContent = String(sources.length);
    document.querySelector("#stat-skills").textContent = String(skills.length);
    document.querySelector("#stat-required").textContent = String(skills.filter((skill) => skill.requiredCount > 0).length);
    document.querySelector("#stat-sources").textContent = String(new Set(sources.map((source) => source.sourceType || "vacancy")).size);
    const confidentCount = skills.filter((skill) => getSkillProgress(skill.id).status === "confident").length;
    const learningCount = skills.filter((skill) => getSkillProgress(skill.id).status === "learning").length;
    document.querySelector("#stat-ready").textContent = `${confidentCount}`;
    const readyLabel = document.querySelector("#stat-ready-label");
    if (readyLabel) {
      readyLabel.textContent = learningCount ? `confident · ${learningCount} learning` : `of ${skills.length} confident`;
    }
    const date = graphData?.meta?.generatedAt;
    document.querySelector("#updated-at").textContent = date ? `updated ${date}` : `${sources.length} vacancies loaded`;
  }

  function renderCategories() {
    const counts = new Map();
    for (const skill of graphData.skills) counts.set(skill.category, (counts.get(skill.category) || 0) + 1);
    const categories = [...counts.keys()].sort((a, b) => (categoryNames[a] || a).localeCompare(categoryNames[b] || b, "en"));
    const allButton = `<button class="category-button ${activeCategory === "all" ? "selected" : ""}" data-category="all"><span class="category-icon" style="background:rgba(134,237,202,.10);color:var(--mint)">✳</span><span>All skills</span><span class="category-count">${graphData.skills.length}</span></button>`;
    const buttons = categories.map((category) => {
      const color = colors[category] || colors.other;
      return `<button class="category-button ${activeCategory === category ? "selected" : ""}" data-category="${escapeHtml(category)}"><span class="category-icon" style="background:${color}19;color:${color}">${categoryIcons[category] || "✳"}</span><span>${escapeHtml(categoryNames[category] || category)}</span><span class="category-count">${counts.get(category)}</span></button>`;
    });
    categoryFilters.innerHTML = allButton + buttons.join("");
    categoryFilters.querySelectorAll("button").forEach((button) => button.addEventListener("click", () => {
      activeCategory = button.dataset.category;
      selectedNodeId = "";
      renderCategories();
      refreshView();
    }));
  }

  function renderStatusFilters() {
    if (!statusFilters || !graphData) return;
    const counts = { all: graphData.skills.length, not_started: 0, learning: 0, confident: 0, skip: 0 };
    for (const skill of graphData.skills) {
      const st = getSkillProgress(skill.id).status;
      counts[st] = (counts[st] || 0) + 1;
    }
    const items = [
      { key: "all", label: "All statuses", dot: "" },
      ...STATUS_ORDER.map((key) => ({ key, label: STATUS_LABELS[key], dot: key })),
    ];
    statusFilters.innerHTML = items.map((item) => {
      const dot = item.dot ? `<i class="status-dot ${item.dot}"></i>` : `<i class="status-dot" style="background:rgba(134,237,202,.35)"></i>`;
      return `<button type="button" class="status-filter-btn ${activeStatus === item.key ? "selected" : ""}" data-status="${item.key}">${dot}<span>${escapeHtml(item.label)}</span><span class="category-count">${counts[item.key] || 0}</span></button>`;
    }).join("");
    statusFilters.querySelectorAll("button").forEach((button) => button.addEventListener("click", () => {
      activeStatus = button.dataset.status;
      renderStatusFilters();
      refreshView();
    }));
  }

  function priorityGapScore(skill) {
    const stats = skillProgressStats(skill);
    if (stats.status === "confident" || stats.status === "skip") return -1;
    const remaining = Math.max(0.15, (100 - stats.pct) / 100);
    return (skill.sourceCount + skill.requiredCount * 1.6) * remaining;
  }

  function filteredSkillRows() {
    const rows = [...visibleSkills()];
    if (sortMode === "name") {
      return rows.sort((a, b) => a.name.localeCompare(b.name, "en"));
    }
    if (sortMode === "priority") {
      return rows.sort((a, b) => priorityGapScore(b) - priorityGapScore(a) || b.sourceCount - a.sourceCount || a.name.localeCompare(b.name, "en"));
    }
    if (sortMode === "lowest") {
      return rows.sort((a, b) => skillProgressStats(a).pct - skillProgressStats(b).pct || b.sourceCount - a.sourceCount);
    }
    return rows.sort((a, b) => b.sourceCount - a.sourceCount || a.name.localeCompare(b.name, "en"));
  }

  function renderList() {
    const skills = filteredSkillRows();
    if (!skills.length) {
      listView.innerHTML = `<div class="list-empty">No requirements match these filters.</div>`;
      return;
    }
    listView.innerHTML = skills.map((skill) => {
      const color = colors[skill.category] || colors.other;
      const levelText = skill.requiredCount ? "required" : skill.preferredCount ? "preferred" : "mentioned";
      const stats = skillProgressStats(skill);
      const barClass = stats.status === "learning" ? "learning" : "";
      const notesMark = stats.hasNotes ? " · notes" : "";
      return `<div class="skill-row" data-skill="${escapeHtml(skill.id)}">
        <div class="skill-row-title"><i class="status-dot ${stats.status}" title="${escapeHtml(STATUS_LABELS[stats.status])}"></i><strong><i style="color:${color}">●</i> ${escapeHtml(skill.name)}</strong></div>
        <div class="skill-row-meta">${escapeHtml(categoryNames[skill.category] || skill.category)} · ${levelText} · ${escapeHtml(STATUS_LABELS[stats.status])}${notesMark}</div>
        <div class="skill-row-right">
          <span class="skill-frequency">${skill.sourceCount}/${graphData.sources.length}</span>
          <div class="mini-progress" title="${stats.done}/${stats.total} topics checked"><div class="mini-progress-fill ${barClass}" style="width:${stats.pct}%"></div></div>
          <span class="mini-progress-label">${stats.pct}%</span>
        </div>
      </div>`;
    }).join("");
    listView.querySelectorAll(".skill-row").forEach((row) => row.addEventListener("click", () => selectSkill(row.dataset.skill)));
  }

  function refreshView() {
    if (!graphData) return;
    updateStats();
    renderStatusFilters();
    renderList();
    document.querySelector("#visible-count").textContent = String(visibleSkills().length);
    if (view === "graph") {
      stopDraw();
      draw();
    }
  }

  function setZoom(nextZoom) {
    zoom = Math.round(Math.max(ZOOM_MIN, Math.min(ZOOM_MAX, nextZoom)) * 100) / 100;
    zoomLevel.value = `${Math.round(zoom * 100)}%`;
    zoomLevel.textContent = zoomLevel.value;
    zoomSlider.value = String(Math.round(zoom * 100));
    zoomSlider.setAttribute("aria-valuetext", zoomLevel.value);
    refreshView();
  }

  function levelChip(level, count) {
    return count ? `<span class="level-chip ${level}">${escapeHtml(levelNames[level])} · ${count}</span>` : "";
  }

  function safeLink(url) {
    try { const parsed = new URL(url); return ["http:", "https:"].includes(parsed.protocol) ? parsed.href : ""; }
    catch { return ""; }
  }

  function vacancyLinks(source) {
    const raw = Array.isArray(source.sourceLinks) && source.sourceLinks.length
      ? source.sourceLinks
      : [{ url: source.url || "", label: source.sourceType || "Vacancy" }];
    const seen = new Set();
    return raw.map((item) => ({
      url: safeLink(typeof item === "string" ? item : item.url || ""),
      label: String(typeof item === "string" ? source.sourceType || "Vacancy" : item.label || source.sourceType || "Vacancy"),
    })).filter((item) => item.url && !seen.has(item.url) && seen.add(item.url));
  }

  function jiraReferences(source) {
    const refs = Array.isArray(source.jiraRefs) && source.jiraRefs.length
      ? source.jiraRefs
      : source.jiraKey || source.jiraUrl ? [{ key: source.jiraKey || "", url: source.jiraUrl || "" }] : [];
    return refs.map((item) => ({ key: String(item.key || ""), url: safeLink(item.url || "") }));
  }

  function renderChecklistSection(title, items, checks) {
    if (!items.length) return "";
    const doneCount = items.filter((item) => Boolean(checks[item.key])).length;
    const rows = items.map((item) => {
      const checked = Boolean(checks[item.key]);
      return `<label class="scope-item ${checked ? "checked" : ""}" data-check-key="${escapeHtml(item.key)}">
        <input type="checkbox" ${checked ? "checked" : ""} data-check-key="${escapeHtml(item.key)}">
        <span class="scope-check"></span>
        <span class="scope-text">${escapeHtml(item.text)}</span>
      </label>`;
    }).join("");
    return `<div class="scope-section"><div class="scope-heading"><span>${escapeHtml(title)}</span><span>${doneCount}/${items.length}</span></div><div class="scope-list">${rows}</div></div>`;
  }

  function selectSkill(id, options = {}) {
    const skill = graphData.skills.find((item) => item.id === id);
    if (!skill) return;
    const preserveScroll = options.preserveScroll ? detailContent.scrollTop : 0;
    currentSkillId = skill.id;
    selectedNodeId = `skill:${skill.id}`;
    const color = colors[skill.category] || colors.other;
    const guide = getGuide(skill);
    const items = guideItems(guide);
    const entry = getSkillProgress(skill.id);
    const stats = skillProgressStats(skill);

    const statusPillsHtml = STATUS_ORDER.map((status) => (
      `<button type="button" class="status-pill ${status} ${entry.status === status ? "active" : ""}" data-set-status="${status}">${escapeHtml(STATUS_LABELS[status])}</button>`
    )).join("");

    const mustItems = items.filter((i) => i.section === "mustKnow");
    const nextItems = items.filter((i) => i.section === "nextLevel");
    const pracItems = items.filter((i) => i.section === "practice");

    const resourcesHtml = guide.resources
      .map((res) => ({ label: String(res.label || "Reference"), url: safeLink(res.url || "") }))
      .filter((res) => res.url)
      .map((res) => `<a class="resource-link" href="${escapeHtml(res.url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(res.label)} ↗</a>`)
      .join("");

    const paired = pairedSkills(skill);
    const pairedHtml = paired.length
      ? `<div class="scope-section"><div class="scope-heading"><span>OFTEN PAIRED WITH</span><span>co-occurrence</span></div><div class="paired-chips">${paired.map((item) => `<button type="button" class="paired-chip" data-open-skill="${escapeHtml(item.skill.id)}">${escapeHtml(item.skill.name)} <small>${item.shared}</small></button>`).join("")}</div></div>`
      : "";

    const linkedVacancies = skill.sources
      .map((source) => {
        const vacancy = graphData.sources.find((item) => item.id === source.id);
        if (!vacancy) return null;
        const jiraRefs = jiraReferences(vacancy);
        const label = jiraRefs.map((item) => item.key).filter(Boolean)[0] || vacancy.company;
        return { id: vacancy.id, label, level: source.level };
      })
      .filter(Boolean);
    const previewVacancies = linkedVacancies.slice(0, 6);
    const remainingVacancies = Math.max(0, linkedVacancies.length - previewVacancies.length);
    const vacancyPreviewHtml = linkedVacancies.length
      ? `<div class="vacancy-preview">
          <div class="vacancy-preview-list">
            ${previewVacancies.map((v) => `<button type="button" class="vacancy-chip ${escapeHtml(v.level)}" data-open-source="${escapeHtml(v.id)}">${escapeHtml(v.label)}</button>`).join("")}
            ${remainingVacancies > 0 ? `<button type="button" class="vacancy-chip more" data-detail-tab="evidence">+${remainingVacancies} more →</button>` : `<button type="button" class="vacancy-chip more" data-detail-tab="evidence">Evidence →</button>`}
          </div>
        </div>`
      : "";

    const scopeBody = `
      <p class="detail-description">${escapeHtml(guide.summary)}</p>
      ${guide.isFallback ? `<p class="detail-description" style="opacity:.7;font-size:10px">Auto-derived scope from vacancy evidence.</p>` : ""}
      ${renderChecklistSection("MUST KNOW", mustItems, entry.checks)}
      ${renderChecklistSection("NEXT LEVEL", nextItems, entry.checks)}
      ${renderChecklistSection("PRACTICE TASK", pracItems, entry.checks)}
      ${resourcesHtml ? `<div class="scope-section"><div class="scope-heading"><span>REFERENCES</span></div><div class="resource-links">${resourcesHtml}</div></div>` : ""}
      ${pairedHtml}
    `;

    const sourceCards = skill.sources.map((source) => {
      const vacancy = graphData.sources.find((item) => item.id === source.id);
      if (!vacancy) return "";
      const listingLinks = vacancyLinks(vacancy);
      const jiraRefs = jiraReferences(vacancy);
      const sourceLabel = jiraRefs.map((item) => item.key).filter(Boolean).join(" · ") || vacancy.company;
      const jiraLinks = jiraRefs.filter((item) => item.url).map((item) => `<a href="${escapeHtml(item.url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(item.key || "Jira")} ↗</a>`).join(" ");
      const postingLinks = listingLinks.map((item) => `<a href="${escapeHtml(item.url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(item.label)} ↗</a>`).join(" ");
      return `<article class="evidence-card"><span class="source-badge">${escapeHtml(levelNames[source.level] || "Mentioned")} · ${escapeHtml(sourceLabel)}</span><p>${escapeHtml(source.evidence || "")}</p>${postingLinks}${jiraLinks ? ` ${jiraLinks}` : ""}</article>`;
    }).join("");
    const evidenceBody = sourceCards || `<p class="detail-description">No source linked to this requirement yet.</p>`;

    const notesBody = `
      <p class="detail-description">Personal notes, interview examples, links to your repos, or questions to review. Saved privately in this browser.</p>
      <textarea id="skill-notes" class="notes-area" placeholder="Write notes, key answers, commands, or links...">${escapeHtml(entry.notes)}</textarea>
      <div class="notes-meta">
        <span id="notes-save-status">Saved locally</span>
        <span>${entry.lastReviewed ? `Last reviewed: ${escapeHtml(entry.lastReviewed)}` : "Not reviewed yet"}</span>
      </div>
      <div class="notes-actions">
        <button type="button" id="mark-reviewed-btn" class="ghost-button">✓ Mark reviewed today</button>
        <button type="button" id="reset-skill-btn" class="ghost-button danger">Reset skill progress</button>
      </div>
    `;

    const tabContent = activeDetailTab === "evidence" ? evidenceBody : activeDetailTab === "notes" ? notesBody : scopeBody;

    detailContent.innerHTML = `
      <div class="detail-category"><i style="color:${color}">●</i>${escapeHtml(categoryNames[skill.category] || skill.category)}</div>
      <h2 class="detail-title">${escapeHtml(skill.name)}</h2>
      <div class="detail-frequency"><strong>${skill.sourceCount}</strong><span>of ${graphData.sources.length} vacancies</span><button type="button" class="inline-evidence-link" data-detail-tab="evidence">View evidence →</button></div>
      <div class="detail-levels">${levelChip("required", skill.requiredCount)}${levelChip("preferred", skill.preferredCount)}${levelChip("mentioned", skill.mentionedCount)}</div>
      ${vacancyPreviewHtml}
      <div class="progress-card">
        <div class="progress-card-top">
          <span class="progress-label">LEARNING PROGRESS</span>
          <span class="progress-pct">${stats.done}/${stats.total} · ${stats.pct}%</span>
        </div>
        <div class="status-pills">${statusPillsHtml}</div>
        <div class="progress-bar"><div class="progress-bar-fill" style="width:${stats.pct}%"></div></div>
      </div>
      <div class="detail-tabs" role="tablist" aria-label="Skill details">
        <button type="button" class="detail-tab ${activeDetailTab === "scope" ? "active" : ""}" data-detail-tab="scope">Scope <span class="detail-tab-badge">${stats.done}/${stats.total}</span></button>
        <button type="button" class="detail-tab ${activeDetailTab === "evidence" ? "active" : ""}" data-detail-tab="evidence">Evidence <span class="detail-tab-badge">${skill.sourceCount}</span></button>
        <button type="button" class="detail-tab ${activeDetailTab === "notes" ? "active" : ""}" data-detail-tab="notes">Notes${stats.hasNotes ? `<span class="detail-tab-badge">●</span>` : ""}</button>
      </div>
      ${tabContent}
    `;

    document.querySelector("#detail-index").textContent = `${String(skill.sourceCount).padStart(2, "0")} / ${String(graphData.sources.length).padStart(2, "0")}`;

    detailContent.querySelectorAll("[data-set-status]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const nextStatus = btn.dataset.setStatus;
        updateSkillProgress(skill.id, { status: nextStatus });
        selectSkill(skill.id, { preserveScroll: true });
      });
    });

    detailContent.querySelectorAll("[data-detail-tab]").forEach((btn) => {
      btn.addEventListener("click", () => {
        activeDetailTab = btn.dataset.detailTab;
        selectSkill(skill.id);
      });
    });

    detailContent.querySelectorAll("input[data-check-key]").forEach((input) => {
      input.addEventListener("change", () => {
        const cur = getSkillProgress(skill.id);
        const nextChecks = { ...cur.checks };
        if (input.checked) nextChecks[input.dataset.checkKey] = true;
        else delete nextChecks[input.dataset.checkKey];
        const doneAfter = items.filter((item) => Boolean(nextChecks[item.key])).length;
        let nextStatus = cur.status;
        if (doneAfter > 0 && cur.status === "not_started") nextStatus = "learning";
        else if (doneAfter === 0 && cur.status === "learning") nextStatus = "not_started";
        updateSkillProgress(skill.id, { checks: nextChecks, status: nextStatus });
        selectSkill(skill.id, { preserveScroll: true });
      });
    });

    detailContent.querySelectorAll("[data-open-skill]").forEach((btn) => {
      btn.addEventListener("click", () => selectSkill(btn.dataset.openSkill));
    });

    detailContent.querySelectorAll("[data-open-source]").forEach((btn) => {
      btn.addEventListener("click", () => selectSource(btn.dataset.openSource));
    });

    const notesArea = detailContent.querySelector("#skill-notes");
    if (notesArea) {
      notesArea.addEventListener("input", () => {
        const statusEl = detailContent.querySelector("#notes-save-status");
        if (statusEl) statusEl.textContent = "Saving…";
        window.clearTimeout(notesSaveTimer);
        notesSaveTimer = window.setTimeout(() => {
          updateSkillProgress(skill.id, { notes: notesArea.value });
          if (statusEl) statusEl.textContent = "Saved locally";
          renderList();
        }, 250);
      });
    }

    const reviewBtn = detailContent.querySelector("#mark-reviewed-btn");
    if (reviewBtn) {
      reviewBtn.addEventListener("click", () => {
        const today = new Date().toISOString().slice(0, 10);
        updateSkillProgress(skill.id, { lastReviewed: today });
        selectSkill(skill.id, { preserveScroll: true });
      });
    }

    const resetBtn = detailContent.querySelector("#reset-skill-btn");
    if (resetBtn) {
      resetBtn.addEventListener("click", () => {
        delete progressStore.skills[skill.id];
        saveProgress();
        selectSkill(skill.id);
      });
    }

    if (options.preserveScroll) detailContent.scrollTop = preserveScroll;
    else detailContent.scrollTop = 0;

    refreshView();
  }

  function selectSource(id) {
    const source = graphData.sources.find((item) => item.id === id);
    if (!source) return;
    currentSkillId = "";
    selectedNodeId = `source:${source.id}`;
    const requirements = source.requirements || [];
    const listingLinks = vacancyLinks(source);
    const jiraRefs = jiraReferences(source);
    const jiraLinks = jiraRefs.filter((item) => item.url).map((item) => `<a class="level-chip mentioned" href="${escapeHtml(item.url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(item.key || "Open Jira")} ↗</a>`).join("");
    const listing = listingLinks.map((item) => `<a class="level-chip required" href="${escapeHtml(item.url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(item.label)} ↗</a>`).join("");
    const items = requirements.map((requirement) => `<article class="evidence-card" style="cursor:pointer" data-open-skill="${escapeHtml(requirement.id)}"><span class="source-badge">${escapeHtml(levelNames[requirement.level] || "Mentioned")}</span><p><strong>${escapeHtml(requirement.name)}</strong>${requirement.evidence ? ` — ${escapeHtml(requirement.evidence)}` : ""}</p></article>`).join("");
    detailContent.innerHTML = `<div class="detail-category"><i style="color:${colors.other}">●</i>VACANCY</div><h2 class="detail-title">${escapeHtml(source.title)}</h2><div class="detail-frequency"><strong>${escapeHtml(source.company)}</strong><span>${escapeHtml(source.location || "")}</span></div><div class="detail-levels">${source.roleType ? `<span class="level-chip mentioned">${escapeHtml(source.roleType)}</span>` : ""}</div><div class="detail-levels">${listing}${jiraLinks}</div><div class="evidence-heading">REQUIREMENTS FROM THIS VACANCY</div>${items}`;
    detailContent.querySelectorAll("[data-open-skill]").forEach((card) => card.addEventListener("click", () => selectSkill(card.dataset.openSkill)));
    const jiraKeys = jiraRefs.map((item) => item.key).filter(Boolean);
    document.querySelector("#detail-index").textContent = jiraKeys.length > 1 ? `${jiraKeys[0]} +${jiraKeys.length - 1}` : jiraKeys[0] || "SOURCE";
    refreshView();
  }

  function exportProgress() {
    const payload = JSON.stringify({
      version: 1,
      exportedAt: new Date().toISOString(),
      skills: progressStore.skills,
    }, null, 2);
    const blob = new Blob([payload], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `qa-skills-progress-${new Date().toISOString().slice(0, 10)}.json`;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
  }

  async function importProgress(file) {
    const parsed = JSON.parse(await file.text());
    if (!parsed || typeof parsed !== "object" || !parsed.skills || typeof parsed.skills !== "object") {
      throw new Error("Progress JSON must contain a skills object.");
    }
    progressStore = sanitizeProgressStore(parsed);
    saveProgress();
    if (currentSkillId && graphData) selectSkill(currentSkillId, { preserveScroll: true });
    else refreshView();
  }

  function nearestNode(x, y) {
    let result = null, distance = 24;
    for (const node of renderedNodes) {
      const dx = node.projected.x - x, dy = node.projected.y - y;
      const d = Math.hypot(dx, dy);
      if (d < distance) { result = node; distance = d; }
    }
    return result;
  }

  function showNode(node) {
    if (!node) return;
    if (node.type === "skill") selectSkill(node.skill.id);
    if (node.type === "source") selectSource(node.source.id);
    if (node.type === "category") {
      activeCategory = node.category;
      renderCategories();
      refreshView();
    }
  }

  function validateData(data) {
    if (!data || !Array.isArray(data.sources) || !Array.isArray(data.skills)) throw new Error("JSON must contain sources and skills arrays.");
    if (data.skills.some((skill) => !skill.id || !skill.name || !Array.isArray(skill.sources))) throw new Error("Data contains a skill missing id, name, or sources.");
    return data;
  }

  function loadData(data) {
    graphData = validateData(data);
    emptyState.hidden = graphData.sources.length > 0 && graphData.skills.length > 0;
    updateStats();
    renderCategories();
    renderStatusFilters();
    updateLegend();
    if (!graphData.sources.length || !graphData.skills.length) {
      document.querySelector("#graph-summary").textContent = "Add vacancies and requirements";
      return;
    }
    refreshView();
    const coverage = graphData.meta?.coverageNote || "";
    coverageNote.textContent = coverage;
    coverageNote.hidden = !coverage;
  }

  function setView(nextView) {
    view = nextView;
    const graphTab = document.querySelector("#graph-tab"), listTab = document.querySelector("#list-tab");
    graphTab.classList.toggle("active", view === "graph");
    listTab.classList.toggle("active", view === "list");
    graphTab.setAttribute("aria-selected", String(view === "graph"));
    listTab.setAttribute("aria-selected", String(view === "list"));
    graphStage.hidden = view !== "graph";
    canvas.hidden = view !== "graph";
    document.querySelector(".graph-center-label").hidden = view !== "graph";
    graphLegend.hidden = view !== "graph";
    listView.hidden = view !== "list";
    graphPanel?.classList.toggle("is-list-view", view === "list");
    stopDraw();
    refreshView();
  }

  function setColorMode(mode) {
    colorMode = mode === "progress" ? "progress" : "domain";
    document.querySelector("#color-domain").classList.toggle("active", colorMode === "domain");
    document.querySelector("#color-progress").classList.toggle("active", colorMode === "progress");
    updateLegend();
    refreshView();
  }

  canvas.addEventListener("pointerdown", (event) => {
    const rect = canvas.getBoundingClientRect();
    pointer = { x: event.clientX - rect.left, y: event.clientY - rect.top };
    dragStart = { x: event.clientX, y: event.clientY, yaw, pitch, moved: false };
    canvas.setPointerCapture(event.pointerId);
    canvas.classList.add("dragging");
  });
  canvas.addEventListener("pointermove", (event) => {
    const rect = canvas.getBoundingClientRect();
    pointer = { x: event.clientX - rect.left, y: event.clientY - rect.top };
    if (dragStart && event.buttons) {
      const dx = event.clientX - dragStart.x, dy = event.clientY - dragStart.y;
      if (Math.abs(dx) + Math.abs(dy) > 3) dragStart.moved = true;
      yaw = dragStart.yaw + dx * .006;
      pitch = Math.max(-1.25, Math.min(1.25, dragStart.pitch + dy * .006));
      hoveredNodeId = "";
      tooltip.hidden = true;
    } else {
      const node = nearestNode(pointer.x, pointer.y);
      hoveredNodeId = node?.id || "";
      canvas.style.cursor = node ? "pointer" : "grab";
      if (node) {
        if (node.type === "skill") {
          const stats = skillProgressStats(node.skill);
          tooltip.textContent = `${node.label} · ${node.skill.sourceCount} vacancies · ${STATUS_LABELS[stats.status]} (${stats.pct}%)`;
        } else if (node.type === "source") {
          tooltip.textContent = `${node.source.company} · ${node.source.title}`;
        } else {
          tooltip.textContent = node.label;
        }
        tooltip.hidden = false;
        tooltip.style.left = `${Math.min(pointer.x + 14, rect.width - 230)}px`;
        tooltip.style.top = `${Math.max(8, pointer.y - 20)}px`;
      } else tooltip.hidden = true;
    }
  });
  canvas.addEventListener("pointerup", (event) => {
    if (!dragStart) return;
    if (!dragStart.moved) showNode(nearestNode(pointer?.x ?? 0, pointer?.y ?? 0));
    dragStart = null;
    canvas.classList.remove("dragging");
    try { canvas.releasePointerCapture(event.pointerId); } catch { /* pointer capture already released */ }
  });
  canvas.addEventListener("pointercancel", () => { dragStart = null; canvas.classList.remove("dragging"); });
  canvas.addEventListener("wheel", (event) => {
    event.preventDefault();
    setZoom(zoom * (event.deltaY < 0 ? ZOOM_STEP : 1 / ZOOM_STEP));
  }, { passive: false });

  const fullscreenButton = document.querySelector("#toggle-fullscreen");
  function setFullscreen(enabled) {
    if (!graphPanel) return;
    graphPanel.classList.toggle("is-fullscreen", enabled);
    if (fullscreenButton) {
      fullscreenButton.setAttribute("aria-pressed", String(enabled));
      fullscreenButton.title = enabled ? "Exit fullscreen (Esc)" : "Fullscreen (F)";
    }
    refreshView();
  }

  document.querySelector("#graph-tab").addEventListener("click", () => setView("graph"));
  document.querySelector("#list-tab").addEventListener("click", () => setView("list"));
  document.querySelector("#color-domain").addEventListener("click", () => setColorMode("domain"));
  document.querySelector("#color-progress").addEventListener("click", () => setColorMode("progress"));
  document.querySelector("#zoom-in").addEventListener("click", () => setZoom(zoom * ZOOM_STEP));
  document.querySelector("#zoom-out").addEventListener("click", () => setZoom(zoom / ZOOM_STEP));
  zoomSlider.addEventListener("input", () => setZoom(Number(zoomSlider.value) / 100));
  document.querySelector("#reset-view").addEventListener("click", () => { yaw = -.36; pitch = .18; setZoom(1); });
  if (fullscreenButton) {
    fullscreenButton.addEventListener("click", () => setFullscreen(!graphPanel.classList.contains("is-fullscreen")));
  }
  document.querySelector("#export-progress-button").addEventListener("click", exportProgress);
  document.querySelector("#import-progress-button").addEventListener("click", () => importProgressFile.click());
  importProgressFile.addEventListener("change", async () => {
    const file = importProgressFile.files?.[0];
    if (!file) return;
    try { await importProgress(file); }
    catch (error) { window.alert(`Failed to import progress: ${error.message}`); }
    importProgressFile.value = "";
  });
  document.querySelector("#import-button").addEventListener("click", () => importFile.click());
  document.querySelector("#empty-import").addEventListener("click", () => importFile.click());
  importFile.addEventListener("change", async () => {
    const file = importFile.files?.[0];
    if (!file) return;
    try { loadData(JSON.parse(await file.text())); }
    catch (error) { window.alert(`Failed to load database: ${error.message}`); }
    importFile.value = "";
  });
  search.addEventListener("input", refreshView);
  sortSelect.addEventListener("change", () => {
    sortMode = sortSelect.value;
    renderList();
  });
  document.querySelectorAll(".check-row input").forEach((input) => input.addEventListener("change", refreshView));
  window.addEventListener("resize", refreshView);
  if (typeof ResizeObserver === "function" && graphStage) {
    new ResizeObserver(() => refreshView()).observe(graphStage);
  }
  window.addEventListener("keydown", (event) => {
    const tag = (document.activeElement?.tagName || "").toLowerCase();
    const isTyping = tag === "input" || tag === "textarea" || tag === "select";
    if (event.key === "/" && !isTyping) { event.preventDefault(); search.focus(); }
    if ((event.key === "f" || event.key === "F") && !isTyping && !event.ctrlKey && !event.metaKey) {
      setFullscreen(!graphPanel.classList.contains("is-fullscreen"));
    }
    if (event.key === "Escape") {
      if (document.activeElement === search) { search.value = ""; refreshView(); }
      else if (graphPanel?.classList.contains("is-fullscreen")) { setFullscreen(false); }
    }
  });

  fetch("./data/graph.json", { cache: "no-store" })
    .then((response) => { if (!response.ok) throw new Error("graph.json not found"); return response.json(); })
    .then(loadData)
    .catch(() => {
      emptyState.hidden = false;
      document.querySelector("#stat-vacancies").textContent = "—";
      document.querySelector("#stat-skills").textContent = "—";
      document.querySelector("#stat-required").textContent = "—";
      document.querySelector("#stat-sources").textContent = "—";
      document.querySelector("#visible-count").textContent = "0";
    });
})();
