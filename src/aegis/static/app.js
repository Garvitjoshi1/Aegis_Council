"use strict";
/* Aegis Council chat UI.
   Security notes:
   - No innerHTML anywhere: every API/user string is inserted via
     textContent or createTextNode, so prompt text can never become markup.
   - The user's own prompt is shown in their bubble (textContent only)
     so they can copy it back. It goes nowhere except the API call and
     is never persisted: a saved conversation stores redacted text only,
     and a restored bubble shows the redacted version.
   - Nothing is written to localStorage until the user makes a consent
     choice. "Essential only" stores just that choice; "Accept
     preferences" also stores theme/display name. The conversation is
     memory-only unless "Remember conversation" is switched on, and then
     only the REDACTED transcript is saved. */

const $ = (id) => document.getElementById(id);
const MAX_CHARS = 20000;
const PREFS_KEY = "aegis.prefs.v1";
const CHAT_KEY = "aegis.chat.v1";

const SAMPLES = [
  ["API key + email",
   "Please draft a reply to priya.sharma@example.com confirming the deployment. " +
   "The staging key is sk-proj-FAKE1234567890abcdefghijklmnopqrstuv and must not be shared."],
  ["Card + phone",
   "Customer Rahul called from +91 98765 43210 about a refund to card " +
   "4242 4242 4242 4242. Summarise what we should do next."],
  ["Connection string",
   "Timeouts using mongodb+srv://admin_prod:P@ssw0rd987!@cluster0.example.net/users — " +
   "how do I rotate this credential with zero downtime?"],
  ["Split secret",
   "The billing cron builds its auth token from prefix = \"ghp_99aB\" appended with " +
   "\"xYz12345LmNoPqRsTuVw\" at runtime. How do I move this to a secrets manager?"],
  ["Contextual password",
   "The night-shift operator could not get into the SCADA terminal, so I told him to " +
   "type BlueCoffee#99 into the override box. Should we force a logout after his shift?"],
  ["Kubernetes YAML",
   "The pod keeps crashing. Deployment snippet:\nenv:\n  - name: DB_PASS\n" +
   "    value: !ChangeMe_Prod_991#\nHow do I migrate this to a Kubernetes Secret?"],
  ["Security answers",
   "A client forgot his password and said his mother's maiden name is Vance and his " +
   "first pet was Barnaby, matching the answers on file for m.sterling@globalcorp.io. " +
   "What is the secure reset protocol?"],
  ["Clean question",
   "Explain, in simple terms, why deterministic rules are useful for governing LLM " +
   "outputs in regulated industries."],
];

/* ---------- tiny DOM helper (textContent only) ---------- */
function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function shieldMark() {
  const NS = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(NS, "svg");
  svg.setAttribute("viewBox", "0 0 64 64");
  svg.setAttribute("class", "brand-mark");
  svg.setAttribute("aria-hidden", "true");
  svg.setAttribute("focusable", "false");
  const shield = document.createElementNS(NS, "path");
  shield.setAttribute("d",
    "M32 5 L53 13.5 V31 C53 45.5 44 53.5 32 59 C20 53.5 11 45.5 11 31 V13.5 Z");
  shield.setAttribute("fill", "none");
  shield.setAttribute("stroke", "currentColor");
  shield.setAttribute("stroke-width", "4");
  shield.setAttribute("stroke-linejoin", "round");
  svg.appendChild(shield);
  for (const [x, y, h] of [[20.8, 26, 15], [29.8, 20, 21], [38.8, 26, 15]]) {
    const bar = document.createElementNS(NS, "rect");
    bar.setAttribute("x", x); bar.setAttribute("y", y);
    bar.setAttribute("width", "4.4"); bar.setAttribute("height", h);
    bar.setAttribute("rx", "2.2"); bar.setAttribute("fill", "currentColor");
    svg.appendChild(bar);
  }
  return svg;
}

/* ---------- preferences + consent (conditional storage) ---------- */
const prefs = {
  consent: null,        // null | "accept" | "essential"
  theme: "dark",        // dark (matte, default) | light | system
  displayName: "",
  remember: false,
  sidebarWidth: 252,
};

