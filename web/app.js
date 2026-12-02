/* ==========================================================================
   THE LOOP — single-file SPA. No build step, no framework, no CDN.
   Sections: state · utils · api · router · shell · views · palette · capture
   ========================================================================== */
"use strict";

/* ------------------------------------------------------------------ state */
const S = {
  boot: null,
  route: { name: "home", params: new URLSearchParams() },
  open: new Set(JSON.parse(localStorage.getItem("loop.open") || "[]")),
  deck: null,
  notes: {
    q: "", kind: "", tag: "", pinned: false, course: "", session: "",
    activeId: null, view: "edit", flush: null, list: [], tags: [],
  },
  timer: { id: null, left: 0, total: 0, running: false },
  assess: null,
  onSpace: null,
  onComplete: null,
  onPrev: null,
  onNext: null,
  noteCache: new Map(),
};

const $ = (sel, root = document) => root.querySelector(sel);
const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));
const view = () => document.getElementById("view");

const ESC = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ESC[c]);

function icon(name, cls = "") {
  return `<svg class="i ${cls}" aria-hidden="true"><use href="#i-${name}"/></svg>`;
}

function fmtMin(m) {
  m = Number(m) || 0;
  if (m < 60) return `${m} min`;
  const h = Math.floor(m / 60), r = m % 60;
  return r ? `${h} h ${r} min` : `${h} h`;
}

function fmtHours(mins) {
  const h = mins / 60;
  return h >= 10 ? `${Math.round(h)} h` : `${h.toFixed(1).replace(/\.0$/, "")} h`;
}

function pct(a, b) { return b ? Math.round((a / b) * 100) : 0; }
function clampPct(n) { return Math.max(0, Math.min(100, n)); }

function relTime(iso) {
  if (!iso) return "";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "";
  const diff = Date.now() - d.getTime();
  const min = Math.floor(diff / 60000);
  if (min < 1) return "now";
  if (min < 60) return `${min}m`;
  const h = Math.floor(min / 60);
  if (h < 24) return `${h}h`;
  const days = Math.floor(h / 24);
  if (days === 1) return "Yesterday";
  if (days < 7) return `${days}d`;
  return d.toLocaleDateString(undefined, { month: "short", day: "numeric" });
}

function todayStr() {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}

function ring(p, size = 40, cls = "") {
  const n = clampPct(Number(p) || 0);
  const r = (size - 3) / 2;
  const c = 2 * Math.PI * r;
  return `<span class="ring ${cls}" style="width:${size}px;height:${size}px">
    <svg width="${size}" height="${size}" viewBox="0 0 ${size} ${size}" aria-hidden="true">
      <circle class="track" cx="${size / 2}" cy="${size / 2}" r="${r}" fill="none" stroke-width="3"/>
      <circle class="fill" cx="${size / 2}" cy="${size / 2}" r="${r}" fill="none" stroke-width="3"
        stroke-dasharray="${c.toFixed(2)}" stroke-dashoffset="${(c * (1 - n / 100)).toFixed(2)}"/>
    </svg><span class="pct">${Math.round(n)}%</span></span>`;
}

function applyAccent(hex) {
  document.documentElement.style.setProperty("--accent", hex || "#ffc45c");
}

function toast(msg, action) {
  const el = document.getElementById("toast");
  el.innerHTML = `<span>${esc(msg)}</span>${action ? `<button class="action" id="toast-action">${esc(action.label)}</button>` : ""}`;
  el.classList.add("show");
  clearTimeout(toast._t);
  if (action) $("#toast-action").addEventListener("click", () => { el.classList.remove("show"); action.run(); });
  toast._t = setTimeout(() => el.classList.remove("show"), action ? 5200 : 2600);
}

/* -------------------------------------------------------------------- api */
async function api(path, opts = {}) {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...opts,
  });
  if (!res.ok) {
    let detail = res.statusText;
    try { detail = (await res.json()).detail || detail; } catch { /* noop */ }
    throw new Error(detail);
  }
  const ct = res.headers.get("content-type") || "";
  return ct.includes("json") ? res.json() : res.text();
}

async function ensureBoot(force = false) {
  if (!S.boot || force) S.boot = await api("/api/bootstrap");
  return S.boot;
}

async function refreshShell() {
  await ensureBoot(true);
  renderSidebar();
  renderTopbar();
}

/* ------------------------------------------------------------------ model */
const allCourses = () => (S.boot ? S.boot.courses : []);
const courseBySlug = (slug) => allCourses().find((c) => c.slug === slug);
const flat = (course) => (course ? course.weeks.flatMap((w) => w.sessions.map((s) => ({ ...s, week: w }))) : []);
const sessionIn = (course, slug) => flat(course).find((s) => s.slug === slug);

function doneMinutes(course) {
  return flat(course).filter((s) => s.done).reduce((n, s) => n + (Number(s.minutes) || 0), 0);
}

function nextUp() {
  const cs = allCourses();
  if (!cs.length) return null;
  const active = cs.find((c) => c.status === "active" && c.totals.done < c.totals.sessions)
    || cs.find((c) => c.totals.done < c.totals.sessions)
    || cs[0];
  const fs = flat(active);
  const s = fs.find((x) => !x.done) || fs[fs.length - 1];
  return s ? { course: active, session: s } : null;
}

function nodeDone(n) {
  if (n.course && n.session) {
    const c = courseBySlug(n.course);
    const s = c && sessionIn(c, n.session);
    if (s) return !!s.done;
  }
  return n.status === "done";
}

function roadmapStats(r) {
  let total = 0, done = 0, ms = 0;
  for (const m of r.milestones || []) {
    ms++;
    for (const n of m.nodes || []) { total++; if (nodeDone(n)) done++; }
  }
  return { total, done, ms };
}

function sessionLabel(courseSlug, sessionSlug) {
  const c = courseBySlug(courseSlug);
  const s = c && sessionIn(c, sessionSlug);
  return s ? { course: c, session: s } : null;
}

