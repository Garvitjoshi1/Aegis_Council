"use strict";
/* Aegis Council console.
   Security notes: no innerHTML anywhere — every API/user string is inserted
   via textContent or createTextNode, so prompt text can never become markup.
   Prompts are never written to localStorage/sessionStorage or cookies. */

const $ = (id) => document.getElementById(id);
const MAX_CHARS = 20000;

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

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function setStatus(message, isError) {
  const s = $("status");
  s.textContent = message || "";
  s.className = isError ? "status error" : "status";
}

/* ---------- live status strip ---------- */
async function loadStatus() {
  try {
    const r = await fetch("/api/v1/health");
    if (!r.ok) throw new Error(String(r.status));
    const d = await r.json();
    $("st-status").textContent = d.status === "ok" ? "Operational" : d.status;
    $("st-version").textContent = "v" + d.version;
    $("st-council").textContent = (d.council_members || []).join(", ") || "—";
    $("st-policy").textContent = d.policy_mode || "—";
  } catch (e) {
    $("st-status").textContent = "Unreachable";
  }
}

/* ---------- samples + input ---------- */
const sampleList = $("sample-list");
for (const [label, text] of SAMPLES) {
  const b = el("button", "btn sample-btn", label);
  b.type = "button";
  b.addEventListener("click", () => {
    $("input").value = text;
    updateCount();
    $("input").focus();
  });
  sampleList.appendChild(b);
}
$("input").value = SAMPLES[0][1];

function updateCount() {
  const n = $("input").value.length;
  $("char-count").textContent =
    n.toLocaleString("en-IN") + " / " + MAX_CHARS.toLocaleString("en-IN");
}
$("input").addEventListener("input", updateCount);
updateCount();

$("clear").addEventListener("click", () => {
  $("input").value = "";
  updateCount();
  $("results").hidden = true;
  $("council-results").hidden = true;
  setStatus("");
  $("input").focus();
});

/* ---------- rendering (textContent only) ---------- */
function renderRedacted(text) {
  const pre = $("redacted");
  pre.replaceChildren();
  const parts = text.split(/(\[REDACTED:[A-Z_]+:[0-9a-f]{8}\])/g);
  for (const part of parts) {
    if (/^\[REDACTED:/.test(part)) pre.appendChild(el("mark", "", part));
    else if (part) pre.appendChild(document.createTextNode(part));
  }
}

function renderScan(data, redactedText, agreement) {
  $("results").hidden = false;
  const dec = $("decision");
  dec.textContent = data.decision;
  dec.className = "decision " + data.decision;
  $("risk").textContent = data.risk_level;
  $("finding-count").textContent = String(data.finding_count);

  const hasAgreement = agreement !== null && agreement !== undefined;
  $("agreement").textContent = hasAgreement
    ? Math.round(agreement * 100) + "%" : "scan only";
  $("meter-fill").style.width = (hasAgreement ? agreement * 100 : 0) + "%";
  $("meter").setAttribute("aria-label", hasAgreement
    ? "Council agreement " + Math.round(agreement * 100) + " percent"
    : "Council agreement not applicable for scan only");

  const reasons = $("reasons");
  reasons.replaceChildren();
  for (const r of data.reasons || []) reasons.appendChild(el("li", "", r));

  const body = $("findings-body");
  body.replaceChildren();
  const findings = data.findings || [];
  $("findings-table").hidden = findings.length === 0;
  $("no-findings").hidden = findings.length !== 0;
  for (const f of findings) {
    const tr = document.createElement("tr");
    tr.appendChild(el("td", "", f.type));
    const sevTd = document.createElement("td");
    sevTd.appendChild(el("span", "sev sev-" + f.severity, f.severity));
    tr.appendChild(sevTd);
    tr.appendChild(el("td", "tabular", Math.round(f.confidence * 100) + "%"));
    const tok = document.createElement("td");
    tok.appendChild(el("code", "", f.placeholder));
    tr.appendChild(tok);
    body.appendChild(tr);
  }
  renderRedacted(redactedText);
}

function renderClaims(listId, claims) {
  const ul = $(listId);
  ul.replaceChildren();
  if (!claims || claims.length === 0) {
    ul.appendChild(el("li", "none", "None."));
    return;
  }
  for (const c of claims) ul.appendChild(el("li", "", c));
}

function renderCouncil(data) {
  $("council-results").hidden = false;
  const grid = $("answers");
  grid.replaceChildren();
  for (const a of data.answers || []) {
    const card = el("article", "member");
    card.appendChild(el("h4", "", a.member));
    card.appendChild(el("p", "provider", a.provider));
    if (a.error) card.appendChild(el("p", "member-error", "Unavailable: " + a.error));
    else card.appendChild(el("p", "", a.answer));
    grid.appendChild(card);
  }
  renderClaims("consensus-claims", data.consensus && data.consensus.consensus_claims);
  renderClaims("disputed-claims", data.consensus && data.consensus.disputed_claims);
  $("final").textContent = data.final_answer || "(withheld by governance)";
  $("audit-hash").textContent =
    "Audit entry " + data.audit_entry_hash +
    " · verdict signature " + data.verdict_signature;
}

/* ---------- API calls ---------- */
async function post(path) {
  const text = $("input").value.trim();
  if (!text) {
    setStatus("Enter a prompt first, or pick a sample.", true);
    $("input").focus();
    return null;
  }
  $("run").disabled = true;
  $("scan").disabled = true;
  $("console").setAttribute("aria-busy", "true");
  setStatus("Working…");
  try {
    const r = await fetch(path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text }),
    });
    let data = null;
    try { data = await r.json(); } catch (e) { /* non-JSON error body */ }
    if (!r.ok) {
      const detail = data && typeof data.detail === "string"
        ? data.detail : "Request failed (" + r.status + ").";
      throw new Error(detail);
    }
    setStatus("");
    return data;
  } catch (e) {
    setStatus("Error: " + e.message, true);
    return null;
  } finally {
    $("run").disabled = false;
    $("scan").disabled = false;
    $("console").removeAttribute("aria-busy");
  }
}