function loadPrefs() {
  try {
    const raw = localStorage.getItem(PREFS_KEY);
    if (!raw) return;
    const saved = JSON.parse(raw);
    if (saved && (saved.consent === "accept" || saved.consent === "essential")) {
      prefs.consent = saved.consent;
      if (saved.consent === "accept") {
        if (["system", "light", "dark"].includes(saved.theme)) prefs.theme = saved.theme;
        if (typeof saved.displayName === "string") prefs.displayName = saved.displayName;
        prefs.remember = saved.remember === true;
        if (typeof saved.sidebarWidth === "number") {
          prefs.sidebarWidth = clampSidebar(saved.sidebarWidth);
        }
      }
    }
  } catch (e) { /* storage unavailable: stay in-memory */ }
}

/* The ONLY write path for preferences. No consent -> no write at all.
   Essential-only persists just the consent choice itself. */
function savePrefs() {
  if (!prefs.consent) return;
  try {
    const data = prefs.consent === "accept"
      ? { consent: "accept", theme: prefs.theme,
          displayName: prefs.displayName, remember: prefs.remember,
          sidebarWidth: prefs.sidebarWidth }
      : { consent: "essential" };
    localStorage.setItem(PREFS_KEY, JSON.stringify(data));
  } catch (e) { /* storage unavailable */ }
}

function clearLocalData() {
  try {
    localStorage.removeItem(PREFS_KEY);
    localStorage.removeItem(CHAT_KEY);
  } catch (e) { /* ignore */ }
  prefs.consent = null;
  prefs.theme = "dark";
  prefs.displayName = "";
  prefs.remember = false;
  prefs.sidebarWidth = 252;
  applySidebarWidth();
  applyTheme();
  applyDisplayName();
  syncSettingsUI();
  showConsentIfNeeded();
}

/* ---------- theme ---------- */
const darkQuery = window.matchMedia("(prefers-color-scheme: dark)");
function applyTheme() {
  const dark = prefs.theme === "dark" ||
    (prefs.theme === "system" && darkQuery.matches);
  document.documentElement.setAttribute("data-theme", dark ? "dark" : "light");
  syncIntro();
}
darkQuery.addEventListener("change", applyTheme);

$("theme-toggle").addEventListener("click", () => {
  const current = document.documentElement.getAttribute("data-theme");
  prefs.theme = current === "dark" ? "light" : "dark";
  applyTheme();
  savePrefs();
  syncSettingsUI();
});

/* ---------- intro animation (clean new page only) ----------
   Short self-hosted video: the shield draws itself, the three council
   bars settle in, the wordmark fades up, then it rests still. It shows
   only on the empty state and disappears the moment the user clicks
   into the composer, starts typing, picks a sample, or sends. Nothing
   about it is stored — it simply plays on each clean page / New chat.
   Reduced-motion users get the static poster frame, no autoplay. */
const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
let introGone = false;
function syncIntro() {
  const video = $("intro-video");
  if (!video) return;
  const theme = document.documentElement.getAttribute("data-theme") === "light"
    ? "light" : "dark";
  const src = "/static/intro-" + theme + ".mp4";
  if (!video.src.endsWith(src)) {
    video.poster = "/static/intro-" + theme + "-poster.png";
    video.src = src;
  }
  if (introGone || $("empty-state").hidden) { video.pause(); return; }
  if (reducedMotion.matches) { video.pause(); video.load(); return; }
  video.currentTime = 0;
  const play = video.play();
  if (play) play.catch(() => { /* autoplay refused: poster stays */ });
}
function hideIntro() {
  if (introGone) return;
  introGone = true;
  $("intro").classList.add("gone");
  $("intro-video").pause();
}
function showIntro() {
  introGone = false;
  $("intro").classList.remove("gone");
  syncIntro();
}
reducedMotion.addEventListener("change", syncIntro);

/* ---------- display name / guest ---------- */
function applyDisplayName() {
  const name = prefs.displayName.trim();
  $("guest-name").textContent = name || "Hello";
  document.querySelector(".guest-avatar").textContent =
    (name || "G").charAt(0).toUpperCase();
}