/* ---------------------------------------------------------------- router */
function parseHash() {
  const raw = location.hash.replace(/^#/, "") || "/";
  const [pathPart, queryPart] = raw.split("?");
  const p = pathPart.split("/").filter(Boolean);
  const params = new URLSearchParams(queryPart || "");
  const r = { name: "home", params };
  if (!p.length) return r;
  if (p[0] === "c" && p[1]) {
    r.course = decodeURIComponent(p[1]);
    if (p[2] === "s" && p[3]) { r.name = "session"; r.session = decodeURIComponent(p[3]); }
    else if (p[2] === "deck") { r.name = "deck"; }
    else if (p[2] === "assess" && p[3]) { r.name = "assess"; r.id = decodeURIComponent(p[3]); }
    else if (p[2] === "problems") {
      if (p[3]) { r.name = "problem"; r.problem = decodeURIComponent(p[3]); }
      else r.name = "problems";
    }
    else { r.name = "course"; }
    return r;
  }
  if (p[0] === "notes") {
    if (p[1]) { r.name = "note"; r.id = Number(p[1]); }
    else r.name = "notes";
    return r;
  }
  if (p[0] === "roadmaps") return { ...r, name: "roadmaps" };
  if (p[0] === "tracks") return { ...r, name: "tracks" };
  if (p[0] === "r" && p[1]) return { ...r, name: "roadmap", id: Number(p[1]) };
  if (p[0] === "stats") return { ...r, name: "stats" };
  if (p[0] === "settings") return { ...r, name: "settings" };
  return r;
}

function go(hash) {
  if (location.hash === hash) route();
  else location.hash = hash;
}

async function route() {
  const r = parseHash();
  S.route = r;
  document.title = "The Loop";
  document.body.classList.remove("drawer-open");
  document.getElementById("scrim").hidden = true;
  if (S.timer.id) { clearInterval(S.timer.id); S.timer.id = null; S.timer.running = false; }
  if (S.assess && S.assess.timer) { clearInterval(S.assess.timer); S.assess.timer = null; }
  S.assess = null;
  S.onSpace = S.onComplete = S.onPrev = S.onNext = null;

  if (S.notes.flush) {
    const f = S.notes.flush;
    S.notes.flush = null;
    try { await f(); } catch { /* keep text; user can retry */ }
  }

  applyAccent("#ffc45c");
  view().className = "view";
  view().innerHTML = skeleton();
  try {
    await ensureBoot();
    renderSidebar();
    renderTopbar();
    switch (r.name) {
      case "course": await viewCourse(r.course); break;
      case "session": await viewSession(r.course, r.session); break;
      case "deck": await viewDeck(r.course); break;
      case "assess": await viewAssess(r.course, r.id); break;
      case "problems": await viewProblems(r.course); break;
      case "problem": await viewProblem(r.course, r.problem); break;
      case "notes":
      case "note": await viewNotes(r); break;
      case "roadmaps": await viewRoadmaps(); break;
      case "tracks": await viewTracks(); break;
      case "roadmap": await viewRoadmap(r.id); break;
      case "stats": await viewStats(); break;
      case "settings": await viewSettings(); break;
      default: await viewHome();
    }
  } catch (err) {
    console.error(err);
    view().innerHTML = `<div class="empty"><h2>That didn't load.</h2>
      <p>${esc(err.message || "Unknown error")}</p>
      <a class="btn" href="#/">Back home</a></div>`;
    toast(err.message || "Request failed");
  }
  window.scrollTo({ top: 0, behavior: "instant" in window ? "instant" : "auto" });
}

function skeleton() {
  return `<div style="max-width:640px">
    <div class="skeleton sk-line" style="width:120px"></div>
    <div class="skeleton sk-title"></div>
    <div class="skeleton sk-line"></div><div class="skeleton sk-line" style="width:88%"></div>
    <div class="skeleton sk-line" style="width:64%"></div>
  </div>`;
}

function emptyState(title, body, cta) {
  return `<div class="empty"><h2>${esc(title)}</h2><p>${esc(body)}</p>${cta || ""}</div>`;
}

/* ------------------------------------------------------------------ shell */
function renderSidebar() {
  const el = document.getElementById("sidebar");
  if (!S.boot) return;
  const r = S.route;
  const courses = allCourses();
  const roadmapLinks = (S.boot.roadmaps || []).map((rm) => {
    const st = roadmapStats(rm);
    return `<a class="side-link" href="#/r/${rm.id}" ${r.name === "roadmap" && r.id === rm.id ? 'aria-current="page"' : ""}>
      <span style="color:${esc(rm.accent)}">${icon("bolt", "sm")}</span>
      <span style="flex:1;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${esc(rm.title)}</span>
      <span class="count mono tiny faint">${st.total ? `${st.done}/${st.total}` : "—"}</span></a>`;
  }).join("");

  const courseList = courses.map((c) => {
    const open = S.open.has(c.slug) || (r.course === c.slug);
    const isActive = r.course === c.slug;
    const weeks = open ? `<div class="side-weeks">${c.weeks.map((w) => `
      <div class="side-week"><span class="side-week-title">${esc(w.title)}</span>
      ${w.sessions.map((s) => `<a class="side-session ${r.name === "session" && r.session === s.slug ? "active" : ""}"
          href="#/c/${esc(c.slug)}/s/${esc(s.slug)}" ${r.name === "session" && r.session === s.slug ? 'aria-current="page"' : ""}>
          <span class="d">${String(s.day ?? "").padStart(2, "0")}</span>
          <span class="t">${esc(s.title)}</span>
          ${s.done ? `<span class="ok">${icon("check", "sm")}</span>` : ""}
        </a>`).join("")}</div>`).join("")}</div>` : "";

    return `<div class="side-course-wrap">
      <button class="side-link side-course ${isActive ? "active" : ""} ${open ? "open" : ""}"
        data-course="${esc(c.slug)}" aria-expanded="${open}">
        <span class="dot"></span>
        <span class="label">${esc(c.title)}</span>
        <span class="count">${c.totals.done}/${c.totals.sessions}</span>
        <span class="chev">${icon("chev", "sm")}</span>
      </button>${weeks}</div>`;
  }).join("");

  el.innerHTML = `
    <div class="side-brand">
      <a href="#/" class="mark" aria-label="The Loop home">${icon("loop", "lg")}</a>
      <a href="#/" class="name">The Loop</a>
      <span class="streak" title="Consecutive days">${icon("flame", "sm")}${S.boot.streak}</span>
    </div>
    <nav class="side-scroll" aria-label="Courses and roadmaps">
      <div class="side-group">
        <div class="side-label">Courses</div>
        ${courseList || `<div class="side-link faint">No content yet</div>`}
      </div>
      <div class="side-group">
        <div class="side-label">Roadmaps</div>
        ${roadmapLinks || `<a class="side-link" href="#/roadmaps">${icon("bolt", "sm")} Build one</a>`}
      </div>
    </nav>
    <div class="side-foot">
      <a class="side-link" href="#/tracks" ${r.name === "tracks" ? 'aria-current="page"' : ""}>${icon("loop", "sm")} Tracks</a>
      <a class="side-link" href="#/stats" ${r.name === "stats" ? 'aria-current="page"' : ""}>${icon("chart", "sm")} Stats</a>
      <a class="side-link" href="#/notes" ${r.name === "notes" || r.name === "note" ? 'aria-current="page"' : ""}>${icon("book", "sm")} Notes</a>
      <a class="side-link" href="#/settings" aria-label="Settings" ${r.name === "settings" ? 'aria-current="page"' : ""}>${icon("menu", "sm")}</a>
    </div>`;

  $$(".side-course", el).forEach((btn) => {
    btn.addEventListener("click", () => {
      const slug = btn.dataset.course;
      if (S.open.has(slug)) S.open.delete(slug); else S.open.add(slug);
      localStorage.setItem("loop.open", JSON.stringify([...S.open]));
      go(`#/c/${slug}`);
      renderSidebar();
    });
  });
}

function renderTopbar() {
  const el = document.getElementById("topbar");
  if (!S.boot) return;
  const r = S.route;
  const c = r.course ? courseBySlug(r.course) : null;
  const rm = r.name === "roadmap" ? (S.boot.roadmaps || []).find((x) => x.id === r.id) : null;
  let crumbs = `<span class="here">The Loop</span>`;
  if (r.name === "course" && c) {
    crumbs = `<a href="#/">The Loop</a><span class="sep">/</span><span class="here">${esc(c.title)}</span>`;
  } else if (r.name === "session" && c) {
    const s = sessionIn(c, r.session);
    crumbs = `<a href="#/">The Loop</a><span class="sep">/</span><a href="#/c/${esc(c.slug)}">${esc(c.title)}</a>
      <span class="sep">/</span><span class="here">${esc(s ? `Day ${s.day}` : r.session)}</span>`;
  } else if (r.name === "deck" && c) {
    crumbs = `<a href="#/c/${esc(c.slug)}">${esc(c.title)}</a><span class="sep">/</span><span class="here">Flashcards</span>`;
  } else if (r.name === "assess" && c) {
    crumbs = `<a href="#/c/${esc(c.slug)}">${esc(c.title)}</a><span class="sep">/</span><span class="here">Assessment</span>`;
  } else if (r.name === "problems" && c) {
    crumbs = `<a href="#/c/${esc(c.slug)}">${esc(c.title)}</a><span class="sep">/</span><span class="here">Problems</span>`;
  } else if (r.name === "problem" && c) {
    crumbs = `<a href="#/c/${esc(c.slug)}">${esc(c.title)}</a><span class="sep">/</span>
      <a href="#/c/${esc(c.slug)}/problems">Problems</a><span class="sep">/</span><span class="here">Workspace</span>`;
  } else if (r.name === "notes" || r.name === "note") {
    crumbs = `<span class="here">Notes</span>`;
  } else if (r.name === "roadmaps") {
    crumbs = `<span class="here">Roadmaps</span>`;
  } else if (r.name === "tracks") {
    crumbs = `<span class="here">Tracks</span>`;
  } else if (r.name === "roadmap" && rm) {
    crumbs = `<a href="#/roadmaps">Roadmaps</a><span class="sep">/</span><span class="here">${esc(rm.title)}</span>`;
  } else if (r.name === "stats") {
    crumbs = `<span class="here">Stats</span>`;
  } else if (r.name === "settings") {
    crumbs = `<span class="here">Settings</span>`;
  }

  const due = S.boot.due || 0;
  const deckCourse = c ? c.slug : (allCourses()[0] || {}).slug;
  el.innerHTML = `
    <button class="hamburger" id="hamburger" aria-label="Open navigation">${icon("menu", "lg")}</button>
    <div class="crumb">${crumbs}</div>
    <div class="top-actions">
      <button class="searchbtn" id="open-palette" aria-label="Search sessions">
        ${icon("search", "sm")}<span>Search</span><kbd>⌘K</kbd>
      </button>
      <button class="due-badge ${due ? "" : "zero"}" id="due-badge" title="Cards due">
        ${icon("cards", "sm")}<span>${due}</span>
      </button>
    </div>`;
  $("#hamburger").addEventListener("click", () => {
    document.body.classList.toggle("drawer-open");
    document.getElementById("scrim").hidden = !document.body.classList.contains("drawer-open");
  });
  $("#open-palette").addEventListener("click", openPalette);
  $("#due-badge").addEventListener("click", () => go(deckCourse ? `#/c/${deckCourse}/deck` : "#/"));
}

/* ------------------------------------------------------------------- home */
async function viewHome() {
  await ensureBoot();
  const nx = nextUp();
  let daily = null;
  try {
    const list = await api(`/api/notes?kind=daily`);
    daily = (list.notes || []).find((n) => n.title === todayStr()) || null;
  } catch { /* notes are optional here */ }

  const totals = allCourses().reduce((a, c) => ({
    done: a.done + c.totals.done,
    sessions: a.sessions + c.totals.sessions,
    minutes: a.minutes + doneMinutes(c),
  }), { done: 0, sessions: 0, minutes: 0 });

  const continueCard = nx ? `
    <section class="continue-card" aria-label="Continue">
      <div class="body">
        <div class="eyebrow">${nx.course.totals.done ? "Continue" : "Start here"} · ${esc(nx.course.title)}</div>
        <h2>${esc(nx.session.title)}</h2>
        <div class="why">Day ${nx.session.day ?? "—"} · ${esc(nx.session.type || "build")} · ${fmtMin(nx.session.minutes)}
          ${daily ? ` · <a href="#/notes/${daily.id}" class="accent">Today's note</a>` : ` · <a href="#" id="write-today" class="accent">Write today's note</a>`}</div>
      </div>
      <a class="btn primary cta" href="#/c/${esc(nx.course.slug)}/s/${esc(nx.session.slug)}">
        ${nx.course.totals.done ? "Resume" : "Start"} ${icon("arrow", "sm")}
      </a>
    </section>` : emptyState("No sessions yet", "Add a course under content/ and refresh. The shell is ready.", "");

  const cards = allCourses().map((c) => {
    const p = pct(c.totals.done, c.totals.sessions);
    return `<a class="card hover course-card" href="#/c/${esc(c.slug)}">
      <div class="top">
        <div style="flex:1;min-width:0">
          <h3>${esc(c.title)}</h3>
          <div class="tag">${esc(c.tagline)}</div>
        </div>
        ${ring(p, 44)}
      </div>
      <div class="row" style="gap:6px">
        <span class="chip ${c.status === "active" ? "accent" : ""}">${esc(c.status)}</span>
        ${c.variant ? `<span class="chip ${c.variant === "quick" ? "green" : "blue"}">${esc(c.variant)}</span>` : ""}
        <span class="chip">${esc(c.group)}</span>
      </div>
      <div class="foot">
        <span class="mono tiny faint">${c.totals.done}/${c.totals.sessions} · ${fmtHours(c.totals.minutes)}</span>
        <span class="spacer"></span>
        <span class="mono tiny faint">${p}%</span>
      </div>
    </a>`;
  }).join("");

  const rms = (S.boot.roadmaps || []).map((rm) => {
    const st = roadmapStats(rm);
    return `<a class="card hover roadmap-card" href="#/r/${rm.id}" style="--accent:${esc(rm.accent)}">
      <h3>${esc(rm.title)}</h3>
      <div class="sub">${esc(rm.subtitle)}</div>
      <div class="meta"><span>${st.ms} milestones</span><span>${st.done}/${st.total} nodes</span></div>
    </a>`;
  }).join("");

  view().innerHTML = `
    <section class="home-hero">
      <div class="eyebrow">Private · Local · No telemetry</div>
      <h1 class="display">You already know this.<br><em>Let's make it reflex.</em></h1>
      <p class="sub">Cold recall, one idea, one runnable build, then commit. The knowledge is not gone — the path back to it is cold.</p>
    </section>
    ${continueCard}
    <div class="stat-row">
      <div class="stat"><div class="n">${S.boot.streak}</div><div class="k">Day streak</div></div>
      <div class="stat"><div class="n">${totals.done}<span class="faint" style="font-size:18px">/${totals.sessions}</span></div><div class="k">Sessions done</div></div>
      <div class="stat"><div class="n">${fmtHours(totals.minutes)}</div><div class="k">Time invested</div></div>
      <div class="stat"><div class="n">${S.boot.due}</div><div class="k">Cards due</div></div>
    </div>
    <div class="section-head"><h2>Courses</h2><span class="eyebrow">The ladder</span></div>
    <div class="course-grid">${cards || emptyState("Nothing here yet", "Course files live in content/.", "")}</div>
    <div class="section-head"><h2>Roadmaps</h2><span class="eyebrow">The map</span></div>
    ${rms ? `<div class="roadmap-strip">${rms}</div>` : emptyState("No roadmaps yet", "Build one from the pieces you actually care about.", `<a class="btn" href="#/roadmaps">Build a roadmap</a>`)}
    <div class="philosophy">
      <div><strong>Retrieval first</strong>Every session opens with a question you answer before reading. Recall is the exercise.</div>
      <div><strong>Interleave</strong>Weeks end by mixing the last five days. Blocked practice feels good and transfers badly.</div>
      <div><strong>Generate</strong>You build from a blank file and a spec. Following along is not the skill.</div>
    </div>`;

  const wt = $("#write-today");
  if (wt) wt.addEventListener("click", async (e) => {
    e.preventDefault();
    const n = await api("/api/notes/daily", { method: "POST" });
    go(`#/notes/${n.id}`);
  });
}

/* ------------------------------------------------------------- assessments */
function assessmentCard(c, a) {
  const best = a.best == null ? "" : ` · best ${a.best}%`;
  if (a.state === "locked") {
    return `<div class="card assess-card locked">
      <div class="top"><h3>${esc(a.title)}</h3><span class="chip">${esc(a.kind)}</span></div>
      <div class="sub">${esc(a.reason || "Locked")}</div>
      <div class="meta">${a.question_count} questions · pass ${Math.round(a.pass * 100)}%</div>
    </div>`;
  }
  if (a.state === "exhausted") {
    return `<a class="card hover assess-card" href="#/c/${esc(c.slug)}/assess/${esc(a.id)}">
      <div class="top"><h3>${esc(a.title)}</h3><span class="chip accent">practice</span></div>
      <div class="sub">${esc(a.reason || "No attempts left")} Practice runs are not recorded.</div>
      <div class="meta">${a.question_count} questions${best}</div>
    </a>`;
  }
  const status = a.passed ? `<span class="chip green">${icon("check", "sm")} passed</span>`
    : `<span class="chip accent">ready</span>`;
  return `<a class="card hover assess-card" href="#/c/${esc(c.slug)}/assess/${esc(a.id)}">
    <div class="top"><h3>${esc(a.title)}</h3>${status}</div>
    <div class="sub">${a.question_count} questions · ${a.minutes} min · pass ${Math.round(a.pass * 100)}%</div>
    <div class="meta">${a.attempts_used}/${a.attempts} attempts used${best}</div>
  </a>`;
}

function assessmentsBlock(c) {
  const list = c.assessments || [];
  if (!list.length) return "";
  return `<div class="section-head"><h2>Assessments</h2>
      <span class="eyebrow">A pass is a fact</span></div>
    <div class="assess-grid">${list.map((a) => assessmentCard(c, a)).join("")}</div>`;
}

/* ----------------------------------------------------------------- course */
async function viewCourse(slug) {
  const c = courseBySlug(slug);
  if (!c) { view().innerHTML = emptyState("No such course", "It may have been renamed or removed.", `<a class="btn" href="#/">Back home</a>`); return; }
  applyAccent(c.accent);
  document.title = `${c.title} — The Loop`;
  const p = pct(c.totals.done, c.totals.sessions);
  const firstUndone = flat(c).find((s) => !s.done) || flat(c)[0];

  const weeks = c.weeks.map((w, i) => `
    <section class="week-block">
      <div class="week-head">
        <span class="num">W${i + 1}</span>
        <div>
          <h2>${esc(w.title)}</h2>
          <div class="sub">${esc(w.subtitle)}</div>
          ${w.outcome ? `<div class="outcome">Outcome: ${esc(w.outcome)}</div>` : ""}
        </div>
      </div>
      <div class="session-list">
        ${w.sessions.map((s) => `
          <a class="session-row ${s.done ? "done" : ""}" href="#/c/${esc(c.slug)}/s/${esc(s.slug)}">
            <span class="day-badge">${String(s.day ?? "").padStart(2, "0")}</span>
            <span class="title">${esc(s.title)}${s.objective ? `<span class="obj">${esc(s.objective)}</span>` : ""}</span>
            ${s.draft ? `<span class="chip draft">draft</span>` : ""}
            <span class="chip">${esc(s.type)}</span>
            <span class="mono tiny faint nowrap">${fmtMin(s.minutes)}</span>
            <span class="check">${icon("check", "sm")}</span>
          </a>`).join("")}
      </div>
    </section>`).join("");

  view().innerHTML = `
    <header class="course-hero">
      <div class="body">
        <div class="eyebrow">${esc(c.group)} · ${esc(c.status)}</div>
        <h1>${esc(c.title)}</h1>
        <div class="tagline">${esc(c.tagline)}</div>
        <p class="desc">${esc(c.description)}</p>
        ${c.outcome ? `<p class="course-outcome"><strong>Outcome:</strong> ${esc(c.outcome)}</p>` : ""}
        ${(c.prerequisites || []).length ? `<p class="course-prereq">Prerequisites: ${c.prerequisites.map((p) => courseBySlug(p) ? `<a class="accent" href="#/c/${esc(p)}">${esc(p)}</a>` : `<span class="mono">${esc(p)}</span>`).join(", ")}</p>` : ""}
        <div class="chips">
          ${(c.focus || []).map((f) => `<span class="chip">${esc(f)}</span>`).join("")}
          ${c.variant ? `<span class="chip ${c.variant === "quick" ? "green" : "blue"}">${esc(c.variant)}</span>` : ""}
          ${c.level ? `<span class="chip">${esc(c.level)}</span>` : ""}
          <span class="chip solid">${c.totals.sessions} sessions</span>
          <span class="chip">${c.hours ? `${esc(c.hours)} h` : fmtHours(c.totals.minutes)}</span>
          <span class="chip">${c.weeks.length} weeks</span>
          <span class="chip">${esc(c.language)}</span>
        </div>
      </div>
      <div class="big-ring">${ring(p, 96, "lg")}</div>
    </header>
    ${weeks}
    ${assessmentsBlock(c)}
    <div class="complete-row">
      ${firstUndone ? `<a class="btn primary" href="#/c/${esc(c.slug)}/s/${esc(firstUndone.slug)}">
        ${c.totals.done ? "Continue" : "Start week 1"} ${icon("arrow", "sm")}</a>` : ""}
      <a class="btn" href="#/c/${esc(c.slug)}/deck">${icon("cards", "sm")} Flashcards</a>
      <a class="btn" href="#/c/${esc(c.slug)}/problems">${icon("cpu", "sm")} Problems</a>
    </div>`;
}

/* ------------------------------------------------------------------ video */
function fmtDur(sec) {
  sec = Math.max(0, Number(sec) || 0);
  if (sec < 60) return `${sec}s`;
  const m = Math.round(sec / 60);
  return `${m} min`;
}

function videoPanel(videos) {
  if (!videos || !videos.length) return "";
  return videos.map((v, i) => `
    <section class="video-panel" data-video="${i}">
      <button class="video-head" aria-expanded="false" id="video-head-${i}">
        <span class="video-icon">${icon("play", "sm")}</span>
        <span class="t">Watch${v.duration ? ` · ${fmtDur(v.duration)}` : ""}</span>
        <span class="video-title">${esc(v.title)}</span>
        <span class="chev">${icon("chev", "sm")}</span>
      </button>
      <div class="video-body hidden" id="video-body-${i}">
        <video controls preload="none" playsinline ${v.poster ? `poster="${esc(v.poster)}"` : ""}>
          <source src="${esc(v.src)}" type="video/mp4">
          ${v.captions ? `<track kind="captions" src="${esc(v.captions)}" srclang="en" label="English" default>` : ""}
          Your browser cannot play this local video.
        </video>
        <div class="video-meta">
          ${v.credit ? `<span>${esc(v.credit)}</span>` : ""}
          ${v.license && v.license !== "private" ? `<span class="faint">· ${esc(v.license)}</span>` : ""}
          ${v.source_url ? `<a href="${esc(v.source_url)}" target="_blank" rel="noopener noreferrer">Open source video ↗</a>` : ""}
        </div>
        ${v.transcript ? `<button class="btn ghost sm transcript-btn" data-transcript="${esc(v.transcript)}">Transcript</button>
        <div class="transcript hidden" id="transcript-${i}"></div>` : ""}
      </div>
    </section>`).join("");
}

function wireVideos() {
  $$(".video-panel").forEach((panel) => {
    const head = $(".video-head", panel);
    const body = $(".video-body", panel);
    head.addEventListener("click", () => {
      const open = body.classList.toggle("hidden") === false;
      panel.classList.toggle("open", open);
      head.setAttribute("aria-expanded", String(open));
    });
  });
  $$(".transcript-btn").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const panel = btn.closest(".video-panel");
      const box = $(".transcript", panel);
      if (!box.classList.contains("hidden")) {
        box.classList.add("hidden");
        btn.textContent = "Transcript";
        return;
      }
      btn.textContent = "Hide transcript";
      box.classList.remove("hidden");
      if (box.dataset.loaded) return;
      box.innerHTML = `<div class="skeleton sk-line" style="width:70%"></div>`;
      try {
        const text = await api(btn.dataset.transcript);
        box.innerHTML = await renderMd(text);
        box.dataset.loaded = "1";
      } catch (e) {
        box.innerHTML = `<p class="faint">Transcript unavailable: ${esc(e.message || "error")}</p>`;
      }
    });
  });
}