$("scan").addEventListener("click", async () => {
  const d = await post("/api/v1/analyze");
  if (d) {
    $("council-results").hidden = true;
    renderScan(d, d.redacted_text, null);
    $("results").scrollIntoView({ behavior: "smooth", block: "start" });
  }
});

$("run").addEventListener("click", async () => {
  const d = await post("/api/v1/council");
  if (d) {
    renderScan(d, d.redacted_prompt,
               d.consensus ? d.consensus.agreement_score : null);
    renderCouncil(d);
    $("results").scrollIntoView({ behavior: "smooth", block: "start" });
  }
});

/* ---------- audit ---------- */
$("load-audit").addEventListener("click", async () => {
  const btn = $("load-audit");
  btn.disabled = true;
  try {
    const r = await fetch("/api/v1/audit?limit=20");
    if (!r.ok) throw new Error("Request failed (" + r.status + ").");
    const d = await r.json();
    const entries = d.entries || [];
    $("audit-wrap").hidden = entries.length === 0;
    $("audit-empty").hidden = entries.length !== 0;
    const body = $("audit-body");
    body.replaceChildren();
    for (const e of entries) {
      const tr = document.createElement("tr");
      tr.appendChild(el("td", "tabular", String(e.seq)));
      tr.appendChild(el("td", "", e.event));
      tr.appendChild(el("td", "", (e.payload && e.payload.decision) || "—"));
      const types = ((e.payload && e.payload.findings) || [])
        .map((f) => f.type).join(", ");
      tr.appendChild(el("td", "", types || "—"));
      tr.appendChild(el("td", "hash-line", e.entry_hash.slice(0, 24) + "…"));
      body.appendChild(tr);
    }
  } catch (e) {
    $("verify-result").textContent = "Error: " + e.message;
  } finally {
    btn.disabled = false;
  }
});

$("verify").addEventListener("click", async () => {
  const btn = $("verify");
  btn.disabled = true;
  try {
    const r = await fetch("/api/v1/audit/verify");
    if (!r.ok) throw new Error("Request failed (" + r.status + ").");
    const d = await r.json();
    $("verify-result").textContent = d.valid
      ? "Chain valid across " + d.entries + " entries."
      : "Chain broken at entry " + d.broken_at_seq + ".";
  } catch (e) {
    $("verify-result").textContent = "Error: " + e.message;
  } finally {
    btn.disabled = false;
  }
});

/* ---------- copy buttons ---------- */
for (const btn of document.querySelectorAll(".copy-btn")) {
  btn.addEventListener("click", async () => {
    const target = $(btn.getAttribute("data-copy"));
    if (!target) return;
    const original = btn.textContent;
    try {
      await navigator.clipboard.writeText(target.textContent);
      btn.textContent = "Copied";
    } catch (e) {
      btn.textContent = "Copy failed";
    }
    setTimeout(() => { btn.textContent = original; }, 1600);
  });
}

loadStatus();