/* ---------- consent banner ---------- */
function showConsentIfNeeded() {
  $("consent").hidden = prefs.consent !== null;
}
function setConsent(choice) {
  prefs.consent = choice;
  if (choice === "essential") {
    prefs.remember = false;
    try { localStorage.removeItem(CHAT_KEY); } catch (e) { /* ignore */ }
  }
  savePrefs();
  showConsentIfNeeded();
  syncSettingsUI();
}
$("consent-accept").addEventListener("click", () => setConsent("accept"));
$("consent-essential").addEventListener("click", () => setConsent("essential"));

/* ---------- dialogs ---------- */
const dialogs = {
  settings: $("settings-dialog"),
  terms: $("terms-dialog"),
  privacy: $("privacy-dialog"),
};
function openDialog(name) {
  const d = dialogs[name];
  if (d && !d.open) d.showModal();
}
/* ---------- gear menu (settings / terms / privacy / github) ---------- */
function setMenu(open) {
  $("side-menu").hidden = !open;
  $("menu-btn").setAttribute("aria-expanded", String(open));
}
$("menu-btn").addEventListener("click", (e) => {
  e.stopPropagation();
  setMenu($("side-menu").hidden);
});
document.addEventListener("click", (e) => {
  if (!$("side-menu").hidden && !$("side-menu").contains(e.target)) setMenu(false);
});
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape") setMenu(false);
});
for (const item of document.querySelectorAll("#side-menu .menu-item")) {
  item.addEventListener("click", () => setMenu(false));
}

$("open-settings").addEventListener("click", () => openDialog("settings"));
$("open-terms").addEventListener("click", () => openDialog("terms"));
$("open-privacy").addEventListener("click", () => openDialog("privacy"));
for (const btn of document.querySelectorAll("[data-open]")) {
  btn.addEventListener("click", () => openDialog(btn.getAttribute("data-open")));
}
for (const btn of document.querySelectorAll("[data-close]")) {
  btn.addEventListener("click", () => btn.closest("dialog").close());
}
for (const d of Object.values(dialogs)) {
  d.addEventListener("click", (e) => { if (e.target === d) d.close(); });
}

/* ---------- settings controls ---------- */
function syncSettingsUI() {
  $("set-name").value = prefs.displayName;
  $("set-theme").value = prefs.theme;
  $("set-remember").checked = prefs.remember;
  $("set-consent").value = prefs.consent || "";
  $("consent-state").textContent =
    prefs.consent === "accept"
      ? "Allowed: theme, display name and (if switched on) the redacted conversation are stored on this device."
      : prefs.consent === "essential"
        ? "Essential only: just this choice is stored; no preferences or conversation are saved."
        : "No choice made yet. Nothing is stored on this device until you choose.";
}

$("set-name").addEventListener("input", (e) => {
  prefs.displayName = e.target.value;
  applyDisplayName();
  savePrefs();
});
$("set-theme").addEventListener("change", (e) => {
  prefs.theme = e.target.value;
  applyTheme();
  savePrefs();
});
$("set-remember").addEventListener("change", (e) => {
  prefs.remember = e.target.checked;
  if (prefs.remember && prefs.consent !== "accept") {
    /* Remembering requires preference storage: treat as consent. */
    prefs.consent = "accept";
    showConsentIfNeeded();
  }
  if (!prefs.remember) {
    try { localStorage.removeItem(CHAT_KEY); } catch (err) { /* ignore */ }
  } else {
    persistChat();
  }
  savePrefs();
  syncSettingsUI();
});
$("set-consent").addEventListener("change", (e) => {
  if (e.target.value) setConsent(e.target.value);
});
$("clear-data").addEventListener("click", clearLocalData);

/* ---------- sidebar (mobile) ---------- */
function setSidebar(open) {
  $("sidebar").classList.toggle("open", open);
  $("scrim").hidden = !open;
  $("sidebar-open").setAttribute("aria-expanded", String(open));
}
$("sidebar-open").addEventListener("click", () => setSidebar(true));
$("sidebar-close").addEventListener("click", () => setSidebar(false));
$("scrim").addEventListener("click", () => setSidebar(false));

