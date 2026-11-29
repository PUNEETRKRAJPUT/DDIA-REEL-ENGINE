"use strict";

const paths = {
  overview: "M3 3h7v7H3zM14 3h7v4h-7zM14 11h7v10h-7zM3 14h7v7H3z",
  curriculum: "M3 4h7a2 2 0 0 1 2 2v15a3 3 0 0 0-3-3H3zM21 4h-7a2 2 0 0 0-2 2v15a3 3 0 0 1 3-3h6z",
  library: "M3 5h18v14H3zM10 9l5 3-5 3z",
  production: "M4 4h16v16H4zM8 8l4 4-4 4m6 0h3",
  review: "M8 4h8v3H8zM8 6H5v15h14V6h-3m-7 8 2 2 4-5",
  usage: "M4 20h16M7 16V9m5 7V4m5 12v-5",
  settings: "M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8zM12 2v3m0 14v3M2 12h3m14 0h3M5 5l2 2m10 10 2 2M5 19l2-2M17 7l2-2",
  arrow: "M5 12h14m-6-6 6 6-6 6",
  play: "M8 5l12 7-12 7z",
  plus: "M12 5v14M5 12h14",
  menu: "M4 6h16M4 12h16M4 18h16",
  search: "M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14zM16 16l5 5",
  alert: "M12 8v5m0 3h.01M3 19h18L12 3z",
  check: "M4 12l5 5L20 6",
  refresh: "M20 11a8 8 0 1 0-2 6m2-11v5h-5",
};
const pages = {
  overview: "Overview", curriculum: "Curriculum", library: "Reel library", production: "Production",
  review: "Review & publishing", usage: "API usage", settings: "Settings", episode: "Episode workspace",
};
const stages = [
  ["planned", "Planned"], ["spec validated", "Validated"], ["rendered", "Rendered"],
  ["reviewed", "Reviewed"], ["approved", "Approved"], ["published", "Published"],
];
const nextReview = {rendered: "reviewed", reviewed: "approved", approved: "published"};
const main = document.querySelector("#main");
const state = {data: null, request: 0, jobs: [], jobStates: new Map(), copy: ""};
const txt = (value) => String(value ?? "").replace(/[&<>"']/g, (char) =>
  ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"})[char]);
const icon = (name) => `<svg class="icon" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${paths[name]}"/></svg>`;
const number = (value) => value == null ? "—" : String(value).padStart(3, "0");
const money = (micro) => micro == null ? "—" : `$${(micro / 1000000).toFixed(6)}`;
const date = (value) => value ? new Intl.DateTimeFormat(undefined, {dateStyle: "medium"}).format(new Date(value)) : "—";
const elapsed = (seconds) => `${Number(seconds ?? 0).toFixed(1)} s`;
const runtime = (seconds) => seconds == null ? "—" : `${Math.floor(seconds / 60)}:${String(Math.floor(seconds % 60)).padStart(2, "0")}`;
const pretty = (value) => String(value ?? "Unavailable").replaceAll("_", " ").replace(/^./, (c) => c.toUpperCase());
const routeFor = (p) => `#/episode/${encodeURIComponent(p.id)}/${encodeURIComponent(p.collection)}`;
const reviewFor = (p) => `#/review/${encodeURIComponent(p.id)}/${encodeURIComponent(p.collection)}`;
const pill = (value) => {
  const style = {rendered: "ready", reviewed: "ready", approved: "green", published: "green", blocked: "warn",
    stale: "warn", Running: "ready", Failed: "warn", Completed: "green", offline: "blue", production: "neutral"}[value] || "neutral";
  return `<span class="status ${style}"><span class="status-dot"></span>${txt(value === "offline" ? "Offline draft" : pretty(value))}</span>`;
};
const empty = (message) => `<p class="empty">${txt(message)}</p>`;
const intro = (title, detail, actions = "") => `<div class="page-title"><div><h1>${txt(title)}</h1><p>${txt(detail)}</p></div>${actions}</div>`;
const link = (href, label, style = "secondary", symbol = "") =>
  `<a class="button ${style}" href="${txt(href)}">${symbol ? icon(symbol) : ""}${txt(label)}</a>`;
const buttons = (package_) => Object.entries({video: "MP4", cover: "Cover", subtitles: "Subtitles"}).map(([key, label]) =>
  package_.assets[key] ? `<a class="button ghost" href="${txt(package_.assets[key])}?download=true" download>${label}</a>` : "").join("");
const textList = (items) => items?.length ? `<ul class="plain-list">${items.map((s) => `<li>${txt(s)}</li>`).join("")}</ul>` : empty("None recorded.");
const safeUrl = (url) => {
  try {
    const parsed = new URL(url);
    return parsed.protocol === "https:" && !parsed.username && !parsed.password ? parsed.href : null;
  } catch { return null; }
};
const external = (url, title) => safeUrl(url)
  ? `<a href="${txt(safeUrl(url))}" target="_blank" rel="noopener noreferrer">${txt(title)}</a>`
  : txt(title);

async function api(path, body) {
  const headers = body === undefined ? {} : {"Content-Type": "application/json", "X-ReelEngine-Intent": "studio"};
  const response = await fetch(path, body === undefined ? {} : {method: "POST", headers, body: JSON.stringify(body)});
  const result = await response.json();
  if (!response.ok) throw new Error(result.detail || "The local request failed.");
  return result;
}

function notice(message) {
  const box = document.querySelector("#notice");
  box.textContent = message;
  box.classList.toggle("visible", Boolean(message));
  clearTimeout(notice.timer);
  if (message) notice.timer = setTimeout(() => box.classList.remove("visible"), 5200);
}

function navigation(page) {
  const active = page === "episode" ? "library" : page;
  const group = (name, items) => `<div class="nav-group"><div class="nav-label">${name}</div>${items.map((key) =>
    `<a href="#/${key}" ${key === active ? 'aria-current="page"' : ""}>${icon(key)}${pages[key]}</a>`).join("")}</div>`;
  document.querySelector("#sidebar").innerHTML = `
    <div class="brand-row">
      <a class="brand" href="#/overview"><img alt="" src="/studio-assets/icon.svg" width="36" height="36">
      <span><strong>ReelEngine</strong><small>STUDIO</small></span></a>
      <button class="menu-toggle" id="menu-toggle" type="button" aria-expanded="false" aria-controls="navigation" aria-label="Show navigation">${icon("menu")}</button>
    </div>
    <nav id="navigation">${group("Workspace", ["overview", "curriculum", "library"])}
      ${group("Workflow", ["production", "review"])}
      ${group("System", ["usage", "settings"])}
    </nav>
    <div class="sidebar-foot"><span class="brand-tick"></span><span>BEYOND / CRUD<small>Educational series</small></span></div>`;
  document.querySelector("#topbar").innerHTML = `<div class="breadcrumb">Workspace <span aria-hidden="true">/</span> <strong>${pages[page]}</strong></div>
    <div class="top-actions"><div class="local"><span></span> On this device</div>
    <button class="icon-button" type="button" aria-label="Refresh workspace" title="Refresh workspace" data-refresh>${icon("refresh")}</button></div>`;
}

function cover(p) {
  return p.assets.cover ? `<img src="${txt(p.assets.cover)}" alt="" loading="lazy" width="1080" height="1920">` :
    `<div class="missing-cover" aria-hidden="true">${icon("library")}</div>`;
}

function preview(p) {
  const track = p.assets.subtitles ? `<track label="English" kind="captions" srclang="en" src="/media/${txt(p.collection)}/${txt(p.id)}/track">` : "";
  return `<video class="portrait" controls playsinline preload="none" aria-label="${txt(p.topic)}"
      ${p.assets.cover ? `poster="${txt(p.assets.cover)}"` : ""}>
      <source src="${txt(p.assets.video)}" type="video/mp4">${track}
      <a href="${txt(p.assets.video)}?download=true">Download video</a>
    </video>`;
}

function pipeline(data) {
  return `<div class="pipeline" aria-label="Current lesson counts by milestone">${stages.map(([status, label]) =>
    `<div><span>${label}</span><strong>${data.counts[status] || 0}</strong></div>`).join("")}</div>`;
}
function failure(data) {
  const f = data.failure;
  if (!f) return "";
  return `<div class="callout"><span class="callout-icon">${icon("alert")}</span><div><strong>MVCC live trial stopped</strong>
    <p>${txt(f.spoken_words)} spoken words against a ${txt(f.minimum_words)}-word minimum. Paid production is paused.</p></div>
    <a class="inline-link" href="#/usage">Usage ${icon("arrow")}</a></div>`;
}

function moduleProgress(data, module) {
  const entries = data.lessons.filter((item) => item.module === module);
  const rendered = entries.filter((item) => item.package).length;
  return {entries, rendered};
}

function overview(data) {
  const current = data.packages.filter((p) => p.current).sort((a, b) => b.modified.localeCompare(a.modified) || b.number - a.number);
  const featured = current[0];
  const recent = current.slice(0, 4);
  const blocked = data.lessons.filter((lesson) => lesson.status === "blocked");
  const activeModules = data.modules.filter((module) => data.lessons.some((lesson) => lesson.module === module.name));
  return intro("Production overview", "Follow drafts from curriculum to manual publication.",
    link("#/production", "New render", "primary", "plus")) + `
    <div class="summary-strip">
      <div class="summary-metric"><span>Curriculum lessons</span><strong>${data.lessons.length}</strong><small>${data.modules.length} learning modules</small></div>
      <div class="summary-metric"><span>Current draft reels</span><strong>${current.length}</strong><small>${current.filter((item) => item.lineage === "offline").length} offline lessons</small></div>
      <div class="summary-metric"><span>API expenditure</span><strong class="amount">${money(data.usage.settled)}</strong><small>${data.usage.available ? `${money(data.usage.reserved)} reserved` : "Ledger unavailable"}</small></div>
      <div class="summary-metric"><span>Production profile</span><strong class="profile">${txt(data.settings.voice.name)}</strong><small>${txt(data.settings.voice.speed)}× · ${txt(data.settings.renderer)} render</small></div>
    </div>
    <div class="overview-grid">
      <div class="overview-left">
        <section class="panel">
          <div class="panel-head"><div><h2>Production pipeline</h2><p>Each lesson appears at its latest recorded stage.</p></div></div>
          ${pipeline(data)}
        </section>
        <section class="panel">
          <div class="panel-head"><h2>Recent renders</h2><a class="inline-link" href="#/library">View library ${icon("arrow")}</a></div>
          ${recent.length ? `<div class="recent-list">${recent.map((p) => `<a class="recent" href="${routeFor(p)}">
            <span class="mini-cover">${cover(p)}</span><span class="recent-title"><strong>${txt(p.topic)}</strong>
            <small>${number(p.number)} · ${txt(p.lineage === "offline" ? "Offline draft" : "Production")}</small></span>
            <span class="recent-date">${date(p.modified)}</span><span class="recent-time">${runtime(p.duration)}</span>
          </a>`).join("")}</div>` : empty("The library will show verified renders here.")}
        </section>
        ${failure(data)}
        ${blocked.length ? `<div class="callout"><span class="callout-icon">${icon("alert")}</span>
          <div><strong>Lesson validation blocked</strong><p>${blocked.map((lesson) => txt(lesson.topic)).join(" · ")}</p></div>
          <a class="inline-link" href="#/production">Production ${icon("arrow")}</a></div>` : ""}
        <section class="panel">
          <div class="panel-head"><div><h2>Module progress</h2><p>Rendered lessons in the sprint roadmap.</p></div><a class="inline-link" href="#/curriculum">All modules ${icon("arrow")}</a></div>
          <div class="progress-list">${activeModules.map(({name}) => {
            const {entries, rendered} = moduleProgress(data, name);
            return `<div class="progress-row"><span>${txt(name)}</span><progress value="${rendered}" max="${entries.length}" aria-label="${txt(name)} rendered lessons"></progress><strong>${rendered}/${entries.length}</strong></div>`;
          }).join("")}</div>
        </section>
      </div>
      <aside class="overview-right">
        ${featured ? `<section class="panel feature">
          <div class="panel-head"><h2>Latest draft</h2>${pill(featured.lineage === "offline" ? "offline" : featured.status)}</div>
          <div class="media-well">${preview(featured)}</div>
          <div class="feature-details"><div class="episode-meta">EPISODE ${number(featured.number)} <span>·</span> ${runtime(featured.duration)}</div>
          <h3>${txt(featured.topic)}</h3>${link(routeFor(featured), "Open episode", "secondary", "arrow")}</div></section>` : ""}
        ${data.next ? `<section class="panel next"><div class="panel-head"><h2>Next uncovered objective</h2></div>
          <div class="panel-body"><a class="inline-link" href="#/episode/${txt(data.next.id)}">${txt(data.next.topic)} ${icon("arrow")}</a>
          <p>${txt(data.next.objective || data.next.module)}</p></div></section>` : ""}
      </aside>
    </div>`;
}

function curriculum(data) {
  const options = data.modules.map((m) => `<option>${txt(m.name)}</option>`).join("");
  return intro("Curriculum", "Browse the sprint roadmap and the broader 14-module learning plan.") + `
    <div class="filter-bar"><label class="search-field">${icon("search")}<span class="sr">Search topics</span>
      <input id="topic-search" type="search" placeholder="Search topics or objectives"></label>
      <label><span class="sr">Module</span><select id="module-filter"><option value="">All modules</option>${options}</select></label>
      <label><span class="sr">Lesson status</span><select id="status-filter"><option value="">All stages</option>
        ${stages.map(([id, label]) => `<option value="${id}">${label}</option>`).join("")}<option value="blocked">Blocked</option></select></label></div>
    ${data.next ? `<div class="callout"><span class="callout-icon">${icon("curriculum")}</span><div><strong>Next uncovered objective</strong>
      <p>${txt(data.next.topic)}</p></div><a class="inline-link" href="#/episode/${txt(data.next.id)}">Open lesson ${icon("arrow")}</a></div>` : ""}
    <div id="module-list" class="module-list"></div>`;
}

function updateCurriculum() {
  const search = document.querySelector("#topic-search").value.trim().toLowerCase();
  const module = document.querySelector("#module-filter").value;
  const status = document.querySelector("#status-filter").value;
  const modules = state.data.modules.filter((m) => !module || module === m.name);
  const html = modules.map((m) => {
    const {entries, rendered} = moduleProgress(state.data, m.name);
    const result = entries.filter((entry) => (!status || status === entry.status)
      && (!search || JSON.stringify([entry.topic, entry.objectives, m.name]).toLowerCase().includes(search)));
    if ((search || status) && !result.length && (status || !JSON.stringify(m).toLowerCase().includes(search))) return "";
    return `<section class="panel module-panel"><div class="panel-head"><div><h2>${txt(m.name)}</h2>
      <p>${txt(m.objective)}</p></div><span class="count-label">${rendered}/${entries.length} sprint renders</span></div>
      <div class="module-prereq"><strong>Prerequisites</strong> ${txt(m.prerequisites)}</div>
      ${result.length ? result.map((entry) => `<a class="lesson-row" href="#/episode/${txt(entry.id)}">
        <span class="mono">${number(entry.number)}</span><span><strong>${txt(entry.topic)}</strong>
        ${entry.objectives[0] ? `<small>${txt(entry.objectives[0])}</small>` : ""}</span>
        ${pill(entry.status)} ${icon("arrow")}</a>`).join("") : empty("No sprint lessons in this module or filter.")}</section>`;
  }).join("");
  document.querySelector("#module-list").innerHTML = html || empty("No lessons or modules match these filters.");
}

function library() {
  return intro("Reel library", "Preview current drafts and find older render packages.") + `
    <div class="filter-bar"><label class="search-field">${icon("search")}<span class="sr">Search reels</span>
    <input id="reel-search" type="search" placeholder="Search by title or episode number"></label>
    <label><span class="sr">Package version</span><select id="lineage-filter">
      <option value="current">Current drafts</option><option value="production">Production packages</option>
      <option value="offline">Offline transaction drafts</option><option value="archive">Older and obsolete versions</option>
      <option value="">All packages</option></select></label></div><div id="reel-grid" class="reel-grid"></div>`;
}
function updateLibrary() {
  const search = document.querySelector("#reel-search").value.toLowerCase().trim();
  const filter = document.querySelector("#lineage-filter").value;
  const items = state.data.packages.filter((p) => {
    const show = filter === "current" ? p.current : filter === "archive" ? !p.current : !filter || p.lineage === filter;
    return show && [p.topic, p.label, number(p.number)].join(" ").toLowerCase().includes(search);
  }).sort((a, b) => (a.number ?? 999) - (b.number ?? 999));
  document.querySelector("#reel-grid").innerHTML = items.map((p) => `<article class="reel-card">
    <a class="reel-art" href="${routeFor(p)}" aria-label="Play ${txt(p.topic)}, ${txt(p.label)}">${cover(p)}
    <span class="play-icon">${icon("play")}</span><span class="duration">${runtime(p.duration)}</span></a>
    <div class="reel-caption"><span class="episode-meta">${number(p.number)} · ${txt(p.lineage === "offline" ? "OFFLINE DRAFT" : p.current ? "PRODUCTION" : "OLDER VERSION")}</span>
      <h2><a href="${routeFor(p)}">${txt(p.topic)}</a></h2>
      <div class="reel-state">${pill(p.status)}<small>${txt(p.label)}</small></div>
    </div></article>`).join("") || empty("No packages match these filters.");
}

function qualityReport(pack) {
  if (!pack?.quality) return empty("No media report for this lesson.");
  const q = pack.quality;
  const alignment = q.subtitle_alignment || {};
  const checks = Object.entries(q.automated_checks || {});
  return `<div class="check-summary">
    <div><small>Media checks</small><strong>${checks.filter(([, ok]) => ok).length}/${checks.length}</strong></div>
    <div><small>Caption cues</small><strong>${txt(q.caption_count ?? "—")}</strong></div>
    <div><small>Word matches</small><strong>${txt(alignment.matched_words ?? "—")}/${txt(alignment.script_words ?? "—")}</strong></div>
  </div><ul class="check-list">${checks.map(([check, ok]) =>
    `<li><span class="${ok ? "success-text" : "warning-text"}">${ok ? icon("check") : icon("alert")}</span>${txt(pretty(check))}</li>`).join("")}</ul>
    <p class="muted">Integrated loudness ${txt(q.integrated_lufs ?? "—")} LUFS · true peak ${txt(q.true_peak_dbtp ?? "—")} dBTP.</p>`;
}

function costReport(pack) {
  if (!pack) return empty("This lesson has no render cost report.");
  const author = pack.authoring?.cost;
  return `<dl class="facts">
    <div><dt>Render API charges</dt><dd>${typeof pack.render_cost?.api_cost_usd === "number" ? `$${pack.render_cost.api_cost_usd.toFixed(6)}` : "Unavailable"}</dd></div>
    <div><dt>Authoring record</dt><dd>${author ? author.mode === "fixture" ? "Offline fixture" : pretty(author.mode) : "Unavailable"}</dd></div>
    <div><dt>Recorded live authoring cost</dt><dd>${money(author?.live_cost_upper_microdollars)}</dd></div>
    <div><dt>Render and audit</dt><dd>${author?.render_seconds == null ? "Unavailable" : elapsed(author.render_seconds)}</dd></div>
    ${(author?.stages || []).map((stage) => `<div><dt>${txt(pretty(stage.stage))} · ${txt(stage.model)} ${txt(stage.effort)}</dt>
      <dd>${money(stage.microdollars)}</dd></div>`).join("")}
  </dl>`;
}

function storyboard(episode) {
  if (!episode) return empty("This lesson has no storyboard yet.");
  const mapVisual = (visual) => {
    if (visual.type === "code") {
      return `<pre class="code"><code>${txt(visual.lines.join("\n"))}</code></pre>`;
    }
    if (visual.type === "flow") {
      return `<div class="beat-objects">${Object.values(visual.nodes).map((node) =>
        `<span>${txt(node.label)} · ${txt(node.value)}</span>`).join("")}</div>
        ${textList((visual.events || []).map((event) => `${event.label} · ${pretty(event.status || (event.drop ? "dropped" : "delivered"))}`))}`;
    }
    if (visual.type === "cards") return textList(visual.cards.map((card) => `${card.label} · ${card.value} · ${card.detail}`));
    return `<p><strong>${txt(visual.prompt)}</strong></p>${textList(visual.choices)}
      ${visual.answer === undefined ? "" : `<p class="success-text">Answer: ${txt(visual.choices[visual.answer])}</p><p>${txt(visual.explanation)}</p>`}`;
  };
  return episode.scenes.map((scene) => `<details class="scene">
    <summary><span class="episode-meta">${txt(scene.label)}</span><strong>${txt(scene.title.replaceAll("\n", " "))}</strong></summary>
    <div class="scene-body">${scene.beats.map((beat) => `<div class="beat"><div class="narration">
      <h3>Narration</h3>${beat.cues.map((cue) => `<p>${txt(cue)}</p>`).join("")}</div>
      <div><h3>${txt(beat.visual.type === "quiz" && beat.visual.answer !== undefined ? "Quiz reveal" : pretty(beat.visual.type))}</h3>
      ${mapVisual(beat.visual)}</div></div>`).join("")}
      <p class="muted">${txt(scene.takeaway)}</p></div></details>`).join("");
}

function references(episode, pack) {
  const entries = episode || pack?.sources;
  if (!entries?.sources) return empty("No technical references recorded.");
  return `<div class="reference-list">${Object.values(entries.sources).map(({title, url}) =>
    `<div>${external(url, title)}</div>`).join("")}</div>
    <ul class="plain-list">${Object.values(entries.claims || {}).map((claim) => `<li>${txt(claim.text)}
      <small>${(claim.sources || []).map((id) => txt(entries.sources[id]?.title || id)).join(" · ")}</small></li>`).join("")}</ul>`;
}
function technicalReview(pack) {
  const review = pack?.technical_review;
  return review ? `<div class="evidence"><strong>Independent technical review</strong>
    <p>${txt(review.example_animation_and_quiz)}</p>${textList(Object.values(review.claim_notes || {}))}</div>` :
    empty("No separate technical review record is available for this rendition.");
}

function reviewHistory(pack) {
  return pack?.milestones?.length ? `<ul class="timeline-list">${pack.milestones.map((record) => `<li>
    <strong>${txt(pretty(record.stage))}</strong> <small>${date(record.recorded_at)}</small>
    <p class="preserve">${txt(record.note)}</p>${record.url ? external(record.url, "Open published reel") : ""}</li>`).join("")}</ul>` :
    empty("No manual milestones recorded for this package.");
}

function workspace(data) {
  const {lesson, episode, package: pack, versions, history} = data;
  state.copy = pack?.caption || "";
  const meta = `${episode ? `Episode ${number(episode.number)} · ` : ""}${lesson.module}`;
  return intro(episode?.topic || pack?.topic || lesson.topic, meta, pack ?
    link(reviewFor(pack), pack.reviewable ? "Open review" : "Review history", "secondary", "review") : "") + `
    ${pack && !pack.spec_matches ? '<div class="callout"><div><strong>Original storyboard unavailable</strong><p>This render was produced from a different spec revision.</p></div></div>' : ""}
    <div class="workspace-grid">
      <div class="workspace-copy">
        <section class="panel"><div class="panel-head"><h2>Learning objectives</h2>${pack ? pill(pack.status) : pill("planned")}</div>
          <div class="panel-body">${episode?.objectives?.length || lesson.objective
            ? textList(episode?.objectives || [lesson.objective])
            : `<p class="muted">No lesson-specific objective recorded.</p><h3>Module objective</h3>
                <p>${txt(state.data.modules.find((module) => module.name === lesson.module)?.objective || "Unavailable")}</p>`}
          ${episode?.prerequisites?.length ? `<h3>Prerequisites</h3>${textList(episode.prerequisites)}` : ""}</div>
        </section>
        <section class="panel"><div class="panel-head"><h2>Storyboard and narration</h2></div>${storyboard(episode)}</section>
        <section class="panel"><div class="panel-head"><h2>Technical claims and sources</h2></div>
          <div class="panel-body">${references(episode, pack)}${technicalReview(pack)}</div></section>
        <section class="panel"><div class="panel-head"><h2>Media quality</h2></div>
          <div class="panel-body">${qualityReport(pack)}</div></section>
        <section class="panel"><div class="panel-head"><h2>Production and authoring costs</h2></div>
          <div class="panel-body">${costReport(pack)}</div></section>
        <section class="panel"><div class="panel-head"><h2>Revision history</h2></div>
          <div class="panel-body">${versions.length ? `<ul class="timeline-list">${versions.map((p) => `<li>
            <a href="${routeFor(p)}">${txt(p.label)}</a> <small>${date(p.modified)} · ${txt(p.status)}</small></li>`).join("")}</ul>` : empty("No render versions yet.")}
            ${history.length ? `<h3>Spec commits</h3><ul class="timeline-list">${history.map((row) =>
              `<li><span class="mono">${txt(row.commit)}</span> ${txt(row.title)} <small>${txt(row.date)}</small></li>`).join("")}</ul>` : ""}</div></section>
      </div>
      <aside class="workspace-media">
        ${pack ? `<section class="panel"><div class="panel-head"><h2>Portrait preview</h2><span class="mono">${runtime(pack.duration)}</span></div>
          <div class="media-well">${preview(pack)}</div><div class="panel-body">
          <div class="button-row">${buttons(pack)}</div>
          ${pack.caption ? '<button class="button secondary copy-button" data-copy type="button">Copy Instagram caption</button>' : ""}
          ${pack.caption ? `<details class="caption-details"><summary>View Instagram caption</summary><p class="preserve">${txt(pack.caption)}</p></details>` : ""}
          </div></section>` : ""}
        ${pack ? `<section class="panel"><div class="panel-head"><h2>Review history</h2></div><div class="panel-body">${reviewHistory(pack)}</div></section>` : ""}
      </aside>
    </div>`;
}

function production(data) {
  return intro("Production", "Validate or render selected production specs with one local worker.") + `
    <div class="production-grid">
    <section class="panel"><div class="panel-head"><h2>Queue a batch</h2></div>
      <form id="queue-form" class="panel-body">
        <fieldset><legend class="sr">Production episodes</legend>${data.lessons.filter((row) => row.production_spec).map((row) =>
          `<label class="check-row"><input type="checkbox" name="episode" value="${txt(row.id)}">
          <span class="mono">${number(row.number)}</span><span>${txt(row.topic)}</span></label>`).join("")}</fieldset>
        <label class="select-all"><input type="checkbox" id="select-all"> Select all production episodes</label>
        <div class="button-row"><button class="button secondary" name="action" value="validate">Validate selection</button>
        <button class="button primary" name="action" value="render">${icon("play")} Render selection</button></div>
        <p class="muted">Studio writes local renders to <code>drafts/studio-production</code>.</p>
        <p id="queue-error" class="form-error" role="alert"></p>
      </form></section>
    <section class="panel"><div class="panel-head"><h2>Job history</h2><span id="active-jobs" class="count-label"></span></div>
      <div id="job-list">${empty("Loading jobs…")}</div></section></div>`;
}
function updateJobs() {
  const container = document.querySelector("#job-list");
  if (!container) return;
  const opened = new Map(Array.from(container.querySelectorAll("details"), (d) => [d.dataset.job, d.open]));
  const focus = document.activeElement;
  const focusedJob = focus?.closest("#job-list") ? focus.closest("details")?.dataset.job : null;
  const type = focus?.matches("[data-cancel]") ? "button" : "summary";
  const pending = state.jobs.filter((job) => ["Queued", "Running", "Cancelling"].includes(job.state)).length;
  document.querySelector("#active-jobs").textContent = pending ? `${pending} active` : "Idle";
  container.innerHTML = state.jobs.length ? state.jobs.map((job, i) => `<details class="job" data-job="${txt(job.id)}"
    ${(opened.get(job.id) ?? i === 0) ? "open" : ""}>
    <summary><span><strong>${txt(pretty(job.action))} · ${job.episodes.length} ${job.episodes.length === 1 ? "episode" : "episodes"}</strong>
    <small>${txt(job.stage)} · ${elapsed(job.elapsed)}</small></span>${pill(job.state)}</summary>
    <div class="job-detail"><p>${job.episodes.map((slug) => txt(state.data.lessons.find((r) => r.id === slug)?.topic || slug)).join(" · ")}</p>
    ${job.error ? `<p class="form-error">${txt(job.error)}</p>` : ""}
    ${job.logs.length ? `<pre class="job-log" tabindex="0" aria-label="Sanitized engine log">${txt(job.logs.join("\n"))}</pre>` : ""}
    ${["Queued", "Running"].includes(job.state) ? `<button type="button" class="button secondary" data-cancel="${txt(job.id)}">Cancel job</button>` : ""}
    </div></details>`).join("") : empty("No Studio jobs yet.");
  if (focusedJob) container.querySelector(`details[data-job="${CSS.escape(focusedJob)}"] ${type}`)?.focus({preventScroll: true});
}

function reviewList(data) {
  const items = data.packages.filter((p) => p.current).sort((a, b) => a.number - b.number);
  return intro("Review & publishing", "Record technical and playback review before approving a draft and logging its manual publication.") + `
    <section class="panel"><div class="panel-head"><h2>Current packages</h2><span class="count-label">${items.length} drafts</span></div>
    ${items.map((p) => `<a class="lesson-row review-row" href="${reviewFor(p)}"><span class="mini-cover">${cover(p)}</span>
    <span><strong>${txt(p.topic)}</strong><small>${number(p.number)} · ${txt(p.lineage === "offline" ? "Offline draft" : p.label)}</small></span>
    ${pill(p.status)}${icon("arrow")}</a>`).join("") || empty("Verified local renders will appear here.")}</section>`;
}
function reviewPage(result) {
  const p = result.package;
  if (!p) return intro("Review unavailable", "This lesson needs a verified local package.");
  const next = p.reviewable ? nextReview[p.status] : null;
  const labels = {reviewed: "Record review", approved: "Record approval", published: "Record publication"};
  return intro(p.topic, `Episode ${number(p.number)} · ${p.label}`, link(routeFor(p), "Open episode", "secondary", "library")) + `
    <div class="review-grid"><section class="panel"><div class="panel-head"><h2>Playback</h2>${pill(p.status)}</div>
      <div class="media-well">${preview(p)}</div><div class="panel-body">${qualityReport(p)}</div></section>
      <div class="workspace-copy">
        <section class="panel"><div class="panel-head"><h2>${next ? labels[next] : "Package milestones"}</h2></div>
        <div class="panel-body">${p.package_sha256 ? `<div class="digest"><span>Verified package</span><code title="${txt(p.package_sha256)}">${txt(p.package_sha256.slice(0, 18))}…</code></div>` : ""}
        ${next ? `<form id="review-form" data-id="${txt(p.id)}" data-collection="${txt(p.collection)}" data-digest="${txt(p.package_sha256)}" data-stage="${next}">
          ${next === "reviewed" ? `<label class="form-field">Technical review<textarea name="technical" required minlength="20" maxlength="1500" rows="4"
            placeholder="Which claims and sources did you check?"></textarea></label>
          <label class="form-field">Playback review<textarea name="playback" required minlength="20" maxlength="1500" rows="4"
            placeholder="What did you verify in audio, captions, and motion?"></textarea></label>` :
          `<label class="form-field">Decision note<textarea name="note" required minlength="20" maxlength="1500" rows="4"></textarea></label>
          ${next === "published" ? '<label class="form-field">Public HTTPS URL<input type="url" required name="url" maxlength="1500" placeholder="https://…"></label><p class="muted">Publish on your platform first. This form records the URL.</p>' : ""}`}
          <button class="button primary" type="submit">${labels[next]}</button><p class="form-error" id="review-error" role="alert"></p></form>` :
          empty(p.status === "published" ? "Publication has been recorded." : "This version is read-only or has stale verification.")}
        </div></section>
        <section class="panel"><div class="panel-head"><h2>Review history</h2></div><div class="panel-body">${reviewHistory(p)}</div></section>
        <section class="panel"><div class="panel-head"><h2>Evidence</h2></div><div class="panel-body">
          ${technicalReview(p)}${references(result.episode, p)}</div></section>
      </div></div>`;
}

function usage(data) {
  const u = data.usage;
  const groups = new Map();
  for (const row of u.rows) {
    const entry = groups.get(row.episode) || {cost: 0, requests: 0};
    entry.cost += row.actual || 0;
    entry.requests += row.state === "Not sent" ? 0 : 1;
    groups.set(row.episode, entry);
  }
  const benchmark = u.benchmark;
  return intro("API usage", "Read-only view of the authoritative local pilot ledger.") + `
    <div class="summary-strip usage-strip">
      <div class="summary-metric"><span>Settled usage</span><strong class="amount">${money(u.settled)}</strong><small>Ledger settlements at verified rates</small></div>
      <div class="summary-metric"><span>Pending reservations</span><strong class="amount">${money(u.reserved)}</strong><small>${u.unresolved ?? "—"} unresolved</small></div>
      <div class="summary-metric"><span>Remaining pilot allowance</span><strong class="amount">${money(u.remaining)}</strong><small>${money(u.pilot_cap)} ledger cap</small></div>
      <div class="summary-metric"><span>Requests</span><strong>${u.request_count ?? "—"}</strong><small>Includes unresolved dispatches</small></div>
    </div>
    ${failure(data)}
    ${benchmark ? `<section class="panel"><div class="panel-head"><div><h2>MVCC model benchmark</h2>
      <p>${txt(benchmark.selected || "Model selection pending")}</p></div><span class="mono">${money(benchmark.settled)}</span></div>
      <div class="table-scroll" tabindex="0" aria-label="Scrollable benchmark results"><table>
        <thead><tr><th scope="col">Model</th><th scope="col">Effort</th><th scope="col">Stage</th>
        <th scope="col">Result</th><th scope="col">Settled</th></tr></thead>
        <tbody>${benchmark.rows.map((row) => `<tr><td>${txt(row.model)}</td><td>${txt(pretty(row.effort))}</td>
        <td>${txt(row.stage.replace(/^Benchmark /, ""))}</td><td>${txt(row.result || row.state)}</td>
        <td class="mono">${money(row.actual)}</td></tr>`).join("")}</tbody></table></div>
        <div class="panel-body"><p>${txt(benchmark.outcome || "Educational review pending.")}</p>
        ${data.packages.some((pack) => pack.id === "mvcc" && pack.collection === "model-benchmark"
          && pack.media_pass && pack.spec_matches)
          ? '<a class="inline-link" href="#/episode/mvcc/model-benchmark">Open benchmark draft</a>' : ""}
        ${benchmark.reserved ? `<p class="muted">${money(benchmark.reserved)} held in the ledger pending reconciliation.</p>` : ""}</div></section>` : ""}
    <section class="panel"><div class="panel-head"><h2>Spend by episode</h2></div><div class="panel-body">
      ${groups.size ? `<dl class="facts">${Array.from(groups, ([id, group]) =>
        `<div><dt>${txt(state.data.lessons.find((r) => r.id === id)?.topic || id)} · ${group.requests} requests</dt>
        <dd class="mono">${money(group.cost)}</dd></div>`).join("")}</dl>` : empty("Ledger data unavailable or empty.")}</div></section>
    <section class="panel"><div class="panel-head"><h2>Request ledger</h2></div>
      <div class="table-scroll" tabindex="0" aria-label="Scrollable request ledger"><table><thead><tr><th scope="col">Episode</th><th scope="col">Stage</th><th scope="col">Input</th><th scope="col">Output</th><th scope="col">Settled</th><th scope="col">State</th></tr></thead>
      <tbody>${u.rows.map((row) => `<tr><td>${txt(state.data.lessons.find((r) => r.id === row.episode)?.topic || row.episode)}</td>
      <td>${txt(row.stage)}</td><td class="mono">${txt(row.input_tokens ?? "—")}</td><td class="mono">${txt(row.output_tokens ?? "—")}</td>
      <td class="mono">${money(row.actual)}</td><td>${txt(row.state)}</td></tr>`).join("")}</tbody></table></div>
      <div class="panel-body"><p>Promotional credit balance is unavailable locally.</p>
      ${u.rows.some((row) => row.stage === "Unattributed") ? '<p class="muted">Stage information is unavailable for some historical requests.</p>' : ""}</div></section>`;
}

function settings(data) {
  const s = data.settings;
  const health = (entries) => `<dl class="facts">${Object.entries(entries).map(([key, available]) =>
    `<div><dt>${txt(key)}</dt><dd class="${available ? "success-text" : "warning-text"}">${available ? "Available" : "Missing"}</dd></div>`).join("")}</dl>`;
  return intro("Settings", "Production configuration and local environment health.") +
    `<div class="settings-grid"><section class="panel"><div class="panel-head"><h2>Production profile</h2></div>
    <div class="panel-body"><dl class="facts">
      <div><dt>Narrator</dt><dd>${txt(s.voice.name)}</dd></div><div><dt>Speed</dt><dd>${txt(s.voice.speed)}×</dd></div>
      <div><dt>Beat gap</dt><dd>${txt(s.voice.gap)} s</dd></div><div><dt>Renderer</dt><dd>${txt(s.renderer)}</dd></div>
      <div><dt>Design</dt><dd>${txt(s.design)}</dd></div>
      ${s.format ? `<div><dt>Export</dt><dd>${txt(s.format.width)} × ${txt(s.format.height)} · ${txt(s.format.fps)} fps</dd></div>
      <div><dt>Caption box</dt><dd>${txt(s.caption_area.slice(2).join(" × "))} design units</dd></div>` : ""}
      <div><dt>Paid authoring in Studio</dt><dd>Disabled</dd></div>
    </dl></div></section>
    <section class="panel"><div class="panel-head"><h2>Local tools</h2></div><div class="panel-body">${health(s.dependencies)}</div></section>
    <section class="panel"><div class="panel-head"><h2>Model files</h2></div><div class="panel-body">${health(s.models)}</div></section>
    <section class="panel"><div class="panel-head"><h2>Current output directories</h2></div><div class="panel-body">
    ${textList(s.outputs)}</div></section></div>`;
}

function currentRoute() {
  const [page = "overview", slug = "", collection = ""] = location.hash.replace(/^#\/?/, "").split("/");
  return [Object.hasOwn(pages, page) ? page : "overview", slug, collection];
}
const regularPages = {overview, curriculum, library, production, usage, settings};
async function renderPage(focus = true) {
  const token = ++state.request;
  const [page, slug, collection] = currentRoute();
  navigation(page);
  document.title = `${pages[page]} · ReelEngine Studio`;
  main.setAttribute("aria-busy", "true");
  try {
    let html;
    if (page === "episode" || (page === "review" && slug)) {
      main.innerHTML = '<div class="page-message">Loading episode…</div>';
      const params = collection ? `?collection=${encodeURIComponent(collection)}` : "";
      const details = await api(`/api/episode/${encodeURIComponent(slug)}${params}`);
      if (token !== state.request) return;
      html = page === "episode" ? workspace(details) : reviewPage(details);
    } else if (page === "review") {
      html = reviewList(state.data);
    } else {
      html = regularPages[page](state.data);
    }
    main.innerHTML = html;
    if (page === "curriculum") updateCurriculum();
    if (page === "library") updateLibrary();
    if (page === "production") updateJobs();
    if (focus) main.focus({preventScroll: true});
    window.scrollTo(0, 0);
  } catch (error) {
    if (token !== state.request) return;
    main.innerHTML = intro("Unable to open this page", error.message, link("#/overview", "Back to overview"));
  } finally {
    if (token === state.request) main.setAttribute("aria-busy", "false");
  }
}

async function refreshJobs() {
  try {
    const jobs = await api("/api/jobs");
    let newlyFinished = false;
    for (const job of jobs) {
      if (["Queued", "Running", "Cancelling"].includes(state.jobStates.get(job.id)) &&
          ["Completed", "Failed", "Cancelled"].includes(job.state)) {
        notice(`${pretty(job.action)} job ${job.state.toLowerCase()}.`);
        newlyFinished = true;
      }
      state.jobStates.set(job.id, job.state);
    }
    if (JSON.stringify(jobs) !== JSON.stringify(state.jobs)) {
      state.jobs = jobs;
      if (currentRoute()[0] === "production") updateJobs();
    }
    if (newlyFinished) state.data = await api("/api/studio");
  } catch (error) {
    if (currentRoute()[0] === "production") notice(error.message);
  }
}
async function poll() {
  await refreshJobs();
  window.setTimeout(poll, 1800);
}

document.addEventListener("click", async (event) => {
  const toggle = event.target.closest("#menu-toggle");
  if (toggle) {
    const open = toggle.getAttribute("aria-expanded") !== "true";
    toggle.setAttribute("aria-expanded", String(open));
    toggle.setAttribute("aria-label", open ? "Hide navigation" : "Show navigation");
    document.querySelector("#sidebar").classList.toggle("nav-open", open);
  }
  const copy = event.target.closest("[data-copy]");
  if (copy) {
    try {
      await navigator.clipboard.writeText(state.copy);
      notice("Instagram caption copied.");
    } catch {
      notice("Clipboard unavailable. Open the caption to copy it manually.");
    }
  }
  const reload = event.target.closest("[data-refresh]");
  if (reload) {
    reload.disabled = true;
    try {
      state.data = await api("/api/studio");
      await renderPage();
      notice("Workspace refreshed.");
    } catch (error) {
      notice(error.message);
    } finally {
      reload.disabled = false;
    }
  }
  const cancel = event.target.closest("[data-cancel]");
  if (cancel) {
    cancel.disabled = true;
    try {
      await api(`/api/jobs/${encodeURIComponent(cancel.dataset.cancel)}/cancel`, {});
      await refreshJobs();
    } catch (error) { notice(error.message); }
    finally { cancel.disabled = false; }
  }
});
document.addEventListener("input", (event) => {
  if (["topic-search", "module-filter", "status-filter"].includes(event.target.id)) updateCurriculum();
  if (["reel-search", "lineage-filter"].includes(event.target.id)) updateLibrary();
  if (event.target.id === "select-all") {
    document.querySelectorAll('input[name="episode"]').forEach((box) => { box.checked = event.target.checked; });
  } else if (event.target.name === "episode") {
    const boxes = Array.from(document.querySelectorAll('input[name="episode"]'));
    const master = document.querySelector("#select-all");
    master.checked = boxes.every((box) => box.checked);
    master.indeterminate = !master.checked && boxes.some((box) => box.checked);
  }
});
document.addEventListener("submit", async (event) => {
  const form = event.target;
  if (!["queue-form", "review-form"].includes(form.id)) return;
  event.preventDefault();
  const fields = new FormData(form);
  form.querySelectorAll("button").forEach((button) => { button.disabled = true; });
  const errorBox = form.querySelector(".form-error");
  errorBox.textContent = "";
  try {
    if (form.id === "queue-form") {
      const episodes = fields.getAll("episode");
      if (!episodes.length) throw new Error("Select at least one production episode.");
      if (!event.submitter) throw new Error("Choose Validate selection or Render selection.");
      await api("/api/jobs", {action: event.submitter.value, episodes});
      await refreshJobs();
      notice("Local job queued.");
    } else {
      const {id, collection, digest, stage} = form.dataset;
      await api(`/api/review/${encodeURIComponent(collection)}/${encodeURIComponent(id)}`,
        {stage, digest, ...Object.fromEntries(fields)});
      state.data = await api("/api/studio");
      await renderPage();
      notice("Milestone recorded for the verified package.");
    }
  } catch (error) {
    errorBox.textContent = error.message;
  } finally {
    form.querySelectorAll("button").forEach((button) => { button.disabled = false; });
  }
});
window.addEventListener("hashchange", () => {
  if (location.hash === "#main") return;
  if (state.data) renderPage();
});
(async () => {
  navigation(currentRoute()[0]);
  try {
    state.data = await api("/api/studio");
    await renderPage(false);
    poll();
  } catch (error) {
    main.innerHTML = intro("Studio data is unavailable", error.message, link("/", "Try again"));
    main.setAttribute("aria-busy", "false");
  }
})();