/* ---------------------------------------------------------------- session */
async function viewSession(courseSlug, sessionSlug) {
  let data;
  try {
    data = await api(`/api/session/${encodeURIComponent(courseSlug)}/${encodeURIComponent(sessionSlug)}`);
  } catch (e) {
    view().innerHTML = emptyState("No such session", "It may have been renamed or removed.",
      `<a class="btn" href="#/c/${esc(courseSlug)}">Back to course</a>`);
    return;
  }
  const c = data.course, s = data.session;
  applyAccent(c.accent);
  document.title = `${s.title} — ${c.title}`;
  const week = (courseBySlug(courseSlug) || { weeks: [] }).weeks.find((w) => w.slug === s.week);
  const wSessions = week ? week.sessions : [];
  const wDone = wSessions.filter((x) => x.done).length;

  const toc = (data.toc || []).map((t) => `<a href="#" data-toc="${esc(t.slug)}">${esc(t.title)}</a>`).join("");

  view().innerHTML = `
    <div class="session-layout">
      <article class="session-main">
        <header class="session-head">
          <div class="meta">
            <span class="chip">Day ${s.day ?? "—"}</span>
            <span class="chip">${esc(s.type)}</span>
            <span class="chip">${fmtMin(s.minutes)}</span>
            ${s.draft ? `<span class="chip draft">draft</span>` : ""}
            ${data.notes_count ? `<span class="chip blue">${icon("book", "sm")} ${data.notes_count} note${data.notes_count === 1 ? "" : "s"}</span>` : ""}
            ${s.done ? `<span class="chip green">${icon("check", "sm")} complete</span>` : ""}
          </div>
          <h1>${esc(s.title)}</h1>
          <p class="obj">${esc(s.objective)}</p>
          ${s.draft ? `<div class="notice">Prose lands when you get here. The build task below is complete.</div>` : ""}
        </header>

        ${data.drills && data.drills.length ? `
        <section class="coldopen" id="coldopen">
          <button class="coldopen-head" id="coldopen-toggle" aria-expanded="false">
            ${icon("bolt", "sm")}
            <span class="t">Cold open</span>
            <span class="meta">5 min · ${data.drills.length} cards</span>
            <span class="chev">${icon("chev", "sm")}</span>
          </button>
          <div class="coldopen-body hidden" id="coldopen-body"></div>
        </section>` : ""}

        ${videoPanel(data.videos)}

        <div class="prose" id="session-prose">${data.html}</div>

        ${(s.done_when || []).length ? `
        <section class="done-when">
          <h3>Done when</h3>
          ${s.done_when.map((d, i) => `<label><input type="checkbox" data-dw="${i}"><span>${esc(d)}</span></label>`).join("")}
        </section>` : ""}

        <div class="complete-row">
          <button class="btn ${s.done ? "" : "primary"}" id="complete-btn" data-done="${s.done ? "1" : "0"}">
            ${s.done ? `${icon("check", "sm")} Completed` : "Mark session complete"}
          </button>
          ${data.next ? `<a class="btn ghost hidden" id="next-cta" href="#/c/${esc(c.slug)}/s/${esc(data.next.slug)}">Next session ${icon("arrow", "sm")}</a>` : ""}
        </div>

        ${(s.sources || []).length ? `
        <section class="sources">
          <h3>Sources</h3>
          ${s.sources.map((src) => `<a href="${esc(src.url)}" target="_blank" rel="noopener noreferrer">
            <span class="kind">${esc(src.kind || "read")}</span><span>${esc(String(src.title || "").replace(/`/g, ""))}</span></a>`).join("")}
        </section>` : ""}

        <section class="notes-box">
          <div class="head">
            <h3>Your notes</h3>
            <span class="spacer"></span>
            <a class="chip chip-btn" href="#/notes?course=${encodeURIComponent(c.slug)}&session=${encodeURIComponent(s.slug)}">Open all ↗</a>
          </div>
          <textarea class="note-input" id="note-body" placeholder="What surprised you? What broke? Write it in your own words." spellcheck="true">${esc(data.note ? data.note.body : "")}</textarea>
          <div class="note-status" id="note-status"><span class="dot"></span><span>saved locally</span><span class="spacer"></span><span id="note-words">0 words</span></div>
          <div class="linked-notes" id="linked-notes">
            ${(data.notes || []).map((n) => `<a class="n" href="#/notes/${n.id}">${icon("book", "sm")}
              <span>${esc(n.title || "Untitled note")}</span><span class="spacer"></span><span class="faint">${relTime(n.updated_at)}</span></a>`).join("")}
          </div>
        </section>

        <nav class="pager" aria-label="Session navigation">
          ${data.prev ? `<a href="#/c/${esc(c.slug)}/s/${esc(data.prev.slug)}"><div class="dir">Previous</div><div class="t">${esc(data.prev.title)}</div></a>` : `<span class="spacer"></span>`}
          ${data.next ? `<a class="next" href="#/c/${esc(c.slug)}/s/${esc(data.next.slug)}"><div class="dir">Next</div><div class="t">${esc(data.next.title)}</div></a>` : `<span class="spacer"></span>`}
        </nav>
      </article>

      <aside class="rail">
        <div class="rail-card">
          <div class="k">Focus timer</div>
          <div class="timer">
            <span class="timer-ring">
              <svg width="72" height="72" viewBox="0 0 72 72" aria-hidden="true">
                <circle class="track" cx="36" cy="36" r="33" fill="none" stroke-width="3"/>
                <circle class="fill" id="timer-fill" cx="36" cy="36" r="33" fill="none" stroke-width="3"
                  stroke-dasharray="207.35" stroke-dashoffset="0"/>
              </svg>
              <span class="time" id="timer-time">${fmtClock(s.minutes * 60)}</span>
            </span>
            <div class="btns">
              <button class="btn icon sm" id="timer-toggle" aria-label="Start timer">${icon("play", "sm")}</button>
              <button class="btn icon sm" id="timer-reset" aria-label="Reset timer">${icon("loop", "sm")}</button>
            </div>
          </div>
        </div>
        ${toc ? `<div class="rail-card"><div class="k">On this page</div><div class="toc">${toc}</div></div>` : ""}
        <div class="rail-card">
          <div class="k">Week progress</div>
          <div class="row" style="margin-bottom:8px">
            <span class="mono tiny faint">${wDone}/${wSessions.length}</span>
            <span class="spacer"></span>
            <span class="mono tiny faint">${pct(wDone, wSessions.length)}%</span>
          </div>
          <div class="weekbar"><i style="width:${clampPct(pct(wDone, wSessions.length))}%"></i></div>
          <a class="btn ghost sm" style="margin-top:12px" href="#/c/${esc(c.slug)}/deck">${icon("cards", "sm")} Review deck</a>
        </div>
      </aside>
    </div>`;

  // cold open
  if (data.drills && data.drills.length) wireColdOpen(data.drills);
  wireVideos();
  wireChecks(c, data.checks || []);
  // done-when checkboxes
  $$("[data-dw]").forEach((cb) => cb.addEventListener("change", () => {
    const lab = cb.closest("label");
    lab.style.opacity = cb.checked ? "1" : "";
  }));
  wireComposer(c, s, data);
  wireComplete(c, s, data);
  wireTimer(s.minutes);
  wireToc();
  wireCopyButtons();

  S.onPrev = data.prev ? () => go(`#/c/${c.slug}/s/${data.prev.slug}`) : null;
  S.onNext = data.next ? () => go(`#/c/${c.slug}/s/${data.next.slug}`) : null;
  S.onComplete = () => $("#complete-btn").click();
  S.onSpace = () => {
    const co = $("#coldopen");
    if (co && co.classList.contains("open")) {
      const rev = $(".drill .reveal", co);
      if (rev) { rev.click(); return true; }
    }
    return false;
  };
}