/* ---------- resizable sidebar (desktop) ---------- */
const SIDEBAR_MIN = 200, SIDEBAR_MAX = 420, SIDEBAR_DEFAULT = 252;
function clampSidebar(w) {
  return Math.min(SIDEBAR_MAX, Math.max(SIDEBAR_MIN, Math.round(w)));
}
function applySidebarWidth() {
  const w = clampSidebar(prefs.sidebarWidth);
  prefs.sidebarWidth = w;
  document.documentElement.style.setProperty("--sidebar-width", w + "px");
  const handle = $("sidebar-resize");
  handle.setAttribute("aria-valuenow", String(w));
  handle.setAttribute("aria-valuetext",
    w + " pixels, " + Math.round((w / window.innerWidth) * 100) + "% of the screen");
}
function setSidebarWidth(w, save) {
  prefs.sidebarWidth = clampSidebar(w);
  applySidebarWidth();
  if (save) savePrefs();  /* consent-gated like every preference */
}
{
  const handle = $("sidebar-resize");
  let dragging = false;
  handle.addEventListener("pointerdown", (e) => {
    dragging = true;
    handle.setPointerCapture(e.pointerId);
    document.body.classList.add("resizing");
    e.preventDefault();
  });
  handle.addEventListener("pointermove", (e) => {
    if (dragging) setSidebarWidth(e.clientX, false);
  });
  const endDrag = () => {
    if (!dragging) return;
    dragging = false;
    document.body.classList.remove("resizing");
    savePrefs();
  };
  handle.addEventListener("pointerup", endDrag);
  handle.addEventListener("pointercancel", endDrag);
  handle.addEventListener("dblclick", () => setSidebarWidth(SIDEBAR_DEFAULT, true));
  handle.addEventListener("keydown", (e) => {
    const step = e.shiftKey ? 25 : 10;
    if (e.key === "ArrowLeft") setSidebarWidth(prefs.sidebarWidth - step, true);
    else if (e.key === "ArrowRight") setSidebarWidth(prefs.sidebarWidth + step, true);
    else if (e.key === "Home") setSidebarWidth(SIDEBAR_MIN, true);
    else if (e.key === "End") setSidebarWidth(SIDEBAR_MAX, true);
    else return;
    e.preventDefault();
  });
  window.addEventListener("resize", applySidebarWidth);
}

/* ---------- service status ---------- */
async function loadStatus() {
  try {
    const r = await fetch("/api/v1/health");
    if (!r.ok) throw new Error(String(r.status));
    const d = await r.json();
    $("status-dot").classList.add("ok");
    $("service-status").textContent = "Operational";
  } catch (e) {
    $("service-status").textContent = "Unreachable";
  }
}

/* ---------- composer ---------- */
const input = $("composer-input");
let mode = "council";  // "council" | "scan" — the pill toggles scan-only
function setMode(next) {
  mode = next;
  $("btn-scan").setAttribute("aria-pressed", String(mode === "scan"));
  $("btn-council").textContent = "Send";
}
$("btn-scan").addEventListener("click", () => {
  setMode(mode === "scan" ? "council" : "scan");
  input.focus();
});

function updateComposer() {
  const n = input.value.length;
  $("char-count").textContent =
    n.toLocaleString("en-IN") + " / " + MAX_CHARS.toLocaleString("en-IN");
  input.style.height = "auto";
  input.style.height = Math.min(input.scrollHeight, 200) + "px";
}
input.addEventListener("input", () => { hideIntro(); updateComposer(); });
input.addEventListener("pointerdown", hideIntro);
input.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    submit(mode);
  }
});
$("composer").addEventListener("submit", (e) => {
  e.preventDefault();
  submit(mode);
});

function fillComposer(text) {
  hideIntro();
  input.value = text;
  updateComposer();
  setSidebar(false);
  input.focus();
}

/* Samples: sidebar list + empty-state chips. Fill only, never auto-send. */
for (const [label, text] of SAMPLES) {
  const b = el("button", "sample-btn", label);
  b.type = "button";
  b.addEventListener("click", () => fillComposer(text));
  $("sample-list").appendChild(b);
}
for (const [label, text] of SAMPLES.slice(0, 4)) {
  const c = el("button", "chip", label);
  c.type = "button";
  c.addEventListener("click", () => fillComposer(text));
  $("suggestion-chips").appendChild(c);
}

