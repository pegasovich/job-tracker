(() => {
  "use strict";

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
  const ctx = canvas.getContext("2d");
  const search = document.querySelector("#search");
  const categoryFilters = document.querySelector("#category-filters");
  const listView = document.querySelector("#list-view");
  const emptyState = document.querySelector("#graph-empty");
  const coverageNote = document.querySelector("#coverage-note");
  const tooltip = document.querySelector("#graph-tooltip");
  const detailContent = document.querySelector("#detail-content");
  const importFile = document.querySelector("#import-file");
  const zoomLevel = document.querySelector("#zoom-level");
  const zoomSlider = document.querySelector("#zoom-slider");

  let graphData = null;
  let activeCategory = "all";
  let view = "graph";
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
  const ZOOM_MIN = 0.55;
  const ZOOM_MAX = 5;
  const ZOOM_STEP = 1.15;

  const escapeHtml = (value) => String(value ?? "").replace(/[&<>"']/g, (char) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  })[char]);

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
    const levels = new Set(node.skill.sources.map((source) => source.level));
    if (levels.has("required")) return colors[node.category] || colors.other;
    if (levels.has("preferred")) return "#b59aff";
    return "#e8c276";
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
    const byId = new Map(nodes.map((node) => [node.id, node]));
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
      ctx.globalAlpha = Math.max(.45, Math.min(1, scale + .28));
      ctx.shadowColor = color;
      ctx.shadowBlur = selected || hovered ? 22 : node.type === "category" ? 12 : 7;
      ctx.fill();
      ctx.shadowBlur = 0;
      ctx.globalAlpha = 1;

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
    void byId;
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

  function filteredSkillRows() {
    return visibleSkills().sort((a, b) => b.sourceCount - a.sourceCount || a.name.localeCompare(b.name, "en"));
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
      return `<div class="skill-row" data-skill="${escapeHtml(skill.id)}"><strong><i style="color:${color}">●</i> ${escapeHtml(skill.name)}</strong><span class="skill-frequency">${skill.sourceCount}/${graphData.sources.length}</span><small>${escapeHtml(categoryNames[skill.category] || skill.category)} · ${levelText}</small></div>`;
    }).join("");
    listView.querySelectorAll(".skill-row").forEach((row) => row.addEventListener("click", () => selectSkill(row.dataset.skill)));
  }

  function refreshView() {
    if (!graphData) return;
    renderList();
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

  function selectSkill(id) {
    const skill = graphData.skills.find((item) => item.id === id);
    if (!skill) return;
    selectedNodeId = `skill:${skill.id}`;
    const color = colors[skill.category] || colors.other;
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
    detailContent.innerHTML = `<div class="detail-category"><i style="color:${color}">●</i>${escapeHtml(categoryNames[skill.category] || skill.category)}</div><h2 class="detail-title">${escapeHtml(skill.name)}</h2><div class="detail-frequency"><strong>${skill.sourceCount}</strong><span>of ${graphData.sources.length} vacancies</span></div><div class="detail-levels">${levelChip("required", skill.requiredCount)}${levelChip("preferred", skill.preferredCount)}${levelChip("mentioned", skill.mentionedCount)}</div>${skill.description ? `<p class="detail-description">${escapeHtml(skill.description)}</p>` : ""}<div class="evidence-heading">VACANCY EVIDENCE</div>${sourceCards || `<p class="detail-description">No source linked to this requirement yet.</p>`}`;
    document.querySelector("#detail-index").textContent = `${String(skill.sourceCount).padStart(2, "0")} / ${String(graphData.sources.length).padStart(2, "0")}`;
    refreshView();
  }

  function selectSource(id) {
    const source = graphData.sources.find((item) => item.id === id);
    if (!source) return;
    selectedNodeId = `source:${source.id}`;
    const requirements = source.requirements || [];
    const listingLinks = vacancyLinks(source);
    const jiraRefs = jiraReferences(source);
    const jiraLinks = jiraRefs.filter((item) => item.url).map((item) => `<a class="level-chip mentioned" href="${escapeHtml(item.url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(item.key || "Open Jira")} ↗</a>`).join("");
    const listing = listingLinks.map((item) => `<a class="level-chip required" href="${escapeHtml(item.url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(item.label)} ↗</a>`).join("");
    const items = requirements.map((requirement) => `<article class="evidence-card"><span class="source-badge">${escapeHtml(levelNames[requirement.level] || "Mentioned")}</span><p><strong>${escapeHtml(requirement.name)}</strong>${requirement.evidence ? ` — ${escapeHtml(requirement.evidence)}` : ""}</p></article>`).join("");
    detailContent.innerHTML = `<div class="detail-category"><i style="color:${colors.other}">●</i>VACANCY</div><h2 class="detail-title">${escapeHtml(source.title)}</h2><div class="detail-frequency"><strong>${escapeHtml(source.company)}</strong><span>${escapeHtml(source.location || "")}</span></div><div class="detail-levels">${source.roleType ? `<span class="level-chip mentioned">${escapeHtml(source.roleType)}</span>` : ""}</div><div class="detail-levels">${listing}${jiraLinks}</div><div class="evidence-heading">REQUIREMENTS FROM THIS VACANCY</div>${items}`;
    const jiraKeys = jiraRefs.map((item) => item.key).filter(Boolean);
    document.querySelector("#detail-index").textContent = jiraKeys.length > 1 ? `${jiraKeys[0]} +${jiraKeys.length - 1}` : jiraKeys[0] || "SOURCE";
    refreshView();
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
    canvas.hidden = view !== "graph";
    document.querySelector(".graph-center-label").hidden = view !== "graph";
    document.querySelector(".graph-legend").hidden = view !== "graph";
    listView.hidden = view !== "list";
    stopDraw();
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
        tooltip.textContent = node.type === "skill" ? `${node.label} · ${node.skill.sourceCount} vacancies` : node.type === "source" ? `${node.source.company} · ${node.source.title}` : node.label;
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
  document.querySelector("#zoom-in").addEventListener("click", () => setZoom(zoom * ZOOM_STEP));
  document.querySelector("#zoom-out").addEventListener("click", () => setZoom(zoom / ZOOM_STEP));
  zoomSlider.addEventListener("input", () => setZoom(Number(zoomSlider.value) / 100));
  document.querySelector("#reset-view").addEventListener("click", () => { yaw = -.36; pitch = .18; setZoom(1); });
  if (fullscreenButton) {
    fullscreenButton.addEventListener("click", () => setFullscreen(!graphPanel.classList.contains("is-fullscreen")));
  }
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
  document.querySelectorAll(".check-row input").forEach((input) => input.addEventListener("change", refreshView));
  window.addEventListener("resize", refreshView);
  if (typeof ResizeObserver === "function" && graphStage) {
    new ResizeObserver(() => refreshView()).observe(graphStage);
  }
  window.addEventListener("keydown", (event) => {
    if (event.key === "/" && document.activeElement !== search) { event.preventDefault(); search.focus(); }
    if ((event.key === "f" || event.key === "F") && document.activeElement !== search && !event.ctrlKey && !event.metaKey) {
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