function fmtClock(sec) {
  sec = Math.max(0, Math.floor(sec));
  const m = Math.floor(sec / 60), s = sec % 60;
  return `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
}

function wireToc() {
  $$("[data-toc]").forEach((a) => a.addEventListener("click", (e) => {
    e.preventDefault();
    const el = document.getElementById(a.dataset.toc);
    if (el) el.scrollIntoView({ behavior: "smooth", block: "start" });
  }));
}

function wireCopyButtons() {
  $$("#session-prose pre").forEach((pre) => {
    const btn = document.createElement("button");
    btn.className = "copy-btn";
    btn.type = "button";
    btn.textContent = "copy";
    btn.addEventListener("click", async () => {
      const code = pre.querySelector("code");
      try {
        await navigator.clipboard.writeText(code ? code.innerText : pre.innerText);
        btn.textContent = "copied";
        setTimeout(() => { btn.textContent = "copy"; }, 1200);
      } catch { toast("Clipboard unavailable"); }
    });
    pre.appendChild(btn);
  });
}

const mdCache = new Map();
async function renderMd(text) {
  if (mdCache.has(text)) return mdCache.get(text);
  const out = await api("/api/render", { method: "POST", body: JSON.stringify({ body: text }) });
  mdCache.set(text, out.html);
  return out.html;
}

async function wireColdOpen(drills) {
  const panel = $("#coldopen");
  const body = $("#coldopen-body");
  const toggle = $("#coldopen-toggle");
  let i = 0, revealed = false, missed = 0;

  toggle.addEventListener("click", async () => {
    const open = panel.classList.toggle("open");
    body.classList.toggle("hidden", !open);
    toggle.setAttribute("aria-expanded", String(open));
    if (open && !body.dataset.started) {
      body.dataset.started = "1";
      await draw();
    }
  });

  async function draw() {
    if (i >= drills.length) {
      body.innerHTML = `<div class="drill">
        <p class="green" style="margin-top:16px">Cold open done. ${drills.length - missed}/${drills.length} retrieved.</p>
        <div class="actions"><button class="btn sm" id="co-again">Run it again</button></div></div>`;
      $("#co-again").addEventListener("click", () => { i = 0; missed = 0; draw(); });
      return;
    }
    const d = drills[i];
    body.innerHTML = `<div class="drill">
      <div class="progress"><span>${i + 1}/${drills.length}</span><span class="spacer"></span><span>${esc(d.kind || "predict")}</span></div>
      <div class="q"><div class="skeleton sk-line"></div></div>
      <div class="answer hidden" id="drill-answer"></div>
      <div class="actions">
        <button class="btn sm primary reveal" id="drill-reveal">Reveal</button>
        <button class="btn sm green hidden" id="drill-got">Got it</button>
        <button class="btn sm danger hidden" id="drill-miss">Missed</button>
      </div></div>`;
    revealed = false;
    const [q, a] = await Promise.all([renderMd(d.q || ""), renderMd(d.a || "")]);
    $(".q", body).innerHTML = q;
    $("#drill-answer").innerHTML = a;
    $("#drill-reveal").addEventListener("click", () => {
      revealed = true;
      $("#drill-answer").classList.remove("hidden");
      $("#drill-reveal").classList.add("hidden");
      $("#drill-got").classList.remove("hidden");
      $("#drill-miss").classList.remove("hidden");
    });
    const record = async (ok) => {
      try { await api("/api/drill", { method: "POST", body: JSON.stringify({ drill_id: d.id, correct: ok }) }); } catch { /* noop */ }
      if (!ok) missed++;
      i++;
      draw();
    };
    $("#drill-got").addEventListener("click", () => record(true));
    $("#drill-miss").addEventListener("click", () => record(false));
  }
}

/* -------------------------------------------------------------- inline checks */
function checkQuestionHTML(q) {
  const name = `qc-${q.id}`;
  if (q.type === "short") {
    return `<label class="check-short"><span>Answer</span>
      <input type="text" name="${esc(name)}" autocomplete="off" spellcheck="false"></label>`;
  }
  const opts = q.type === "truefalse" ? ["True", "False"] : (q.options || []);
  const kind = q.type === "multi" ? "checkbox" : "radio";
  return `<div class="check-opts">${opts.map((opt, i) => `
    <label class="opt"><input type="${kind}" name="${esc(name)}" value="${i}">
      <span class="num">${i + 1}</span><span class="txt">${esc(opt)}</span></label>`).join("")}</div>`;
}

function collectCheckAnswer(q, root) {
  if (q.type === "short") {
    const value = ($("input[type=text]", root) || {}).value || "";
    return value.trim() ? value.trim() : null;
  }
  const picked = $$("input:checked", root).map((el) => Number(el.value));
  if (!picked.length) return null;
  if (q.type === "truefalse") return picked[0] === 0;
  if (q.type === "multi") return picked.sort((a, b) => a - b);
  return picked[0];
}

function answerLabel(q, answer) {
  if (q.type === "short") return (Array.isArray(answer) ? answer[0] : answer) || "";
  const opts = q.type === "truefalse" ? ["True", "False"] : (q.options || []);
  if (Array.isArray(answer)) return answer.map((i) => opts[i]).filter(Boolean).join(", ");
  return opts[answer] ?? String(answer);
}

function wireChecks(course, checks) {
  if (!checks.length) return;
  const placed = new Map();
  const prose = $("#session-prose");
  for (const check of checks) {
    const card = document.createElement("section");
    card.className = "check-card";
    card.dataset.check = check.id;
    card.innerHTML = `
      <div class="check-head">
        <span class="check-k">Check</span>
        <span class="check-t">${esc(check.title)}</span>
        <span class="meta">${check.questions} question${check.questions === 1 ? "" : "s"}</span>
        <span class="spacer"></span>
        <button class="btn sm" data-start>Start check</button>
      </div>
      <div class="check-body hidden"></div>`;
    const anchor = check.after ? document.getElementById(check.after) : null;
    if (anchor) {
      const prev = placed.get(check.after);
      (prev ? prev : anchor).insertAdjacentElement("afterend", card);
    } else if (prose) {
      prose.appendChild(card);
    }
    placed.set(check.after || "", card);
    wireOneCheck(course, check, card);
  }
}

function wireOneCheck(course, check, card) {
  const body = $(".check-body", card);
  const startBtn = $("[data-start]", card);
  let questions = null, i = 0, answers = {}, results = {}, activeSubmit = null;
  body.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.target.matches("input[type=text]") && activeSubmit) {
      e.preventDefault();
      activeSubmit();
    }
  });

  startBtn.addEventListener("click", async () => {
    startBtn.disabled = true;
    try {
      const data = await api(`/api/assessments/${encodeURIComponent(course.slug)}/${encodeURIComponent(check.id)}`);
      questions = data.assessment.questions || [];
      i = 0;
      answers = {};
      results = {};
      card.classList.add("open");
      body.classList.remove("hidden");
      startBtn.classList.add("hidden");
      await draw();
    } catch (e) {
      toast(e.message || "Could not load check");
      startBtn.disabled = false;
    }
  });

  async function draw() {
    if (!questions || i >= questions.length) {
      const total = Object.values(results).filter((r) => r.correct).length;
      body.innerHTML = `<div class="check-done">
        <div class="check-score">${total}/${questions.length} correct</div>
        <p class="faint">Not graded. Nothing is stored. Run it again whenever you like.</p>
        <button class="btn sm" data-again>Try again</button></div>`;
      $("[data-again]", body).addEventListener("click", () => {
        i = 0; answers = {}; results = {}; draw();
      });
      return;
    }
    const q = questions[i];
    body.innerHTML = `
      <div class="check-progress"><span>${i + 1} / ${questions.length}</span>
        <span class="spacer"></span><span class="faint">${esc(q.type)}</span></div>
      <div class="check-prompt"><div class="skeleton sk-line"></div></div>
      ${checkQuestionHTML(q)}
      <div class="check-feedback hidden" aria-live="polite"></div>
      <div class="check-actions"><button class="btn sm primary" data-submit>Submit answer</button></div>`;
    const prompt = $(".check-prompt", body);
    try { prompt.innerHTML = await renderMd(q.prompt); } catch { prompt.textContent = q.prompt; }
    activeSubmit = () => submit(q);
    $("[data-submit]", body).addEventListener("click", () => submit(q));
  }

  async function submit(q) {
    const given = collectCheckAnswer(q, body);
    if (given === null) { toast("Pick an answer first"); return; }
    const btn = $("[data-submit]", body);
    btn.disabled = true;
    try {
      const res = await api(`/api/assessments/${encodeURIComponent(course.slug)}/${encodeURIComponent(check.id)}/submit`, {
        method: "POST",
        body: JSON.stringify({ answers: { [q.id]: given } }),
      });
      const r = (res.results || []).find((x) => x.id === q.id);
      if (!r) throw new Error("No result");
      results[q.id] = r;
      answers[q.id] = given;
      $$("input", body).forEach((el) => { el.disabled = true; });
      const fb = $(".check-feedback", body);
      fb.classList.remove("hidden");
      fb.className = `check-feedback ${r.correct ? "ok" : "bad"}`;
      let explanation = "";
      try { explanation = r.explanation ? await renderMd(r.explanation) : ""; } catch { explanation = `<p>${esc(r.explanation || "")}</p>`; }
      fb.innerHTML = `<div class="fb-line">${r.correct ? "Correct." : "Not quite."}
        <span class="faint">Answer: ${esc(answerLabel(q, r.answer))}</span></div>
        <div class="fb-expl">${explanation}</div>`;
      $(".check-actions", body).innerHTML = `<button class="btn sm primary" data-next>${i + 1 >= questions.length ? "Finish" : "Next"}</button>`;
      $("[data-next]", body).addEventListener("click", () => { i++; draw(); });
      $("[data-next]", body).focus();
    } catch (e) {
      toast(e.message || "Could not submit");
      btn.disabled = false;
    }
  }
}

function wireComposer(course, session, data) {
  const ta = $("#note-body");
  const status = $("#note-status");
  const words = $("#note-words");
  let id = data.note ? data.note.id : null;
  let saved = ta.value;
  let timer = null;

  const countWords = () => {
    const n = ta.value.trim() ? ta.value.trim().split(/\s+/).length : 0;
    words.textContent = `${n} word${n === 1 ? "" : "s"}`;
  };
  countWords();

  const msgEl = status.querySelector("span:nth-child(2)");
  const setStatus = (state, msg) => {
    status.className = `note-status ${state}`;
    msgEl.textContent = msg;
  };

  const save = async () => {
    if (!id && !ta.value.trim()) return;
    if (ta.value === saved && id) return;
    try {
      setStatus("saving", "Saving…");
      if (!id) {
        const n = await api("/api/notes", {
          method: "POST",
          body: JSON.stringify({ kind: "session", course: course.slug, session: session.slug, body: ta.value }),
        });
        id = n.id;
      } else {
        await api(`/api/notes/${id}`, { method: "PATCH", body: JSON.stringify({ body: ta.value }) });
      }
      saved = ta.value;
      setStatus("", "Saved · just now");
      // keep the shell's activity/streak honest without a full rerender
      ensureBoot(true).then(() => { renderSidebar(); renderTopbar(); }).catch(() => {});
    } catch {
      setStatus("error", "Couldn't save — text kept");
    }
  };

  S.notes.flush = save;
  ta.addEventListener("input", () => {
    countWords();
    setStatus("saving", "Saving…");
    clearTimeout(timer);
    timer = setTimeout(save, 800);
  });
  ta.addEventListener("blur", () => { clearTimeout(timer); save(); });
}

function wireComplete(course, session, data) {
  const btn = $("#complete-btn");
  const nextCta = $("#next-cta");
  btn.addEventListener("click", async () => {
    const done = btn.dataset.done !== "1";
    btn.disabled = true;
    try {
      await api("/api/progress", {
        method: "POST",
        body: JSON.stringify({ course: course.slug, session: session.slug, done }),
      });
      btn.dataset.done = done ? "1" : "0";
      btn.className = `btn ${done ? "" : "primary"}`;
      btn.innerHTML = done ? `${icon("check", "sm")} Completed` : "Mark session complete";
      if (nextCta) nextCta.classList.toggle("hidden", !done);
      const chipRow = $(".session-head .meta");
      const existing = $(".chip.green", chipRow);
      if (done && !existing) {
        chipRow.insertAdjacentHTML("beforeend", `<span class="chip green">${icon("check", "sm")} complete</span>`);
      } else if (!done && existing) existing.remove();
      await refreshShell();
      if (done) toast(`Day ${session.day ?? ""} done.`);
    } catch (e) {
      toast(e.message || "Could not save");
    } finally {
      btn.disabled = false;
    }
  });
}

function wireTimer(minutes) {
  const total = Math.max(1, Number(minutes) || 25) * 60;
  const time = $("#timer-time");
  const fill = $("#timer-fill");
  const circumference = 2 * Math.PI * 33;
  const draw = () => {
    time.textContent = fmtClock(S.timer.left);
    if (fill) fill.style.strokeDashoffset = String(circumference * (1 - S.timer.left / S.timer.total));
  };
  const toggle = $("#timer-toggle");
  const reset = $("#timer-reset");
  S.timer.left = total;
  S.timer.total = total;
  S.timer.running = false;
  draw();

  const tick = () => {
    S.timer.left--;
    draw();
    if (S.timer.left <= 0) {
      clearInterval(S.timer.id);
      S.timer.id = null;
      S.timer.running = false;
      toggle.innerHTML = icon("play", "sm");
      toast("Timer done. Stand up.");
    }
  };
  toggle.addEventListener("click", () => {
    if (S.timer.running) {
      clearInterval(S.timer.id);
      S.timer.id = null;
      S.timer.running = false;
      toggle.innerHTML = icon("play", "sm");
    } else {
      S.timer.running = true;
      S.timer.id = setInterval(tick, 1000);
      toggle.innerHTML = icon("x", "sm");
    }
  });
  reset.addEventListener("click", () => {
    if (S.timer.id) clearInterval(S.timer.id);
    S.timer.id = null;
    S.timer.running = false;
    S.timer.left = S.timer.total;
    draw();
    toggle.innerHTML = icon("play", "sm");
  });
}

/* ------------------------------------------------------------- assessment */
async function viewAssess(courseSlug, aid) {
  const c = courseBySlug(courseSlug);
  if (!c) { view().innerHTML = emptyState("No such course", "", `<a class="btn" href="#/">Back home</a>`); return; }
  applyAccent(c.accent);
  let data;
  try {
    data = await api(`/api/assessments/${encodeURIComponent(courseSlug)}/${encodeURIComponent(aid)}`);
  } catch (e) {
    view().innerHTML = emptyState("No such assessment", e.message || "", `<a class="btn" href="#/c/${esc(c.slug)}">Back to course</a>`);
    return;
  }
  const a = data.assessment;
  const state = data.state;
  document.title = `${a.title} — ${c.title}`;

  if (state && state.state === "locked") {
    view().innerHTML = `<div class="assess-wrap">
      <div class="empty"><h2>${esc(a.title)}</h2>
        <p>${esc(state.reason || "This assessment is locked.")}</p>
        ${state.best != null ? `<p class="faint">Best score: ${state.best}%</p>` : ""}
        <a class="btn" href="#/c/${esc(c.slug)}">Back to course</a></div></div>`;
    return;
  }
  const exhausted = !!(state && state.state === "exhausted");

  view().innerHTML = `<div class="assess-wrap">
    <header class="assess-head">
      <div class="eyebrow">${esc(a.kind)} · ${a.question_count} questions</div>
      <h1>${esc(a.title)}</h1>
      <div class="assess-meta">
        <span class="chip">pass ${Math.round(a.pass * 100)}%</span>
        <span class="chip">${a.minutes} min</span>
        <span class="chip">${exhausted ? "practice available" : state ? `${state.attempts_used}/${state.attempts} attempts` : ""}</span>
        ${state && state.best != null ? `<span class="chip">best ${state.best}%</span>` : ""}
      </div>
      <p class="faint">Graded on the server. The timer is enforced on submit. Refreshing resumes an open attempt.</p>
      <div id="assess-stage"></div>
    </header>
  </div>`;

  const stage = $("#assess-stage");
  if (data.open_attempt) {
    await startAttempt(true, false);
  } else {
    stage.innerHTML = `<div class="card pad assess-intro">
      <p>${state && state.passed ? "You have already passed this. A retake is still an honest run." : "When you start, the clock starts. You can leave and come back before the deadline."}</p>
      ${exhausted ? `<p class="faint">The recorded attempts are used up. Practice runs use the same questions and timer, but are not stored and do not count as a pass.</p>
      <button class="btn primary" id="assess-practice">Practice run</button>`
        : `<button class="btn primary" id="assess-start">Start attempt</button>`}
    </div>`;
    if (exhausted) $("#assess-practice").addEventListener("click", () => startAttempt(false, true));
    else $("#assess-start").addEventListener("click", () => startAttempt(false, false));
  }

  async function startAttempt(resume, practice) {
    stage.innerHTML = `<div class="card pad"><div class="skeleton sk-line" style="width:40%"></div></div>`;
    let s;
    try {
      s = await api(`/api/assessments/${encodeURIComponent(courseSlug)}/${encodeURIComponent(aid)}/start`, {
        method: "POST", body: JSON.stringify({ practice: !!practice }),
      });
    } catch (e) {
      stage.innerHTML = `<div class="empty"><h2>Can't start</h2><p>${esc(e.message || "Unknown error")}</p>
        <a class="btn" href="#/c/${esc(c.slug)}">Back to course</a></div>`;
      return;
    }
    const key = `loop.assess.${aid}`;
    let saved = {};
    if (resume) {
      try { saved = JSON.parse(localStorage.getItem(key) || "{}") || {}; } catch { saved = {}; }
    } else {
      localStorage.removeItem(key);
    }
    S.assess = {
      course: c, assessment: a, attempt_id: s.attempt_id,
      practice: !!s.practice,
      questions: s.questions || [], answers: (resume && s.resumed) ? (saved || {}) : {},
      deadline: s.deadline ? new Date(s.deadline) : null,
      timer: null, submitted: false, timeoutSent: false,
    };
    renderAssessForm();
  }
}

function renderAssessForm() {
  const st = S.assess;
  if (!st) return;
  const stage = $("#assess-stage");
  if (!stage) return;
  const a = st.assessment;
  stage.innerHTML = `
    <div class="assess-run">
      <div class="assess-bar">
        <div class="assess-timer" id="assess-timer">--:--</div>
        <div class="assess-progress"><span id="assess-answered">0</span> / ${st.questions.length} answered</div>
        <span class="spacer"></span>
        <button class="btn primary sm" id="assess-submit">Submit</button>
      </div>
      <div class="assess-layout">
        <div class="assess-questions">
          ${st.questions.map((q, i) => `
            <section class="assess-q" data-aq="${esc(q.id)}" id="aq-${i}">
              <div class="aq-head"><span class="mono tiny faint">${i + 1}</span>
                <span class="chip">${esc(q.type)}</span><span class="mono tiny faint">${q.points} pt${q.points === 1 ? "" : "s"}</span></div>
              <div class="aq-prompt"><div class="skeleton sk-line"></div></div>
              ${checkQuestionHTML(q)}
            </section>`).join("")}
        </div>
        <aside class="assess-palette" aria-label="Question palette">
          <div class="k">Questions</div>
          ${st.questions.map((q, i) => `<button class="pal" data-pal="${i}" aria-label="Question ${i + 1}">${i + 1}</button>`).join("")}
        </aside>
      </div>
    </div>`;

  st.questions.forEach(async (q) => {
    const root = $(`[data-aq="${q.id}"]`);
    const prompt = $(".aq-prompt", root);
    try { prompt.innerHTML = await renderMd(q.prompt); } catch { prompt.textContent = q.prompt; }
    restoreAnswer(q, root, st.answers[q.id]);
    $$("input", root).forEach((el) => el.addEventListener("change", () => {
      st.answers[q.id] = collectCheckAnswer(q, root);
      if (st.answers[q.id] === null) delete st.answers[q.id];
      localStorage.setItem(`loop.assess.${a.id}`, JSON.stringify(st.answers));
      updatePalette();
    }));
  });

  function restoreAnswer(q, root, value) {
    if (value === undefined || value === null) return;
    if (q.type === "short") {
      const input = $("input[type=text]", root);
      if (input) input.value = value;
      return;
    }
    const values = q.type === "truefalse"
      ? [value === true ? 0 : 1]
      : (Array.isArray(value) ? value : [value]);
    $$("input", root).forEach((el) => {
      if (values.includes(Number(el.value))) el.checked = true;
    });
  }

  function updatePalette() {
    let n = 0;
    st.questions.forEach((q, i) => {
      const done = st.answers[q.id] !== undefined;
      if (done) n++;
      const pal = $(`[data-pal="${i}"]`);
      if (pal) pal.classList.toggle("answered", done);
    });
    const count = $("#assess-answered");
    if (count) count.textContent = String(n);
  }
  updatePalette();

  $$("[data-pal]").forEach((b) => b.addEventListener("click", () => {
    const el = $(`#aq-${b.dataset.pal}`);
    if (el) el.scrollIntoView({ behavior: "smooth", block: "start" });
  }));

  const fmtLeft = () => {
    if (!st.deadline) return "--:--";
    const left = Math.max(0, Math.floor((st.deadline - Date.now()) / 1000));
    return fmtClock(left);
  };
  const tick = () => {
    const el = $("#assess-timer");
    if (!el) return;
    const left = st.deadline ? Math.floor((st.deadline - Date.now()) / 1000) : 0;
    el.textContent = fmtLeft();
    el.classList.toggle("low", left <= 300);
    if (left <= 0 && !st.timeoutSent) {
      st.timeoutSent = true;
      clearInterval(st.timer);
      toast("Time is up — submitting.");
      submitAttempt(true);
    }
  };
  clearInterval(st.timer);
  st.timer = setInterval(tick, 1000);
  tick();

  $("#assess-submit").addEventListener("click", () => submitAttempt(false));
}

async function submitAttempt(force) {
  const st = S.assess;
  if (!st || st.submitted) return;
  if (!force && !confirm(`Submit now? ${st.questions.length - Object.keys(st.answers).length} question(s) are unanswered.`)) return;
  st.submitted = true;
  clearInterval(st.timer);
  const btn = $("#assess-submit");
  if (btn) { btn.disabled = true; btn.textContent = "Grading…"; }
  try {
    const res = await api(`/api/assessments/${encodeURIComponent(st.course.slug)}/${encodeURIComponent(st.assessment.id)}/submit`, {
      method: "POST",
      body: JSON.stringify({ attempt_id: st.attempt_id, answers: st.answers, practice: !!st.practice }),
    });
    localStorage.removeItem(`loop.assess.${st.assessment.id}`);
    renderAssessResults(res, st);
    ensureBoot(true).then(() => { renderSidebar(); renderTopbar(); }).catch(() => {});
  } catch (e) {
    st.submitted = false;
    if (btn) { btn.disabled = false; btn.textContent = "Submit"; }
    toast(e.message || "Could not submit");
  }
}

function renderAssessResults(res, st) {
  const stage = $("#assess-stage");
  if (!stage) return;
  const a = st.assessment;
  const byId = Object.fromEntries(st.questions.map((q) => [q.id, q]));
  const practice = !!(res.practice || st.practice);
  const verdict = practice
    ? (res.passed ? "Practice · above the pass mark" : "Practice · not recorded")
    : res.passed ? "Passed" : res.late ? "Late — marked failed" : "Not passed";
  stage.innerHTML = `
    <div class="assess-result ${res.passed ? "ok" : "bad"}">
      <div class="verdict">${esc(verdict)}</div>
      <div class="scoreline"><strong>${res.score}</strong> / ${res.max_score} · ${res.pct}% · pass ${Math.round(res.pass * 100)}%</div>
      ${practice ? `<div class="review-note">This was a practice run. It is not stored, does not use an attempt, and cannot be recorded as a pass.</div>` : ""}
      ${res.results.some((r) => !r.correct) ? `<div class="review-note">Every missed question is explained below. Review, then retake when ready.</div>` : `<div class="review-note">Every question correct. That is the whole test.</div>`}
    </div>
    <div class="assess-review">
      ${res.results.map((r, i) => {
        const q = byId[r.id];
        return `<section class="review-q ${r.correct ? "ok" : "bad"}">
          <div class="rq-head"><span class="mono tiny faint">${i + 1}</span>
            <span class="chip ${r.correct ? "green" : "red"}">${r.correct ? "correct" : "missed"}</span></div>
          <div class="rq-prompt">${esc(q ? q.prompt : r.id)}</div>
          <div class="rq-answer faint">Answer: ${esc(q ? answerLabel(q, r.answer) : String(r.answer))}</div>
          ${r.explanation ? `<div class="rq-expl">${esc(r.explanation)}</div>` : ""}
        </section>`;
      }).join("")}
    </div>
    <div class="row" style="margin-top:16px">
      <a class="btn" href="#/c/${esc(st.course.slug)}">Back to course</a>
      ${practice || (!res.passed && a.kind !== "check")
        ? `<button class="btn primary" id="assess-retry">${practice ? "Practice again" : "Try again"}</button>` : ""}
    </div>`;
  const retry = $("#assess-retry");
  if (retry) retry.addEventListener("click", async () => {
    try {
      const s = await api(`/api/assessments/${encodeURIComponent(st.course.slug)}/${encodeURIComponent(a.id)}/start`, {
        method: "POST", body: JSON.stringify({ practice }),
      });
      S.assess = {
        course: st.course, assessment: a, attempt_id: s.attempt_id,
        practice: !!s.practice,
        questions: s.questions || [], answers: {},
        deadline: s.deadline ? new Date(s.deadline) : null,
        timer: null, submitted: false, timeoutSent: false,
      };
      renderAssessForm();
    } catch (e) { toast(e.message || "Could not start"); }
  });
}