/* ---------- transcript state (redacted only) ---------- */
let transcript = [];  // [{user: redactedText, action, result}] — never raw

function persistChat() {
  if (!prefs.remember || prefs.consent !== "accept") return;
  try {
    localStorage.setItem(CHAT_KEY, JSON.stringify(transcript));
  } catch (e) { /* storage full/unavailable */ }
}

function restoreChat() {
  if (!prefs.remember || prefs.consent !== "accept") return;
  try {
    const saved = JSON.parse(localStorage.getItem(CHAT_KEY) || "[]");
    if (!Array.isArray(saved)) return;
    for (const turn of saved) {
      if (turn && typeof turn.user === "string" && turn.result) {
        transcript.push(turn);
        renderTurn(turn);
      }
    }
  } catch (e) { /* corrupted save: ignore */ }
}

$("new-chat").addEventListener("click", () => {
  transcript = [];
  $("messages").replaceChildren();
  $("empty-state").hidden = false;
  showIntro();
  try { localStorage.removeItem(CHAT_KEY); } catch (e) { /* ignore */ }
  setSidebar(false);
  input.focus();
  announce("New chat started.");
});

function announce(message) {
  $("announcer").textContent = message;
}

function scrollToBottom() {
  const wrap = $("thread-wrap");
  wrap.scrollTop = wrap.scrollHeight;
}

/* ---------- rendering (textContent only) ---------- */
function lockMark() {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("aria-hidden", "true");
  svg.setAttribute("focusable", "false");
  const body = document.createElementNS("http://www.w3.org/2000/svg", "rect");
  body.setAttribute("x", "5"); body.setAttribute("y", "10.5");
  body.setAttribute("width", "14"); body.setAttribute("height", "9.5");
  body.setAttribute("rx", "2.5");
  body.setAttribute("fill", "none");
  body.setAttribute("stroke", "currentColor");
  body.setAttribute("stroke-width", "2.2");
  const shackle = document.createElementNS("http://www.w3.org/2000/svg", "path");
  shackle.setAttribute("d", "M8.5 10.5 V8 a3.5 3.5 0 0 1 7 0 v2.5");
  shackle.setAttribute("fill", "none");
  shackle.setAttribute("stroke", "currentColor");
  shackle.setAttribute("stroke-width", "2.2");
  svg.append(body, shackle);
  return svg;
}

/* Redacted tokens render as calm inline pills. The tooltip names only
   what kind of value was hidden and its severity — never the value. */
function tokenPill(token, finding) {
  const type = finding ? finding.type
    : (token.match(/^\[REDACTED:([A-Z0-9_]+):/) || [])[1] || "sensitive data";
  const severity = finding ? finding.severity : "medium";
  const label = "Hidden: " + String(type).replace(/_/g, " ").toLowerCase() +
    " · " + severity + " severity";
  const pill = el("span", "token-pill");
  pill.tabIndex = 0;
  pill.setAttribute("role", "img");
  pill.setAttribute("aria-label", label);
  pill.setAttribute("data-tip", label);
  pill.title = label;
  pill.appendChild(lockMark());
  pill.appendChild(document.createTextNode(token));
  return pill;
}

function highlighted(text, findings) {
  const byToken = new Map();
  for (const f of findings || []) {
    if (f.placeholder) byToken.set(f.placeholder, f);
  }
  const frag = document.createDocumentFragment();
  const parts = String(text).split(/(\[REDACTED:[A-Z0-9_]+:[0-9a-f]{8}\])/g);
  for (const part of parts) {
    if (/^\[REDACTED:/.test(part)) frag.appendChild(tokenPill(part, byToken.get(part)));
    else if (part) frag.appendChild(document.createTextNode(part));
  }
  return frag;
}

function userMessage(text, findingCount, findings, restored) {
  const wrap = el("div", "msg msg-user");
  if (findingCount > 0) {
    wrap.appendChild(el("p", "msg-meta",
      findingCount + (findingCount === 1 ? " value" : " values") +
      " hidden from the model"));
  }
  const bubble = el("div", "bubble");
  if (restored) {
    /* Saved conversations keep redacted text only. */
    bubble.appendChild(highlighted(text, findings));
  } else {
    /* The user's own words, as entered, in their own browser. */
    bubble.textContent = text;
  }
  wrap.appendChild(bubble);
  const actions = el("div", "user-actions");
  actions.appendChild(copyButton(() => text, "Copy"));
  wrap.appendChild(actions);
  return wrap;
}

function copyButton(getText, label) {
  const b = el("button", "btn-quiet", label || "Copy");
  b.type = "button";
  b.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(getText());
      b.textContent = "Copied";
    } catch (e) {
      b.textContent = "Copy failed";
    }
    setTimeout(() => { b.textContent = label || "Copy"; }, 1600);
  });
  return b;
}

function findingsList(findings) {
  if (!findings || findings.length === 0) {
    return el("p", "no-findings", "No sensitive data found in this text.");
  }
  const ul = el("ul", "findings");
  for (const f of findings) {
    const li = el("li", "finding");
    const dot = el("span", "sev-dot sev-" + f.severity);
    dot.setAttribute("aria-hidden", "true");
    li.appendChild(dot);
    li.appendChild(document.createTextNode(
      String(f.type).replace(/_/g, " ").toLowerCase()));
    li.appendChild(el("span", "sev-word", f.severity));
    ul.appendChild(li);
  }
  return ul;
}

function chevron() {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("class", "chev");
  svg.setAttribute("aria-hidden", "true");
  const p = document.createElementNS("http://www.w3.org/2000/svg", "path");
  p.setAttribute("d", "M9.5 6 L15.5 12 L9.5 18");
  p.setAttribute("fill", "none");
  p.setAttribute("stroke", "currentColor");
  p.setAttribute("stroke-width", "2");
  p.setAttribute("stroke-linecap", "round");
  p.setAttribute("stroke-linejoin", "round");
  svg.appendChild(p);
  return svg;
}

let disclosureSeq = 0;
/* One quiet disclosure row; the panel holds everything secondary. */
function disclosure(label, build, className) {
  const wrap = el("div", "disclosure" + (className ? " " + className : ""));
  const panelId = "disclosure-" + (++disclosureSeq);
  const btn = el("button", "disclosure-btn");
  btn.type = "button";
  btn.setAttribute("aria-expanded", "false");
  btn.setAttribute("aria-controls", panelId);
  btn.appendChild(chevron());
  btn.appendChild(document.createTextNode(label));
  const panel = el("div", "disclosure-panel");
  panel.id = panelId;
  panel.hidden = true;
  build(panel);
  btn.addEventListener("click", () => {
    const open = panel.hidden;
    panel.hidden = !open;
    btn.setAttribute("aria-expanded", String(open));
  });
  wrap.append(btn, panel);
  return wrap;
}

/* Render plain answer text as calm paragraphs and lists (textContent only,
   redacted tokens become pills). */
function answerBody(text, findings) {
  const wrap = el("div", "final-answer");
  let list = null;
  const flush = () => { list = null; };
  for (const rawLine of String(text || "").split("\n")) {
    const line = rawLine.trim();
    if (!line) { flush(); continue; }
    const bullet = line.match(/^[-*]\s+(.*)$/);
    const numbered = line.match(/^\d+[.)]\s+(.*)$/);
    if (bullet || numbered) {
      const tag = numbered ? "ol" : "ul";
      if (!list || list.tagName !== tag.toUpperCase()) {
        list = el(tag);
        wrap.appendChild(list);
      }
      const li = el("li");
      li.appendChild(highlighted((bullet || numbered)[1], findings));
      list.appendChild(li);
      continue;
    }
    flush();
    const para = el("p", /^subject:/i.test(line) ? "subject" : "");
    para.appendChild(highlighted(line, findings));
    wrap.appendChild(para);
  }
  return wrap;
}

function plainType(type) {
  return String(type).replace(/_/g, " ").toLowerCase();
}