/* ---------------------------------------------------------------- problems */
async function viewProblems(courseSlug) {
  const c = courseBySlug(courseSlug);
  if (!c) { view().innerHTML = emptyState("No such course", "", `<a class="btn" href="#/">Back home</a>`); return; }
  applyAccent(c.accent);
  document.title = `Problems — ${c.title}`;
  const data = await api(`/api/problems?course=${encodeURIComponent(courseSlug)}`);
  const rows = data.problems || [];
  view().innerHTML = `<div class="problems-wrap">
    <div class="section-head" style="margin-top:0">
      <h2 class="display" style="font-size:32px">Problems</h2>
      <span class="spacer"></span>
      <a class="btn ghost" href="#/c/${esc(c.slug)}">← ${esc(c.title)}</a>
    </div>
    <p class="faint" style="max-width:640px">Small retrieval exercises, not interview puzzles. Run the visible cases, then submit against the hidden ones. Your code stays on this machine.</p>
    <div class="problem-list">
      ${rows.length ? rows.map((p) => `<a class="problem-row ${p.solved ? "solved" : ""}" href="#/c/${esc(c.slug)}/problems/${esc(p.id)}">
        <span class="checkmark">${p.solved ? icon("check", "sm") : ""}</span>
        <span class="pt"><span class="t">${esc(p.title)}</span>
          <span class="tags">${p.tags.map((t) => `<span class="chip">${esc(t)}</span>`).join("")}</span></span>
        <span class="chip ${p.difficulty === "easy" ? "" : "accent"}">${esc(p.difficulty)}</span>
        <span class="mono tiny faint">${p.hidden_count} hidden</span>
      </a>`).join("") : emptyState("No problems yet", "Add YAML under content/<course>/problems/.", "")}
    </div></div>`;
}

async function viewProblem(courseSlug, pid) {
  const c = courseBySlug(courseSlug);
  if (!c) { view().innerHTML = emptyState("No such course", "", `<a class="btn" href="#/">Back home</a>`); return; }
  applyAccent(c.accent);
  let data;
  try {
    data = await api(`/api/problems/${encodeURIComponent(pid)}`);
  } catch (e) {
    view().innerHTML = emptyState("No such problem", e.message || "", `<a class="btn" href="#/c/${esc(c.slug)}/problems">All problems</a>`);
    return;
  }
  const p = data.problem;
  document.title = `${p.title} — Problems`;
  const storeKey = `loop.code.${p.id}`;
  const code = localStorage.getItem(storeKey) || p.starter || "";
  const judge = data.judge || {};

  view().innerHTML = `<div class="problem-wrap">
    <div class="section-head" style="margin-top:0">
      <h2 class="display" style="font-size:30px">${esc(p.title)}</h2>
      <span class="spacer"></span>
      <span class="chip ${p.difficulty === "easy" ? "" : "accent"}">${esc(p.difficulty)}</span>
      <a class="btn ghost" href="#/c/${esc(c.slug)}/problems">← Problems</a>
    </div>
    ${judge.available ? "" : `<div class="notice">Judge unavailable: ${esc(judge.detail || "network isolation required")}. Code will not run.</div>`}
    <div class="problem-layout">
      <article class="problem-brief">
        <div class="prose problem-prompt" id="problem-prompt">${esc(p.prompt)}</div>
        ${p.cases.length ? `<div class="examples"><div class="k">Visible cases</div>
          ${p.cases.map((x) => `<div class="example"><span class="name">${esc(x.name)}</span>
            <span class="mono tiny">${x.stdin !== undefined ? `stdin: ${esc(x.stdin)}` : `args: ${esc(JSON.stringify(x.args))}`}</span>
            <span class="mono tiny green">${x.stdin !== undefined ? `out: ${esc(x.expected_stdout)}` : `→ ${esc(JSON.stringify(x.expected))}`}</span></div>`).join("")}</div>` : ""}
        <div class="hints-box">
          <div class="k">Hints</div>
          ${p.hints.length ? `<div id="hints"></div><button class="btn ghost sm" id="hint-btn">Show hint</button>` : `<p class="faint">No hints. Read the cases.</p>`}
        </div>
        <div class="solution-box">
          <button class="btn ghost sm" id="solution-btn">Show solution</button>
          <pre id="solution-code" class="hidden"></pre>
        </div>
        ${p.solved ? `<div class="notice green">Solved. The hidden cases are visible in a submit result.</div>` : ""}
      </article>
      <section class="problem-work">
        <div class="editor-bar"><span class="k">${esc(p.mode)}${p.function ? ` · ${esc(p.function)}` : ""}</span><span class="spacer"></span><span class="mono tiny faint" id="code-count"></span></div>
        <textarea id="code" class="code-editor" spellcheck="false" autocomplete="off" autocapitalize="off" wrap="off">${esc(code)}</textarea>
        <div class="row" style="margin-top:10px">
          <button class="btn" id="run-btn">Run visible</button>
          <button class="btn primary" id="submit-btn">Submit all</button>
          <span class="spacer"></span>
          <button class="btn ghost sm" id="reset-code">Reset</button>
        </div>
        <div id="judge-out" class="judge-out"></div>
      </section>
    </div></div>`;

  const promptEl = $("#problem-prompt");
  try { promptEl.innerHTML = await renderMd(p.prompt); } catch { /* keep escaped */ }

  const ta = $("#code");
  const count = () => {
    const n = ta.value.split("\n").length;
    $("#code-count").textContent = `${n} line${n === 1 ? "" : "s"} · ${ta.value.length} chars`;
  };
  count();
  let saveTimer = null;
  ta.addEventListener("input", () => {
    count();
    clearTimeout(saveTimer);
    saveTimer = setTimeout(() => localStorage.setItem(storeKey, ta.value), 350);
  });
  $("#reset-code").addEventListener("click", () => {
    if (!confirm("Reset the editor to the starter code?")) return;
    ta.value = p.starter || "";
    localStorage.setItem(storeKey, ta.value);
    count();
  });

  let hintIndex = 0;
  const hintBtn = $("#hint-btn");
  if (hintBtn) hintBtn.addEventListener("click", () => {
    if (hintIndex >= p.hints.length) return;
    const div = document.createElement("div");
    div.className = "hint";
    div.textContent = p.hints[hintIndex++];
    $("#hints").appendChild(div);
    if (hintIndex >= p.hints.length) hintBtn.classList.add("hidden");
  });

  $("#solution-btn").addEventListener("click", async () => {
    if (!confirm("Show the reference solution? Try the problem first if you can.")) return;
    try {
      const res = await api(`/api/problems/${encodeURIComponent(p.id)}/solution`, {
        method: "POST", body: JSON.stringify({ confirm: true }),
      });
      const pre = $("#solution-code");
      pre.textContent = res.solution;
      pre.classList.remove("hidden");
      $("#solution-btn").classList.add("hidden");
    } catch (e) { toast(e.message || "Could not load solution"); }
  });

  const run = async (submit) => {
    const out = $("#judge-out");
    const btn = submit ? $("#submit-btn") : $("#run-btn");
    btn.disabled = true;
    out.innerHTML = `<div class="judge-pending"><span class="dot"></span> ${submit ? "Running all cases" : "Running visible cases"}…</div>`;
    try {
      const res = await api(`/api/problems/${encodeURIComponent(p.id)}/${submit ? "submit" : "run"}`, {
        method: "POST",
        body: JSON.stringify({ code: ta.value }),
      });
      renderJudgeOut(out, res, p, submit);
      if (submit && res.passed) toast("Solved. All cases passed.");
    } catch (e) {
      out.innerHTML = `<div class="judge-error">${esc(e.message || "Judge failed")}</div>`;
    } finally {
      btn.disabled = false;
    }
  };
  $("#run-btn").addEventListener("click", () => run(false));
  $("#submit-btn").addEventListener("click", () => run(true));
}

function renderJudgeOut(out, res, p, submit) {
  const verdict = res.passed ? `<span class="green">passed</span>` : `<span class="red">${esc(res.status)}</span>`;
  const rows = (res.results || []).map((r) => {
    const caseData = r.case;
    const hidden = r.hidden && !caseData;
    let detail = "";
    if (caseData) {
      if (caseData.stdin !== undefined) {
        detail = `<div class="jc-io"><span>stdin</span><pre>${esc(caseData.stdin)}</pre><span>expected</span><pre>${esc(caseData.expected_stdout)}</pre></div>`;
      } else {
        detail = `<div class="jc-io"><span>args</span><pre>${esc(JSON.stringify(caseData.args))}</pre><span>expected</span><pre>${esc(JSON.stringify(caseData.expected))}</pre></div>`;
      }
    }
    return `<div class="judge-case ${r.passed ? "ok" : "bad"}">
      <span class="jc-name">${esc(r.name)}${r.hidden ? ` <span class="chip">hidden</span>` : ""}</span>
      <span class="spacer"></span><span class="jc-status">${r.passed ? "passed" : "failed"}</span>
      ${r.error ? `<div class="jc-err">${esc(r.error)}</div>` : ""}
      ${detail}
    </div>`;
  }).join("");
  out.innerHTML = `<div class="judge-summary">
      <span class="mono">${verdict}</span>
      <span class="faint">${res.runtime_ms} ms</span>
      ${submit ? `<span class="faint">· ${res.results.filter((r) => r.passed).length}/${res.results.length} cases</span>` : ""}
      ${res.error ? `<span class="red">· ${esc(res.error)}</span>` : ""}
    </div>
    ${rows}
    ${res.stderr ? `<details class="judge-log"><summary>stderr</summary><pre>${esc(res.stderr)}</pre></details>` : ""}
    ${res.stdout ? `<details class="judge-log"><summary>stdout</summary><pre>${esc(res.stdout)}</pre></details>` : ""}`;
}

/* ------------------------------------------------------------------ deck */
async function viewDeck(slug) {
  const c = courseBySlug(slug);
  if (!c) { view().innerHTML = emptyState("No such course", "", `<a class="btn" href="#/">Back home</a>`); return; }
  applyAccent(c.accent);
  document.title = `Flashcards — ${c.title}`;
  const data = await api(`/api/deck/${encodeURIComponent(slug)}`);
  const due = data.cards.filter((x) => x.due);
  S.deck = {
    course: c,
    queue: due.length ? due.slice() : [],
    mode: "due",
    total: data.total,
    i: 0,
    flipped: false,
    graded: 0,
    startDue: due.length,
  };

  view().innerHTML = `<div class="deck-wrap">
    <div class="deck-top">
      <span class="eyebrow">${esc(c.title)}</span>
      <span class="spacer"></span>
      <span class="mono tiny faint" id="deck-count"></span>
    </div>
    <div class="deck-progress"><i id="deck-bar" style="width:0%"></i></div>
    <div id="deck-stage" style="margin-top:18px"></div>
    <div id="deck-grades"></div>
    <div class="row" style="margin-top:16px">
      <a class="btn ghost sm" href="#/c/${esc(c.slug)}">← Back to course</a>
      <span class="spacer"></span>
      <button class="btn ghost sm" id="deck-again">Review anyway</button>
    </div>
  </div>`;
  drawDeck();
  $("#deck-again").addEventListener("click", () => {
    S.deck.queue = data.cards.slice();
    S.deck.i = 0;
    S.deck.mode = "all";
    S.deck.graded = 0;
    drawDeck();
  });
}

function drawDeck() {
  const d = S.deck;
  if (!d) return;
  const stage = $("#deck-stage");
  const grades = $("#deck-grades");
  const count = $("#deck-count");
  const bar = $("#deck-bar");
  if (!stage) return;
  const q = d.queue[d.i];
  const left = d.queue.length - d.i;
  if (count) count.textContent = `${Math.min(d.i + 1, d.queue.length)} / ${d.queue.length} ${d.mode === "due" ? "due" : ""}`;
  if (bar) bar.style.width = `${pct(d.i, d.queue.length)}%`;

  if (!q) {
    stage.innerHTML = `<div class="empty"><h2>All caught up.</h2>
      <p>${d.mode === "due" ? "No cards are due right now. Reviewing early is allowed, not required." : "That's the deck."}</p>
      <a class="btn" href="#/c/${esc(d.course.slug)}/deck">Back to deck</a></div>`;
    grades.innerHTML = "";
    return;
  }

  stage.innerHTML = `<div class="flashcard ${d.flipped ? "flipping" : ""}" id="flashcard" tabindex="0">
    <div class="side">${d.flipped ? "Back" : "Front"} · ${esc(q.tag || "general")}</div>
    <div class="front ${d.flipped ? "hidden" : ""}">${esc(q.front)}</div>
    <div class="back ${d.flipped ? "" : "hidden"}">${esc(q.back)}</div>
    <div class="hint">${d.flipped ? "" : "Click or press space to reveal"}</div>
  </div>`;
  grades.innerHTML = d.flipped ? `
    <div class="grade-row">
      <button class="btn danger" data-grade="0">Again<small>1</small></button>
      <button class="btn" data-grade="1">Hard<small>2</small></button>
      <button class="btn" data-grade="2">Good<small>3</small></button>
      <button class="btn primary" data-grade="3">Easy<small>4</small></button>
    </div>` : `<div class="row" style="margin-top:14px"><span class="mono tiny faint">Grade keys 1–4 appear after you reveal.</span></div>`;

  const card = $("#flashcard");
  card.addEventListener("click", flipCard);
  card.addEventListener("keydown", (e) => { if (e.key === " " || e.key === "Enter") { e.preventDefault(); flipCard(); } });
  $$("[data-grade]").forEach((b) => b.addEventListener("click", () => gradeCard(Number(b.dataset.grade))));
  S.onSpace = () => { if (!S.deck.flipped) { flipCard(); return true; } return false; };
}

function flipCard() {
  if (!S.deck || S.deck.flipped) return;
  S.deck.flipped = true;
  drawDeck();
}

async function gradeCard(grade) {
  const d = S.deck;
  if (!d) return;
  const card = d.queue[d.i];
  if (!card) return;
  try {
    const res = await api("/api/review", {
      method: "POST",
      body: JSON.stringify({ course: d.course.slug, card_id: card.id, grade }),
    });
    const label = res.interval >= 1 ? `+${Math.round(res.interval)}d` : "+10m";
    d.i++;
    d.flipped = false;
    d.graded++;
    drawDeck();
    toast(`Graded ${label}`);
    ensureBoot(true).then(() => renderTopbar()).catch(() => {});
  } catch (e) {
    toast(e.message || "Could not grade");
  }
}