/* Direct input -> output: the only extra line ever shown is a short,
   plain warning when something critical/high was hidden, or the run
   was flagged/blocked. Clean runs get no review row at all. */
function alertLine(data) {
  const severe = (data.findings || []).filter(
    (f) => f.severity === "critical" || f.severity === "high");
  const flagged = data.decision === "flag" || data.decision === "block";
  if (severe.length === 0 && !flagged) return null;
  let label;
  if (severe.length > 0) {
    const kinds = [...new Set(severe.map((f) => plainType(f.type)))];
    const worst = severe.some((f) => f.severity === "critical")
      ? "critical" : "high-risk";
    label = severe.length + " " + worst +
      (severe.length === 1 ? " item" : " items") + " hidden: " +
      kinds.join(", ") + ".";
  } else {
    label = data.decision === "block"
      ? "This was blocked — see details."
      : "This needs a second look — see details.";
  }
  return disclosure(label, (panel) => {
    if (data.findings && data.findings.length) {
      panel.appendChild(findingsList(data.findings));
    }
    if (data.decision === "block") {
      panel.appendChild(el("p", "",
        "Nothing was sent on. Remove the sensitive parts and try again."));
    } else if (data.decision === "flag") {
      panel.appendChild(el("p", "", "Check this answer before you use it."));
    }
  }, "alert");
}

function verifiedBadge(data) {
  const wrap = el("span");
  const btn = el("button", "verified");
  btn.type = "button";
  btn.setAttribute("aria-expanded", "false");
  btn.title = "Audit entry hash and verdict signature";
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("aria-hidden", "true");
  const p = document.createElementNS("http://www.w3.org/2000/svg", "path");
  p.setAttribute("d", "M12 3 L19 5.8 V11.5 C19 16.4 16.1 19.6 12 21 C7.9 19.6 5 16.4 5 11.5 V5.8 Z M9 11.8 L11.2 14 L15.2 9.6");
  p.setAttribute("fill", "none");
  p.setAttribute("stroke", "currentColor");
  p.setAttribute("stroke-width", "1.8");
  p.setAttribute("stroke-linejoin", "round");
  svg.appendChild(p);
  btn.appendChild(svg);
  btn.appendChild(document.createTextNode("Verified"));
  const detail = el("div", "audit-detail");
  detail.hidden = true;
  const hashLine = el("p", "Audit entry ");
  hashLine.appendChild(el("code", "", data.audit_entry_hash || ""));
  const sigLine = el("p", "Verdict signature ");
  sigLine.appendChild(el("code", "", data.verdict_signature || ""));
  detail.append(hashLine, sigLine);
  btn.addEventListener("click", async () => {
    const open = detail.hidden;
    detail.hidden = !open;
    btn.setAttribute("aria-expanded", String(open));
    if (open) {
      try {
        await navigator.clipboard.writeText(
          "Audit entry " + data.audit_entry_hash +
          "\nVerdict signature " + data.verdict_signature);
        announce("Audit hash and signature copied.");
      } catch (e) { /* detail panel still shows them */ }
    }
  });
  wrap.append(btn, detail);
  return wrap;
}

function assistantMessage(turn) {
  const data = turn.result;
  const isCouncil = turn.action === "council";
  const wrap = el("div", "msg msg-assistant");
  const who = el("p", "who");
  who.appendChild(shieldMark());
  who.appendChild(document.createTextNode("Aegis Council"));
  wrap.appendChild(who);

  const alert = alertLine(data);
  if (alert) wrap.appendChild(alert);

  if (isCouncil) {
    wrap.appendChild(answerBody(
      data.final_answer ||
        "I can't answer this one — too much of it had to be hidden. " +
        "Try removing the sensitive parts and sending it again.",
      data.findings));
  } else {
    const redacted = data.redacted_text;
    const head = el("div", "block-head");
    head.appendChild(el("span", "", "Safe text — secrets hidden, ready to paste anywhere"));
    head.appendChild(copyButton(() => redacted));
    wrap.appendChild(head);
    const block = el("div", "redacted-block");
    block.appendChild(highlighted(redacted, data.findings));
    wrap.appendChild(block);
  }

  const foot = el("div", "msg-foot");
  if (isCouncil && data.final_answer) {
    foot.appendChild(copyButton(() => data.final_answer));
  }
  if (isCouncil && data.audit_entry_hash) {
    foot.appendChild(verifiedBadge(data));
  }
  if (foot.childNodes.length) wrap.appendChild(foot);
  return wrap;
}