/* ----------------------------------------------------------------- notes */
function noteFiltersHTML() {
  const n = S.notes;
  const chips = [
    ["", "All"], ["session", "Sessions"], ["daily", "Daily"], ["scratch", "Scratch"],
  ];
  return `<div class="filter-row">
    ${chips.map(([k, l]) => `<button class="chip chip-btn" data-kind="${k}" aria-pressed="${n.kind === k && !n.pinned}">${l}</button>`).join("")}
    <button class="chip chip-btn" data-pinned="1" aria-pressed="${n.pinned}">Pinned</button>
  </div>
  ${n.tags.length ? `<div class="tag-row">${n.tags.map((t) => `<button class="chip chip-btn" data-tag="${esc(t.tag)}" aria-pressed="${n.tag === t.tag}">${esc(t.tag)} · ${t.count}</button>`).join("")}</div>` : ""}`;
}

function noteListHTML() {
  const n = S.notes;
  if (!n.list.length) {
    return `<div class="empty small" style="border:0"><h2>Nothing here yet.</h2>
      <p>${n.q || n.tag || n.kind ? "No notes match. Try a shorter query." : "Your confusion log starts with one line."}</p></div>`;
  }
  return n.list.map((x) => `<button class="note-row ${n.activeId === x.id ? "active" : ""}" data-note="${x.id}">
    <div class="t"><span class="kinddot ${esc(x.kind)}"></span><span>${esc(x.title || "Untitled")}</span>
      ${x.pinned ? `<span class="pin">${icon("check", "sm")}</span>` : ""}</div>
    <div class="x">${esc(x.excerpt || "Empty note")}</div>
    <div class="m"><span>${relTime(x.updated_at)}</span>${x.course ? `<span>· ${esc(x.course)}</span>` : ""}${x.tags ? `<span>· ${esc(x.tags.split(",")[0].trim())}</span>` : ""}</div>
  </button>`).join("");
}

async function loadNoteList() {
  const n = S.notes;
  const q = new URLSearchParams();
  if (n.q) q.set("q", n.q);
  if (n.kind) q.set("kind", n.kind);
  if (n.tag) q.set("tag", n.tag);
  if (n.pinned) q.set("pinned", "true");
  if (n.course) q.set("course", n.course);
  if (n.session) q.set("session", n.session);
  const [list, tags] = await Promise.all([
    api(`/api/notes?${q.toString()}`),
    api("/api/notes/tags"),
  ]);
  n.list = list.notes || [];
  n.tags = tags.tags || [];
  const listEl = $("#note-list");
  if (listEl) listEl.innerHTML = noteListHTML();
  const filterEl = $("#note-filters");
  if (filterEl) filterEl.innerHTML = noteFiltersHTML();
  wireNoteRows();
  wireFilters();
}

function wireNoteRows() {
  $$("[data-note]").forEach((b) => b.addEventListener("click", () => go(`#/notes/${b.dataset.note}`)));
}

function wireFilters() {
  $$("[data-kind]").forEach((b) => b.addEventListener("click", () => {
    S.notes.kind = b.dataset.kind;
    S.notes.pinned = false;
    loadNoteList();
  }));
  $$("[data-pinned]").forEach((b) => b.addEventListener("click", () => {
    S.notes.pinned = !S.notes.pinned;
    loadNoteList();
  }));
  $$("[data-tag]").forEach((b) => b.addEventListener("click", () => {
    S.notes.tag = S.notes.tag === b.dataset.tag ? "" : b.dataset.tag;
    loadNoteList();
  }));
}

async function viewNotes(r) {
  const n = S.notes;
  n.course = r.params.get("course") || "";
  n.session = r.params.get("session") || "";
  if (r.name === "note" && r.id) n.activeId = r.id;

  await loadNoteList();
  let active = n.list.find((x) => x.id === n.activeId);
  if (!active && n.list.length) { active = n.list[0]; n.activeId = active.id; }

  let full = null;
  if (active) {
    try { full = await api(`/api/notes/${active.id}`); } catch { full = null; }
  }

  view().innerHTML = `<div class="notes-layout ${r.name === "note" ? "note-open" : ""}">
    <div class="notes-pane">
      <div class="notes-pane-head">
        <div class="row" style="gap:6px">
          <input class="notes-search" id="note-q" type="search" placeholder="Search notes…" value="${esc(n.q)}" aria-label="Search notes">
          <button class="btn icon sm" id="note-new" aria-label="New note">+</button>
        </div>
        <div class="row" style="gap:6px;margin-top:7px">
          <button class="btn ghost sm" id="note-today">Today</button>
          <button class="btn ghost sm" id="note-export">Export .md</button>
        </div>
        <div id="note-filters">${noteFiltersHTML()}</div>
        ${n.course ? `<div class="row" style="margin-top:8px"><span class="chip accent">${esc(n.course)}${n.session ? ` · ${esc(n.session)}` : ""}</span>
          <button class="chip chip-btn" id="clear-scope">clear</button></div>` : ""}
      </div>
      <div class="note-list" id="note-list">${noteListHTML()}</div>
    </div>
    <div class="editor" id="editor"></div>
  </div>`;

  wireNotesPane();
  renderEditor(full);

  if (full) {
    S.notes.activeId = full.id;
    S.notes.view = n.view || "edit";
  }
}

function wireNotesPane() {
  const n = S.notes;
  let timer = null;
  const q = $("#note-q");
  q.addEventListener("input", () => {
    n.q = q.value;
    clearTimeout(timer);
    timer = setTimeout(loadNoteList, 220);
  });
  $("#note-new").addEventListener("click", async () => {
    const note = await api("/api/notes", { method: "POST", body: JSON.stringify({ kind: "scratch", title: "" }) });
    go(`#/notes/${note.id}`);
  });
  $("#note-today").addEventListener("click", async () => {
    const note = await api("/api/notes/daily", { method: "POST" });
    go(`#/notes/${note.id}`);
  });
  $("#note-export").addEventListener("click", downloadNotes);
  const clear = $("#clear-scope");
  if (clear) clear.addEventListener("click", () => go("#/notes"));
}