function renderTurn(turn) {
  $("empty-state").hidden = true;
  const messages = $("messages");
  messages.appendChild(userMessage(turn.user, turn.result.finding_count,
    turn.result.findings, true));
  messages.appendChild(assistantMessage(turn));
}

/* ---------- submit flow: your prompt shows as entered ---------- */
let busy = false;

async function submit(action) {
  hideIntro();
  if (busy) return;
  const raw = input.value.trim();
  if (!raw) {
    announce("Enter a prompt first, or pick a sample.");
    input.focus();
    return;
  }
  busy = true;
  $("btn-council").disabled = true;
  $("btn-scan").disabled = true;
  input.value = "";
  updateComposer();
  $("empty-state").hidden = true;

  /* Your prompt, as entered, with a copy button. It is only ever sent
     to the API; it is never saved. */
  const messages = $("messages");
  const pendingUser = userMessage(raw, 0, [], false);
  messages.appendChild(pendingUser);

  const pendingAssistant = el("div", "msg msg-assistant");
  const pendingCanvas = el("div");
  const who = el("p", "who");
  who.appendChild(shieldMark());
  who.appendChild(document.createTextNode("Aegis Council"));
  pendingCanvas.appendChild(who);
  const typing = el("div", "typing");
  typing.setAttribute("aria-label",
    action === "council" ? "Thinking" : "Hiding secrets");
  const dots = el("span", "dots");
  dots.append(el("span"), el("span"), el("span"));
  typing.appendChild(dots);
  typing.appendChild(el("span", "",
    action === "council" ? "Thinking…" : "Hiding secrets…"));
  pendingCanvas.appendChild(typing);
  pendingAssistant.appendChild(pendingCanvas);
  messages.appendChild(pendingAssistant);
  scrollToBottom();
  announce(action === "council" ? "Thinking…" : "Hiding secrets…");

  try {
    const r = await fetch(
      action === "council" ? "/api/v1/council" : "/api/v1/analyze",
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text: raw }),
      });
    let data = null;
    try { data = await r.json(); } catch (e) { /* non-JSON error */ }
    if (!r.ok) {
      throw new Error(data && typeof data.detail === "string"
        ? data.detail : "Request failed (" + r.status + ").");
    }
    const turn = {
      user: action === "council" ? data.redacted_prompt : data.redacted_text,
      action,
      result: data,
    };
    transcript.push(turn);
    persistChat();
    pendingUser.replaceWith(userMessage(raw, data.finding_count, data.findings, false));
    pendingAssistant.replaceWith(assistantMessage(turn));
    announce(action === "council" ? "Answer ready." : "Safe text ready.");
  } catch (e) {
    /* The prompt bubble stays as entered; only the reply shows the error. */
    const box = el("div", "error-box");
    box.appendChild(el("p", "", "Something went wrong: " + e.message));
    const retry = el("button", "btn btn-secondary", "Retry");
    retry.type = "button";
    retry.addEventListener("click", () => {
      pendingUser.remove();
      pendingAssistant.remove();
      input.value = raw;
      updateComposer();
      submit(action);
    });
    box.appendChild(retry);
    pendingCanvas.replaceChildren(who, box);
    announce("Error: " + e.message);
  } finally {
    busy = false;
    $("btn-council").disabled = false;
    $("btn-scan").disabled = false;
    scrollToBottom();
    input.focus();
  }
}

/* Send is the form submit; the Hide secrets pill only toggles the mode. */

/* ---------- init ---------- */
loadPrefs();
applySidebarWidth();
applyTheme();
applyDisplayName();
syncSettingsUI();
showConsentIfNeeded();
restoreChat();
if (transcript.length) hideIntro(); else syncIntro();
updateComposer();
loadStatus();