function renderEditor(note) {
  const host = $("#editor");
  if (!host) return;
  if (!note) {
    host.innerHTML = `<div class="empty" style="border:0;margin:auto">
      <h2>No note open.</h2><p>Start one, or pick a row. Notes are plain markdown and stay on this machine.</p>
      <button class="btn primary" id="editor-new">New note</button></div>`;
    const b = $("#editor-new");
    if (b) b.addEventListener("click", async () => {
      const n = await api("/api/notes", { method: "POST", body: JSON.stringify({ kind: "scratch", title: "" }) });
      go(`#/notes/${n.id}`);
    });
    return;
  }

  const linked = note.course && note.session ? sessionLabel(note.course, note.session) : null;
  host.innerHTML = `
    <div class="editor-head">
      <a class="btn ghost sm mobile-back" href="#/notes">← All notes</a>
      <input class="editor-title" id="ed-title" value="${esc(note.title)}" placeholder="Untitled" aria-label="Note title">
      <div class="editor-meta">
        <select id="ed-kind" aria-label="Note kind">
          ${["session", "daily", "scratch"].map((k) => `<option value="${k}" ${note.kind === k ? "selected" : ""}>${k}</option>`).join("")}
        </select>
        ${linked ? `<a class="chip accent" href="#/c/${esc(note.course)}/s/${esc(note.session)}">${esc(linked.course.title)} · Day ${esc(linked.session.day)}</a>` : ""}
        <input class="tag-input" id="ed-tags" value="${esc(note.tags)}" placeholder="tags, comma, separated" aria-label="Tags">
        <span class="spacer"></span>
        <button class="btn icon sm" id="ed-pin" aria-label="Pin note">${note.pinned ? "★" : "☆"}</button>
      </div>
    </div>
    <div class="editor-toolbar">
      <button class="tb" data-md="bold" title="Bold">B</button>
      <button class="tb" data-md="italic" title="Italic"><i>I</i></button>
      <button class="tb" data-md="code" title="Code">` + "`" + `</button>
      <button class="tb" data-md="list" title="List">≡</button>
      <button class="tb" data-md="quote" title="Quote">”</button>
      <button class="tb" data-md="link" title="Link">↗</button>
      <span class="sep"></span>
      <div class="seg" id="ed-view">
        <button data-view="edit" aria-pressed="${S.notes.view === "edit"}">Edit</button>
        <button data-view="split" aria-pressed="${S.notes.view === "split"}">Split</button>
        <button data-view="preview" aria-pressed="${S.notes.view === "preview"}">Preview</button>
      </div>
      <span class="spacer"></span>
      <button class="btn ghost sm" id="ed-download">Download</button>
      <button class="btn danger sm" id="ed-delete">Delete</button>
    </div>
    <div class="editor-body ${S.notes.view}" id="ed-body">
      <textarea id="ed-text" spellcheck="true" placeholder="Write it in your own words.">${esc(note.body)}</textarea>
      <div class="editor-preview prose" id="ed-preview"></div>
    </div>
    <div class="editor-foot">
      <span id="ed-status">Saved</span>
      <span class="spacer"></span>
      <span id="ed-count">${note.body.trim() ? note.body.trim().split(/\s+/).length : 0} words</span>
      <span class="faint">· ${note.kind}</span>
    </div>`;

  const bodyEl = $("#ed-body");
  const ta = $("#ed-text");
  const prev = $("#ed-preview");
  const status = $("#ed-status");
  let timer = null, previewTimer = null, saved = note.body, deletedArmed = false;

  const setView = (v) => {
    S.notes.view = v;
    bodyEl.className = `editor-body ${v}`;
    $$("#ed-view button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.view === v)));
    if (v !== "edit") renderPreview();
  };

  const renderPreview = async () => {
    if (S.notes.view === "edit") return;
    try { prev.innerHTML = await renderMd(ta.value); } catch { prev.innerHTML = `<p class="faint">Preview unavailable.</p>`; }
  };

  const save = async (immediate = false) => {
    clearTimeout(timer);
    const payload = {
      title: $("#ed-title").value,
      body: ta.value,
      tags: $("#ed-tags").value,
      kind: $("#ed-kind").value,
    };
    if (payload.body === saved && !immediate) { status.textContent = "Saved"; return; }
    status.textContent = "Saving…";
    try {
      const updated = await api(`/api/notes/${note.id}`, { method: "PATCH", body: JSON.stringify(payload) });
      saved = updated.body;
      status.textContent = "Saved · just now";
      note.title = updated.title;
      note.tags = updated.tags;
      updateRow(updated);
    } catch {
      status.textContent = "Couldn't save — text kept";
      status.style.color = "var(--red)";
    }
  };
  S.notes.flush = () => save(true);

  const updateRow = (u) => {
    const row = $(`[data-note="${u.id}"]`);
    if (!row) return;
    const t = $(".t span:nth-child(2)", row);
    if (t) t.textContent = u.title || "Untitled";
    const x = $(".x", row);
    if (x) x.textContent = (u.body || "").replace(/[#*_`>\-]/g, "").slice(0, 160) || "Empty note";
  };

  ta.addEventListener("input", () => {
    const n = ta.value.trim() ? ta.value.trim().split(/\s+/).length : 0;
    $("#ed-count").textContent = `${n} words`;
    status.textContent = "Saving…";
    clearTimeout(timer);
    timer = setTimeout(save, 700);
    clearTimeout(previewTimer);
    previewTimer = setTimeout(renderPreview, 400);
  });
  ta.addEventListener("blur", () => save());

  $("#ed-title").addEventListener("input", () => { clearTimeout(timer); timer = setTimeout(save, 700); });
  $("#ed-tags").addEventListener("change", () => save(true));
  $("#ed-kind").addEventListener("change", () => save(true));
  $("#ed-pin").addEventListener("click", async () => {
    const pinned = !note.pinned;
    try {
      await api(`/api/notes/${note.id}`, { method: "PATCH", body: JSON.stringify({ pinned }) });
      note.pinned = pinned;
      $("#ed-pin").textContent = pinned ? "★" : "☆";
      toast(pinned ? "Pinned" : "Unpinned");
      loadNoteList();
    } catch (e) { toast(e.message || "Could not pin"); }
  });

  $$("#ed-view button").forEach((b) => b.addEventListener("click", () => setView(b.dataset.view)));
  $$("[data-md]").forEach((b) => b.addEventListener("click", () => insertMd(ta, b.dataset.md)));
  setView(S.notes.view);

  $("#ed-download").addEventListener("click", () => {
    const blob = new Blob([`# ${$("#ed-title").value || "Untitled"}\n\n${ta.value}\n`], { type: "text/markdown" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `${($("#ed-title").value || "note").replace(/[^\w\-]+/g, "-").toLowerCase()}.md`;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  });

  $("#ed-delete").addEventListener("click", async () => {
    const btn = $("#ed-delete");
    if (!deletedArmed) {
      deletedArmed = true;
      btn.textContent = "Really delete?";
      setTimeout(() => { deletedArmed = false; btn.textContent = "Delete"; }, 3200);
      return;
    }
    try {
      await api(`/api/notes/${note.id}`, { method: "DELETE" });
      toast("Note deleted");
      S.notes.activeId = null;
      S.notes.flush = null;
      go("#/notes");
    } catch (e) { toast(e.message || "Could not delete"); }
  });

}

function insertMd(ta, kind) {
  const start = ta.selectionStart, end = ta.selectionEnd;
  const sel = ta.value.slice(start, end);
  const wrappers = {
    bold: ["**", "**", "bold"],
    italic: ["*", "*", "italic"],
    code: ["`", "`", "code"],
    quote: ["> ", "", "quoted line"],
    link: ["[", "](https://)", sel || "text"],
  };
  let out;
  if (kind === "list") out = sel.split("\n").map((l) => `- ${l}`).join("\n");
  else {
    const [b, a, ph] = wrappers[kind];
    out = `${b}${sel || ph}${a}`;
  }
  ta.setRangeText(out, start, end, "end");
  ta.focus();
  ta.dispatchEvent(new Event("input"));
}

async function downloadNotes() {
  const text = await api("/api/notes/export");
  const blob = new Blob([text], { type: "text/markdown" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = "notes.md";
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}

/* -------------------------------------------------------------- roadmaps */
async function viewRoadmaps() {
  const data = await api("/api/roadmaps");
  const rms = data.roadmaps || [];
  view().innerHTML = `
    <div class="section-head" style="margin-top:0">
      <h2 class="display" style="font-size:32px">Roadmaps</h2>
      <span class="spacer"></span>
      <button class="btn primary" id="rm-new">+ New roadmap</button>
    </div>
    <div id="rm-form" class="card pad hidden" style="margin-bottom:16px">
      <div class="form-row"><label for="rm-title">Title</label><input class="input" id="rm-title" placeholder="Red Team → Operator"></div>
      <div class="form-row"><label for="rm-sub">Subtitle</label><input class="input" id="rm-sub" placeholder="9 months, proof-of-work at every step"></div>
      <div class="row"><button class="btn primary" id="rm-create">Create</button><button class="btn ghost" id="rm-cancel">Cancel</button></div>
    </div>
    <div class="rm-grid" id="rm-grid">
      ${rms.length ? rms.map((r) => {
        const st = roadmapStats(r);
        return `<div class="card hover rm-card" style="--accent:${esc(r.accent)}">
          <h3><a href="#/r/${r.id}">${esc(r.title)}</a></h3>
          <div class="sub">${esc(r.subtitle)}</div>
          <div class="bar"><i style="width:${clampPct(pct(st.done, st.total))}%"></i></div>
          <div class="meta"><span>${st.ms} milestones</span><span>${st.done}/${st.total} nodes</span></div>
          <div class="actions">
            <a class="btn sm" href="#/r/${r.id}">Open</a>
            <button class="btn sm ghost danger" data-del-rm="${r.id}">Delete</button>
          </div>
        </div>`;
      }).join("") : emptyState("No roadmaps yet", "Your goals cross courses. Encode them here.", "")}
    </div>`;

  $("#rm-new").addEventListener("click", () => $("#rm-form").classList.remove("hidden"));
  $("#rm-cancel").addEventListener("click", () => $("#rm-form").classList.add("hidden"));
  $("#rm-create").addEventListener("click", async () => {
    const title = $("#rm-title").value.trim();
    if (!title) { toast("Give it a title"); return; }
    try {
      const r = await api("/api/roadmaps", { method: "POST", body: JSON.stringify({ title, subtitle: $("#rm-sub").value.trim() }) });
      await refreshShell();
      go(`#/r/${r.id}`);
    } catch (e) { toast(e.message || "Could not create"); }
  });
  $$("[data-del-rm]").forEach((b) => b.addEventListener("click", async () => {
    if (!confirm("Delete this roadmap, its milestones, and its nodes?")) return;
    try {
      await api(`/api/roadmaps/${b.dataset.delRm}`, { method: "DELETE" });
      await refreshShell();
      viewRoadmaps();
    } catch (e) { toast(e.message || "Could not delete"); }
  }));
}

async function viewRoadmap(id) {
  const r = (S.boot.roadmaps || []).find((x) => x.id === id) || await api(`/api/roadmaps/${id}`);
  if (!r || !r.id) { view().innerHTML = emptyState("No such roadmap", "", `<a class="btn" href="#/roadmaps">All roadmaps</a>`); return; }
  applyAccent(r.accent);
  document.title = `${r.title} — The Loop`;
  const st = roadmapStats(r);

  const milestones = (r.milestones || []).map((m, mi) => {
    const done = (m.nodes || []).filter(nodeDone).length;
    return `<section class="milestone" data-ms="${m.id}">
      <div class="milestone-head">
        <span class="num">${String(mi + 1).padStart(2, "0")}</span>
        <h2 contenteditable="true" data-edit-ms-title="${m.id}">${esc(m.title)}</h2>
        <span class="count">${done}/${(m.nodes || []).length}</span>
        <button class="btn icon sm" data-ms-note="${m.id}" title="Edit note">✎</button>
        <button class="btn icon sm" data-ms-up="${m.id}" title="Move up">↑</button>
        <button class="btn icon sm" data-ms-down="${m.id}" title="Move down">↓</button>
        <button class="btn icon sm danger" data-ms-del="${m.id}" title="Delete milestone">✕</button>
      </div>
      <div class="add-node hidden" data-ms-confirm="${m.id}">
        <span class="small dim" style="flex:1">Delete milestone and its ${(m.nodes || []).length} node${(m.nodes || []).length === 1 ? "" : "s"}?</span>
        <button class="btn sm danger" data-ms-del-confirm="${m.id}">Delete</button>
        <button class="btn sm ghost" data-ms-cancel="${m.id}">Cancel</button>
      </div>
      ${m.note ? `<div class="milestone-note">${esc(m.note)}</div>` : ""}
      <div class="milestone-note hidden" data-ms-note-box="${m.id}">
        <textarea class="input" data-ms-note-input="${m.id}" placeholder="Why this milestone exists.">${esc(m.note)}</textarea>
        <button class="btn sm" data-ms-note-save="${m.id}">Save note</button>
      </div>
      ${(m.nodes || []).map((n, ni) => nodeRow(r, n, ni)).join("")}
      <div class="add-node">
        <input data-add-node="${m.id}" placeholder="Add a node — title, or title | course/session">
        <button class="btn sm" data-add-btn="${m.id}">Add</button>
      </div>
    </section>`;
  }).join("");

  view().innerHTML = `
    <header class="rm-head">
      <div class="body">
        <div class="eyebrow">Roadmap</div>
        <h1 contenteditable="true" data-edit-rm-title="${r.id}">${esc(r.title)}</h1>
        <div class="sub" contenteditable="true" data-edit-rm-sub="${r.id}">${esc(r.subtitle)}</div>
        <div class="rm-overall">
          <span class="mono tiny faint">${st.done}/${st.total}</span>
          <div class="bar"><i style="width:${clampPct(pct(st.done, st.total))}%"></i></div>
          <span class="mono tiny faint">${pct(st.done, st.total)}%</span>
        </div>
      </div>
      <div class="actions">
        <button class="btn" id="rm-add-ms">+ Add milestone</button>
        <a class="btn ghost" href="/api/roadmaps/export" download="roadmaps.yaml">Export YAML</a>
        <a class="btn ghost" href="#/roadmaps">← All</a>
      </div>
    </header>
    <div class="timeline" id="rm-timeline">
      ${milestones || emptyState("No milestones", "Add the first one.", "")}
    </div>
    <div class="card pad hidden" id="ms-form" style="margin-top:16px">
      <div class="form-row"><label for="ms-title">Milestone title</label><input class="input" id="ms-title" placeholder="Foundations"></div>
      <div class="row"><button class="btn primary" id="ms-create">Add</button><button class="btn ghost" id="ms-cancel">Cancel</button></div>
    </div>`;

  wireRoadmap(r);
}

function nodeRow(r, n, idx) {
  const ref = n.course && n.session ? sessionLabel(n.course, n.session) : null;
  const status = nodeDone(n) ? "done" : (n.status || "todo");
  return `<div class="node-row ${status}" data-node="${n.id}">
    <button class="status-toggle" data-toggle="${n.id}" aria-label="Cycle status" title="todo → doing → done">
      ${status === "done" ? icon("check", "sm") : ""}
    </button>
    <span class="t"><span contenteditable="true" data-node-title="${n.id}">${esc(n.title)}</span>
      ${ref ? `<small>${esc(ref.course.title)} · Day ${esc(ref.session.day)}</small>` : (n.course ? `<small>${esc(n.course)}</small>` : "")}
    </span>
    ${n.url ? `<a class="ext" href="${esc(n.url)}" target="_blank" rel="noopener noreferrer" title="Open link">${icon("arrow", "sm")}</a>` : ""}
    <span class="menu">
      <button data-node-edit="${n.id}" title="Edit links and note">✎</button>
      <button data-node-up="${n.id}" title="Move up">↑</button>
      <button data-node-down="${n.id}" title="Move down">↓</button>
      <button data-node-del="${n.id}" title="Delete node">✕</button>
    </span>
  </div>`;
}

function wireRoadmap(r) {
  const reload = async () => {
    await refreshShell();
    viewRoadmap(r.id);
  };

  const editText = (el, save) => {
    const original = el.textContent;
    el.addEventListener("keydown", (e) => {
      if (e.key === "Enter") { e.preventDefault(); el.blur(); }
      if (e.key === "Escape") { el.textContent = original; el.blur(); }
    });
    el.addEventListener("blur", async () => {
      const value = el.textContent.trim();
      if (value === original.trim()) return;
      try { await save(value); } catch (e) { el.textContent = original; toast(e.message || "Could not save"); }
    });
  };

  $$("[data-edit-rm-title]").forEach((el) => editText(el, async (v) => {
    await api(`/api/roadmaps/${r.id}`, { method: "PATCH", body: JSON.stringify({ title: v }) });
    r.title = v; await refreshShell();
  }));
  $$("[data-edit-rm-sub]").forEach((el) => editText(el, async (v) => {
    await api(`/api/roadmaps/${r.id}`, { method: "PATCH", body: JSON.stringify({ subtitle: v }) });
    r.subtitle = v;
  }));
  $$("[data-edit-ms-title]").forEach((el) => editText(el, async (v) => {
    await api(`/api/milestones/${el.dataset.editMsTitle}`, { method: "PATCH", body: JSON.stringify({ title: v }) });
    reload();
  }));
  $$("[data-node-title]").forEach((el) => editText(el, async (v) => {
    await api(`/api/nodes/${el.dataset.nodeTitle}`, { method: "PATCH", body: JSON.stringify({ title: v }) });
    reload();
  }));

  $$("[data-toggle]").forEach((b) => b.addEventListener("click", async () => {
    const id = Number(b.dataset.toggle);
    const node = findNode(r, id);
    if (!node) return;
    const order = ["todo", "doing", "done"];
    const next = order[(order.indexOf(node.status || "todo") + 1) % 3];
    try {
      await api(`/api/nodes/${id}`, { method: "PATCH", body: JSON.stringify({ status: next }) });
      node.status = next;
      await refreshShell();
      viewRoadmap(r.id);
    } catch (e) { toast(e.message || "Could not update"); }
  }));

  $$("[data-node-del]").forEach((b) => b.addEventListener("click", async () => {
    if (!confirm("Delete this node?")) return;
    try { await api(`/api/nodes/${b.dataset.nodeDel}`, { method: "DELETE" }); reload(); }
    catch (e) { toast(e.message || "Could not delete"); }
  }));

  const moveNode = async (id, dir) => {
    const node = findNode(r, id);
    if (!node) return;
    const ms = r.milestones.find((m) => m.id === node.milestone_id);
    const list = (ms.nodes || []).slice().sort((a, b) => a.position - b.position || a.id - b.id);
    const idx = list.findIndex((x) => x.id === id);
    const swap = list[idx + dir];
    if (!swap) return;
    try {
      await Promise.all([
        api(`/api/nodes/${node.id}`, { method: "PATCH", body: JSON.stringify({ position: swap.position }) }),
        api(`/api/nodes/${swap.id}`, { method: "PATCH", body: JSON.stringify({ position: node.position }) }),
      ]);
      reload();
    } catch (e) { toast(e.message || "Could not reorder"); }
  };
  $$("[data-node-up]").forEach((b) => b.addEventListener("click", () => moveNode(Number(b.dataset.nodeUp), -1)));
  $$("[data-node-down]").forEach((b) => b.addEventListener("click", () => moveNode(Number(b.dataset.nodeDown), 1)));

  $$("[data-node-edit]").forEach((b) => b.addEventListener("click", () => editNode(r, Number(b.dataset.nodeEdit), reload)));

  $$("[data-ms-del]").forEach((b) => b.addEventListener("click", () => {
    const box = $(`[data-ms-confirm="${b.dataset.msDel}"]`);
    if (box) box.classList.toggle("hidden");
  }));
  $$("[data-ms-cancel]").forEach((b) => b.addEventListener("click", () => {
    const box = $(`[data-ms-confirm="${b.dataset.msCancel}"]`);
    if (box) box.classList.add("hidden");
  }));
  $$("[data-ms-del-confirm]").forEach((b) => b.addEventListener("click", async () => {
    try { await api(`/api/milestones/${b.dataset.msDelConfirm}`, { method: "DELETE" }); reload(); }
    catch (e) { toast(e.message || "Could not delete"); }
  }));

  const moveMs = async (id, dir) => {
    const list = r.milestones.slice().sort((a, b) => a.position - b.position || a.id - b.id);
    const idx = list.findIndex((x) => x.id === id);
    const swap = list[idx + dir];
    if (!swap) return;
    const a = list[idx];
    try {
      await Promise.all([
        api(`/api/milestones/${a.id}`, { method: "PATCH", body: JSON.stringify({ position: swap.position }) }),
        api(`/api/milestones/${swap.id}`, { method: "PATCH", body: JSON.stringify({ position: a.position }) }),
      ]);
      reload();
    } catch (e) { toast(e.message || "Could not reorder"); }
  };
  $$("[data-ms-up]").forEach((b) => b.addEventListener("click", () => moveMs(Number(b.dataset.msUp), -1)));
  $$("[data-ms-down]").forEach((b) => b.addEventListener("click", () => moveMs(Number(b.dataset.msDown), 1)));

  $$("[data-ms-note]").forEach((b) => b.addEventListener("click", () => {
    const box = $(`[data-ms-note-box="${b.dataset.msNote}"]`);
    if (box) box.classList.toggle("hidden");
  }));
  $$("[data-ms-note-save]").forEach((b) => b.addEventListener("click", async () => {
    const id = b.dataset.msNoteSave;
    const val = $(`[data-ms-note-input="${id}"]`).value;
    try { await api(`/api/milestones/${id}`, { method: "PATCH", body: JSON.stringify({ note: val }) }); reload(); }
    catch (e) { toast(e.message || "Could not save"); }
  }));

  $("#rm-add-ms").addEventListener("click", () => $("#ms-form").classList.remove("hidden"));
  $("#ms-cancel").addEventListener("click", () => $("#ms-form").classList.add("hidden"));
  $("#ms-create").addEventListener("click", async () => {
    const title = $("#ms-title").value.trim();
    if (!title) { toast("Give it a title"); return; }
    try { await api(`/api/roadmaps/${r.id}/milestones`, { method: "POST", body: JSON.stringify({ title }) }); reload(); }
    catch (e) { toast(e.message || "Could not add"); }
  });

  const addNode = async (mid) => {
    const input = $(`[data-add-node="${mid}"]`);
    let title = input.value.trim();
    if (!title) return;
    let course = "", session = "";
    const parts = title.split("|").map((x) => x.trim());
    if (parts.length === 2 && parts[1].includes("/")) {
      [title] = parts;
      [course, session] = parts[1].split("/");
    }
    try {
      await api(`/api/milestones/${mid}/nodes`, {
        method: "POST",
        body: JSON.stringify({ title, course, session }),
      });
      reload();
    } catch (e) { toast(e.message || "Could not add node"); }
  };
  $$("[data-add-btn]").forEach((b) => b.addEventListener("click", () => addNode(b.dataset.addBtn)));
  $$("[data-add-node]").forEach((inp) => inp.addEventListener("keydown", (e) => {
    if (e.key === "Enter") { e.preventDefault(); addNode(inp.dataset.addNode); }
  }));
}

function findNode(r, id) {
  for (const m of r.milestones || []) for (const n of m.nodes || []) if (n.id === id) return { ...n, milestone_id: m.id };
  return null;
}

function editNode(r, id, reload) {
  const row = $(`[data-node="${id}"]`);
  const node = findNode(r, id);
  if (!row || !node) return;
  row.innerHTML = `<form style="width:100%;display:grid;gap:8px;padding:4px 0" id="node-form">
    <div class="form-row"><label>Title</label><input class="input" name="title" value="${esc(node.title)}"></div>
    <div class="row" style="gap:8px">
      <div class="form-row" style="flex:1"><label>URL</label><input class="input" name="url" value="${esc(node.url || "")}" placeholder="https://"></div>
      <div class="form-row" style="width:140px"><label>Course</label><input class="input" name="course" value="${esc(node.course || "")}" placeholder="networking"></div>
      <div class="form-row" style="width:160px"><label>Session</label><input class="input" name="session" value="${esc(node.session || "")}" placeholder="04-tcp-handshake"></div>
    </div>
    <div class="form-row"><label>Note</label><textarea class="input" name="note">${esc(node.note || "")}</textarea></div>
    <div class="row"><button class="btn primary sm" type="submit">Save</button><button class="btn ghost sm" type="button" id="node-cancel">Cancel</button></div>
  </form>`;
  $("#node-cancel").addEventListener("click", reload);
  $("#node-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    const payload = Object.fromEntries(fd.entries());
    try {
      await api(`/api/nodes/${id}`, { method: "PATCH", body: JSON.stringify(payload) });
      reload();
    } catch (err) { toast(err.message || "Could not save node"); }
  });
}

/* ---------------------------------------------------------------- tracks */
function viewTracks() {
  const tracks = S.boot.tracks || [];
  if (!tracks.length) {
    view().innerHTML = emptyState("No tracks yet", "content/tracks.yaml declares one quick and one deep course per track.", "");
    return;
  }
  const order = ["Foundations", "Software and systems", "Linux and operations", "Security", "Embedded"];
  const schools = [...order, ...new Set(tracks.map((t) => t.school).filter((s) => s && !order.includes(s)))];
  const missing = (track, variant) => String((track.missing || {})[variant] || "").trim();

  const cell = (track, variant) => {
    const slug = track[variant] || "";
    const c = courseBySlug(slug);
    if (!c) {
      const reason = missing(track, variant) || "Not authored yet.";
      return `<div class="pair-cell card missing">
        <div class="row"><span class="chip">${variant}</span><span class="chip draft">planned</span></div>
        <strong>Not authored</strong>
        <span class="sub">${esc(reason)}</span>
      </div>`;
    }
    const p = pct(c.totals.done, c.totals.sessions);
    return `<a class="pair-cell card hover" href="#/c/${esc(c.slug)}" style="--accent:${esc(c.accent)}">
      <div class="row"><span class="chip ${variant === "quick" ? "green" : "blue"}">${variant}</span>
        <span class="chip">${esc(c.level || c.status)}</span>
        <span class="spacer"></span><span class="mono tiny faint">${p}%</span></div>
      <strong>${esc(c.title)}</strong>
      <span class="sub">${esc(c.tagline)}</span>
      <span class="mono tiny faint">${c.totals.done}/${c.totals.sessions} sessions · ${fmtHours(c.totals.minutes)}</span>
    </a>`;
  };

  const groups = schools.map((school) => {
    const list = tracks.filter((t) => t.school === school);
    if (!list.length) return "";
    return `<div class="section-head"><h2>${esc(school)}</h2><span class="eyebrow">${list.length} track${list.length === 1 ? "" : "s"}</span></div>
      <div class="track-grid">${list.map((t) => `<section class="track card pad">
        <div class="track-head">
          <div><h3>${esc(t.title)}</h3><div class="mono tiny faint">${esc(t.slug)}</div></div>
          ${courseBySlug(t.quick) && courseBySlug(t.deep) ? `<span class="chip green">${icon("check", "sm")} pair</span>` : `<span class="chip draft">gap</span>`}
        </div>
        <div class="track-pair">${cell(t, "quick")}${cell(t, "deep")}</div>
      </section>`).join("")}</div>`;
  }).join("");

  view().innerHTML = `
    <div class="home-hero" style="padding-bottom:18px">
      <div class="eyebrow">The ladder</div>
      <h1 class="display" style="font-size:clamp(30px,4vw,44px)">Every track, <em>two ways in.</em></h1>
      <p class="sub">A quick course gets you moving and ships one artifact. The deep path builds the capability, the tests, and the capstone. Gaps are shown, not hidden.</p>
    </div>
    ${groups}`;
}

/* ----------------------------------------------------------------- stats */
async function viewStats() {
  const dump = await api("/api/export");
  const activity = S.boot.activity || {};
  const courses = allCourses();

  // heatmap: 26 weeks ending today, aligned to Sunday columns
  const end = new Date();
  end.setHours(0, 0, 0, 0);
  const start = new Date(end);
  start.setDate(start.getDate() - (26 * 7 - 1));
  start.setDate(start.getDate() - start.getDay());
  const cells = [];
  const d = new Date(start);
  while (d <= end) {
    const key = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
    const n = activity[key] || 0;
    const level = n === 0 ? 0 : n < 3 ? 1 : n < 6 ? 2 : n < 10 ? 3 : 4;
    cells.push(`<span class="heat-cell" data-l="${level}" title="${key}: ${n} event${n === 1 ? "" : "s"}"></span>`);
    d.setDate(d.getDate() + 1);
  }

  const days = Object.keys(activity).sort();
  let longest = 0, run = 0, prev = null;
  for (const day of days) {
    const cur = new Date(`${day}T00:00:00`);
    if (prev && (cur - prev) / 86400000 === 1) run++;
    else run = 1;
    longest = Math.max(longest, run);
    prev = cur;
  }

  const drillAcc = S.boot.drills.attempts ? Math.round((S.boot.drills.correct / S.boot.drills.attempts) * 100) : 0;
  const reviewed = (dump.reviews || []).reduce((n, r) => n + (r.reps || 0), 0);
  const notesN = (dump.notes || []).length;

  const bars = courses.map((c) => {
    const p = pct(c.totals.done, c.totals.sessions);
    return `<div class="bar-item">
      <div class="top"><span>${esc(c.title)}</span><span class="n">${c.totals.done}/${c.totals.sessions} · ${fmtHours(doneMinutes(c))}</span></div>
      <div class="bar"><i style="width:${clampPct(p)}%"></i></div>
    </div>`;
  }).join("");

  view().innerHTML = `
    <div class="section-head" style="margin-top:0"><h2 class="display" style="font-size:32px">Stats</h2></div>
    <div class="stat-grid">
      <div class="stat"><div class="n">${S.boot.streak}</div><div class="k">Current streak</div></div>
      <div class="stat"><div class="n">${longest}</div><div class="k">Longest streak</div></div>
      <div class="stat"><div class="n">${drillAcc}%</div><div class="k">Drill accuracy</div></div>
      <div class="stat"><div class="n">${reviewed}</div><div class="k">Cards reviewed</div></div>
      <div class="stat"><div class="n">${notesN}</div><div class="k">Notes written</div></div>
    </div>
    <div class="section-head"><h2>Activity</h2><span class="eyebrow">26 weeks</span></div>
    <div class="card pad">
      <div class="heatmap-wrap"><div class="heatmap">${cells.join("")}</div></div>
      <div class="heat-legend"><span>less</span>
        ${[0, 1, 2, 3, 4].map((l) => `<span class="heat-cell" data-l="${l}"></span>`).join("")}
        <span>more</span></div>
    </div>
    <div class="section-head"><h2>Courses</h2></div>
    <div class="card pad"><div class="bar-list">${bars || `<span class="faint">No courses yet.</span>`}</div></div>`;
}

/* -------------------------------------------------------------- settings */
async function viewSettings() {
  view().innerHTML = `
    <div class="section-head" style="margin-top:0"><h2 class="display" style="font-size:32px">Settings</h2></div>
    <div class="settings-grid">
      <section class="card settings-card">
        <h2>Privacy</h2>
        <p>Everything here stays on this machine. The server binds <code>127.0.0.1</code> only and the app makes no outbound requests: no fonts, no CDNs, no analytics, no crash reporting, no update checks.</p>
        <ul>
          <li>Progress, notes, reviews and activity live in <code>data/loop.db</code>.</li>
          <li>The database directory is <code>0700</code>; the file is <code>0600</code>.</li>
          <li>There are no accounts, cookies, or sessions. You are the only user by construction.</li>
          <li>Course content is plain files under <code>content/</code>; the app never edits them.</li>
        </ul>
      </section>
      <section class="card settings-card">
        <h2>Your data</h2>
        <p>Export a full JSON dump, or your notes as readable markdown. Back up by copying <code>data/loop.db</code> while the server is stopped:</p>
        <p><code>cp data/loop.db ~/loop-backup.db</code></p>
        <div class="row">
          <button class="btn" id="dl-json">Download JSON</button>
          <button class="btn" id="dl-notes">Download notes .md</button>
        </div>
      </section>
      <section class="card settings-card danger-zone">
        <h2>Reset all progress</h2>
        <p>Clears sessions, notes, reviews, drill results and activity. Roadmaps are kept. This cannot be undone.</p>
        <div class="row">
          <input class="input" id="reset-word" placeholder="type RESET" style="max-width:180px" aria-label="Type RESET to confirm">
          <button class="btn danger" id="reset-btn" disabled>Reset progress</button>
        </div>
      </section>
      <section class="card settings-card">
        <h2>Keyboard</h2>
        <p><code>⌘K</code> search · <code>⌘J</code> quick note · <code>j</code>/<code>k</code> next/previous session · <code>c</code> complete · <code>space</code> reveal or flip · <code>1–4</code> grade a card · <code>⌘S</code> save a note.</p>
      </section>
    </div>`;

  $("#dl-json").addEventListener("click", async () => {
    const data = await api("/api/export");
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "the-loop-export.json";
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  });
  $("#dl-notes").addEventListener("click", downloadNotes);

  const word = $("#reset-word");
  const btn = $("#reset-btn");
  word.addEventListener("input", () => { btn.disabled = word.value.trim() !== "RESET"; });
  btn.addEventListener("click", async () => {
    if (!confirm("Really reset all progress? Notes will be deleted.")) return;
    try {
      await api("/api/reset", { method: "POST" });
      await refreshShell();
      toast("Progress reset");
      go("#/");
    } catch (e) { toast(e.message || "Could not reset"); }
  });
}

/* --------------------------------------------------------------- palette */
function paletteItems() {
  const out = [];
  for (const c of allCourses()) {
    out.push({
      kind: "course", course: c.slug, courseTitle: c.title, week: "",
      slug: "", title: c.title, day: null, done: false, draft: false,
      href: `#/c/${c.slug}`,
      hay: `course ${c.title} ${c.tagline || ""} ${c.track || ""} ${c.variant || ""}`.toLowerCase(),
    });
    for (const w of c.weeks) {
      for (const s of w.sessions) {
        out.push({
          kind: "session", course: c.slug, courseTitle: c.title, week: w.title,
          slug: s.slug, title: s.title, day: s.day, done: s.done, draft: s.draft,
          href: `#/c/${c.slug}/s/${s.slug}`,
          hay: `${c.title} ${w.title} ${s.title} ${s.slug}`.toLowerCase(),
        });
      }
    }
  }
  return out;
}

function fuzzyScore(hay, q) {
  if (!q) return 1;
  q = q.toLowerCase();
  if (hay.includes(q)) return 100 - hay.indexOf(q);
  // subsequence
  let i = 0;
  for (const ch of hay) { if (ch === q[i]) i++; if (i === q.length) return 10; }
  return 0;
}

function openPalette() {
  const el = document.getElementById("palette");
  el.hidden = false;
  const input = $("#palette-q");
  input.value = "";
  renderPalette("");
  input.focus();
}

function closePalette() {
  document.getElementById("palette").hidden = true;
}

function renderPalette(q) {
  const list = $("#palette-list");
  const items = paletteItems()
    .map((it) => ({ ...it, score: fuzzyScore(it.hay, q) }))
    .filter((it) => it.score > 0)
    .sort((a, b) => b.score - a.score || (a.day || 0) - (b.day || 0))
    .slice(0, 12);

  if (!items.length) { list.innerHTML = `<div class="palette-empty">No courses or sessions match.</div>`; return; }
  list.innerHTML = items.map((it, i) => {
    const kind = it.kind === "course" ? "Course" : (it.draft ? "Draft" : `Day ${String(it.day ?? "").padStart(2, "0")}`);
    const sub = it.kind === "course" ? esc(it.courseTitle) : `${esc(it.courseTitle)} · ${kind}`;
    return `<div class="palette-item" role="option" data-i="${i}"
      data-href="${esc(it.href)}" aria-selected="${i === 0}">
      <span class="c">${it.kind === "course" ? "Course" : sub}</span>
      <span>${esc(it.title)}</span>
      <span class="spacer"></span>
      ${it.done ? icon("check", "sm") : ""}
    </div>`;
  }).join("");
  list._items = items;
  $$(".palette-item", list).forEach((row) => row.addEventListener("click", () => {
    closePalette();
    go(row.dataset.href);
  }));
}

function paletteKey(e) {
  const list = $("#palette-list");
  const rows = $$(".palette-item", list);
  if (!rows.length) return;
  let idx = rows.findIndex((r) => r.getAttribute("aria-selected") === "true");
  if (e.key === "ArrowDown") { e.preventDefault(); idx = (idx + 1) % rows.length; }
  else if (e.key === "ArrowUp") { e.preventDefault(); idx = (idx - 1 + rows.length) % rows.length; }
  else if (e.key === "Enter") { e.preventDefault(); rows[Math.max(0, idx)].click(); return; }
  else return;
  rows.forEach((r, i) => r.setAttribute("aria-selected", String(i === idx)));
  rows[idx].scrollIntoView({ block: "nearest" });
}

/* ---------------------------------------------------------- quick capture */
function openQuick() {
  let el = document.getElementById("quick");
  if (!el) {
    el = document.createElement("div");
    el.id = "quick";
    el.className = "quick";
    el.innerHTML = `<div class="quick-head">${icon("bolt", "sm")}<span>Quick note</span>
        <span class="spacer"></span><span class="mono tiny faint">⌘↵ save · esc close</span></div>
      <textarea id="quick-ta" placeholder="One line now beats a perfect note later."></textarea>
      <div class="quick-foot"><button class="btn primary sm" id="quick-save">Save</button>
        <button class="btn ghost sm" id="quick-cancel">Cancel</button></div>`;
    document.body.appendChild(el);
    $("#quick-cancel").addEventListener("click", closeQuick);
    $("#quick-save").addEventListener("click", saveQuick);
    $("#quick-ta").addEventListener("keydown", (e) => {
      if ((e.metaKey || e.ctrlKey) && e.key === "Enter") { e.preventDefault(); saveQuick(); }
      if (e.key === "Escape") closeQuick();
    });
  }
  el.hidden = false;
  $("#quick-ta").value = "";
  $("#quick-ta").focus();
}

function closeQuick() {
  const el = document.getElementById("quick");
  if (el) el.hidden = true;
}

async function saveQuick() {
  const ta = $("#quick-ta");
  const body = ta.value.trim();
  if (!body) { closeQuick(); return; }
  try {
    const n = await api("/api/notes", { method: "POST", body: JSON.stringify({ kind: "scratch", body }) });
    closeQuick();
    toast("Saved to Notes", { label: "Open", run: () => go(`#/notes/${n.id}`) });
    ensureBoot(true).then(() => { renderSidebar(); renderTopbar(); }).catch(() => {});
  } catch (e) {
    toast(e.message || "Could not save");
  }
}

/* --------------------------------------------------------------- keyboard */
function inField(e) {
  const t = e.target;
  return t && (t.tagName === "INPUT" || t.tagName === "TEXTAREA" || t.tagName === "SELECT" || t.isContentEditable);
}

document.addEventListener("keydown", (e) => {
  const mod = e.metaKey || e.ctrlKey;

  if (mod && e.key.toLowerCase() === "k") { e.preventDefault(); openPalette(); return; }
  if (mod && e.key.toLowerCase() === "j") { e.preventDefault(); openQuick(); return; }
  if (mod && e.key.toLowerCase() === "s") {
    if (S.notes.flush) { e.preventDefault(); S.notes.flush(); }
    return;
  }

  if (e.key === "Escape") {
    closePalette();
    closeQuick();
    document.body.classList.remove("drawer-open");
    document.getElementById("scrim").hidden = true;
    return;
  }

  if (inField(e)) return;

  const r = S.route;
  if (r.name === "session") {
    if (e.key === "j" && S.onNext) { e.preventDefault(); S.onNext(); }
    else if (e.key === "k" && S.onPrev) { e.preventDefault(); S.onPrev(); }
    else if (e.key === "c" && S.onComplete) { e.preventDefault(); S.onComplete(); }
    else if (e.key === " " && S.onSpace) { if (S.onSpace()) e.preventDefault(); }
  } else if (r.name === "deck") {
    if (e.key === " " && S.onSpace) { if (S.onSpace()) e.preventDefault(); }
    if (S.deck && S.deck.flipped && ["1", "2", "3", "4"].includes(e.key)) {
      e.preventDefault();
      gradeCard(Number(e.key) - 1);
    }
  }

  if (e.key === "n" && !e.metaKey && !e.ctrlKey && !e.altKey) {
    e.preventDefault();
    openQuick();
  }
});

document.addEventListener("click", (e) => {
  const a = e.target.closest && e.target.closest('a[href^="#"]');
  if (a && a.getAttribute("href") !== "#" && !a.getAttribute("href").startsWith("#/")) {
    const id = a.getAttribute("href").slice(1);
    const el = document.getElementById(id);
    if (el) { e.preventDefault(); el.scrollIntoView({ behavior: "smooth", block: "start" }); }
  }
});

/* -------------------------------------------------------------------- boot */
document.getElementById("scrim").addEventListener("click", () => {
  document.body.classList.remove("drawer-open");
  document.getElementById("scrim").hidden = true;
});
$("#palette-q").addEventListener("input", (e) => renderPalette(e.target.value));
$("#palette-q").addEventListener("keydown", paletteKey);
document.getElementById("palette").addEventListener("click", (e) => {
  if (e.target.id === "palette") closePalette();
});

window.addEventListener("hashchange", route);

(async function boot() {
  if (!location.hash) history.replaceState(null, "", "#/");
  await route();
})();
