// AI Flow Builder UI: plain JavaScript, no build step. Talks to the REST API under /api/v1.
const API = "/api/v1";
const state = { token: localStorage.getItem("afb_token"), user: null, workflows: [], current: null,
  lastRun: null, nodeTypes: [], selectedNode: null, authMode: "login" };

const $ = (sel) => document.querySelector(sel);
const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const pretty = (v) => (typeof v === "string" ? v : JSON.stringify(v, null, 2));

// ---------- API ----------
async function api(path, { method = "GET", body, form } = {}) {
  const headers = {};
  if (state.token) headers.Authorization = `Bearer ${state.token}`;
  let payload;
  if (form) { payload = new URLSearchParams(form); }
  else if (body !== undefined) { headers["Content-Type"] = "application/json"; payload = JSON.stringify(body); }
  const res = await fetch(API + path, { method, headers, body: payload });
  const json = await res.json().catch(() => ({ status: false, message: `HTTP ${res.status}` }));
  if (res.status === 401 && path !== "/login") { logout(); }
  return { ok: res.ok, code: res.status, ...json };
}

function toast(msg) {
  const t = $("#toast"); t.textContent = msg; t.classList.remove("hidden");
  clearTimeout(toast._t); toast._t = setTimeout(() => t.classList.add("hidden"), 2600);
}

// ---------- examples ----------
const EXAMPLES = [
  {
    title: "Summarise → translate", blurb: "Two LLM calls in a chain, then clean up.",
    input: { text: "FastAPI is a modern Python web framework for building APIs. It is built on Starlette and Pydantic, supports async/await, validates requests from type hints and generates OpenAPI docs automatically.", language: "Hindi" },
    workflow: {
      name: "Summarise and translate", description: "Summarise any text in two sentences, then translate the summary.",
      nodes: [
        { id: "build_prompt", type: "prompt_template", params: { template: "Summarise this in exactly two short sentences:\n\n{text}" } },
        { id: "summarise", type: "llm", label: "Summarise", params: { provider: "openai", prompt: "{prompt}", temperature: 0.2, max_tokens: 200 } },
        { id: "translate", type: "llm", label: "Translate", params: { provider: "openai", system: "You are a precise translator. Reply with the translation only.", prompt: "Translate to {language}:\n\n{text}", temperature: 0.1, max_tokens: 300 } },
        { id: "tidy", type: "text_transform", params: { operation: "trim", output_key: "translation" } },
      ],
      edges: [{ source: "build_prompt", target: "summarise" }, { source: "summarise", target: "translate" }, { source: "translate", target: "tidy" }],
    },
  },
  {
    title: "Product → structured JSON", blurb: "LLM writes copy as JSON; fields are pulled out.",
    input: { product: "noise-cancelling wireless earbuds with 30-hour battery" },
    workflow: {
      name: "Product copy as JSON", description: "Generate marketing copy and extract headline, tagline and features.",
      nodes: [
        { id: "write_copy", type: "llm", label: "Write copy", params: { provider: "openai", system: "Reply with valid JSON only.", prompt: "Write marketing copy for: {product}.\nReply as JSON: {{\"headline\": string, \"tagline\": string, \"features\": [3 short strings]}}", temperature: 0.7, max_tokens: 300 } },
        { id: "extract", type: "json_extract", params: { field: "text", paths: { headline: "headline", tagline: "tagline", features: "features" } } },
      ],
      edges: [{ source: "write_copy", target: "extract" }],
    },
  },
  {
    title: "Extract emails (no AI key needed)", blurb: "Regex + text steps only.",
    input: { text: "Contact sales@acme.com or support@acme.com. Ignore noreply@acme.com." },
    workflow: {
      name: "Extract emails", description: "Find email addresses in text without calling an LLM.",
      nodes: [
        { id: "lower", type: "text_transform", params: { operation: "lower" } },
        { id: "find", type: "text_transform", params: { operation: "regex_extract", pattern: "[\\w.+-]+@[\\w-]+\\.[\\w.]+", output_key: "emails" } },
      ],
      edges: [{ source: "lower", target: "find" }],
    },
  },
];

// ---------- auth ----------
function setAuthMode(mode) {
  state.authMode = mode;
  document.querySelectorAll("[data-auth]").forEach((b) => b.classList.toggle("active", b.dataset.auth === mode));
  document.querySelectorAll(".register-only").forEach((el) => el.classList.toggle("hidden", mode !== "register"));
  $("#auth-submit").textContent = mode === "login" ? "Log in" : "Create account";
  $("#auth-error").textContent = "";
}

async function submitAuth(e) {
  e.preventDefault();
  const f = new FormData(e.target);
  const btn = $("#auth-submit"); btn.disabled = true;
  const res = state.authMode === "login"
    ? await api("/login", { method: "POST", form: { username: f.get("email"), password: f.get("password") } })
    : await api("/register", { method: "POST", body: { email: f.get("email"), username: f.get("username") || String(f.get("email")).split("@")[0], password: f.get("password") } });
  btn.disabled = false;
  if (!res.status) {
    const detail = Array.isArray(res.data) ? res.data.map((d) => d.message || d).join(", ") : "";
    $("#auth-error").textContent = `${res.message}${detail ? ": " + detail : ""}`;
    return;
  }
  state.token = res.data.access_token; localStorage.setItem("afb_token", state.token);
  await boot();
}

function logout() {
  state.token = null; localStorage.removeItem("afb_token");
  $("#app-view").classList.add("hidden"); $("#auth-view").classList.remove("hidden");
}

// ---------- boot ----------
async function boot() {
  if (!state.token) { $("#auth-view").classList.remove("hidden"); return; }
  const me = await api("/me");
  if (!me.status) return;
  state.user = me.data;
  $("#auth-view").classList.add("hidden"); $("#app-view").classList.remove("hidden");
  $("#user-name").textContent = state.user.username;

  const [providers, nodes] = await Promise.all([api("/providers"), api("/nodes")]);
  const all = ["openai", "groq", "mistral", "ollama"];
  $("#providers").innerHTML = all.map((p) =>
    `<span class="pill ${providers.data.available.includes(p) ? "on" : ""}" title="${providers.data.available.includes(p) ? "configured" : "no key set"}">${p}</span>`).join("");
  state.nodeTypes = nodes.data;
  $("#node-types").innerHTML = nodes.data.map((n) =>
    `<div class="nt"><code>${esc(n.type)}</code>: ${esc(n.description)}<br><span class="muted">params: ${esc(Object.keys(n.params_schema.properties || {}).join(", "))}</span></div>`).join("");

  $("#examples").innerHTML = EXAMPLES.map((ex, i) =>
    `<button class="example" data-example="${i}"><b>${esc(ex.title)}</b><span>${esc(ex.blurb)}</span></button>`).join("");
  await loadWorkflows();
  if (state.workflows.length) selectWorkflow(state.workflows[0].id);
}

async function loadWorkflows() {
  const res = await api("/workflows");
  state.workflows = res.data || [];
  $("#workflow-list").innerHTML = state.workflows.length
    ? state.workflows.map((w) => `<li data-id="${esc(w.id)}" class="${state.current?.id === w.id ? "active" : ""}">${esc(w.name)}<div class="sub">${w.nodes.length} nodes · ${w.edges.length} edges</div></li>`).join("")
    : `<li class="muted" style="cursor:default">No workflows yet</li>`;
}

function selectWorkflow(id) {
  const wf = state.workflows.find((w) => w.id === id);
  if (!wf) return;
  state.current = wf; state.lastRun = null; state.selectedNode = null;
  const example = EXAMPLES.find((e) => e.workflow.name === wf.name);
  $("#run-input").value = pretty(example ? example.input : guessInput(wf));
  showWorkflow(wf);
  loadHistory();
}

function guessInput(wf) {
  const keys = new Set();
  const nodeIds = new Set(wf.edges.map((e) => e.target));
  wf.nodes.filter((n) => !nodeIds.has(n.id)).forEach((n) => {
    JSON.stringify(n.params || {}).replace(/\{([A-Za-z_]\w*)\}/g, (_, k) => keys.add(k));
    if (n.type === "text_transform" || n.type === "json_extract") keys.add(n.params?.field || "text");
  });
  return Object.fromEntries([...keys].map((k) => [k, ""]));
}

function showWorkflow(wf) {
  $("#wf-name").textContent = wf.name;
  $("#wf-desc").textContent = wf.description || "";
  $("#def-name").value = wf.name;
  $("#def-json").value = pretty({ description: wf.description, nodes: wf.nodes, edges: wf.edges });
  $("#run-btn").disabled = !wf.id;
  $("#delete-btn").disabled = !wf.id;
  $("#run-result").innerHTML = ""; $("#def-result").innerHTML = "";
  $("#node-detail").classList.add("hidden");
  document.querySelectorAll("#workflow-list li").forEach((li) => li.classList.toggle("active", li.dataset.id === wf.id));
  drawGraph(wf);
}

// ---------- graph ----------
function layout(wf) {
  const parents = Object.fromEntries(wf.nodes.map((n) => [n.id, []]));
  wf.edges.forEach((e) => parents[e.target]?.push(e.source));
  const depth = {};
  const visit = (id, seen = new Set()) => {
    if (depth[id] !== undefined) return depth[id];
    if (seen.has(id)) return 0; seen.add(id);
    depth[id] = parents[id].length ? Math.max(...parents[id].map((p) => visit(p, seen))) + 1 : 0;
    return depth[id];
  };
  wf.nodes.forEach((n) => visit(n.id));
  const cols = {};
  wf.nodes.forEach((n) => (cols[depth[n.id]] ||= []).push(n.id));
  const W = 210, H = 74, GX = 70, GY = 34, pos = {};
  const maxRows = Math.max(...Object.values(cols).map((c) => c.length));
  Object.entries(cols).forEach(([d, ids]) => ids.forEach((id, i) => {
    const offset = ((maxRows - ids.length) * (H + GY)) / 2;
    pos[id] = { x: 30 + d * (W + GX), y: 30 + offset + i * (H + GY) };
  }));
  return { pos, W, H, width: 60 + Object.keys(cols).length * (W + GX) - GX, height: 60 + maxRows * (H + GY) - GY };
}

const TYPE_LABEL = { prompt_template: "TEMPLATE", llm: "LLM", text_transform: "TEXT", json_extract: "JSON" };
function nodeSub(n) {
  const p = n.params || {};
  if (n.type === "llm") return `${p.provider || "openai"} · ${p.model || "default model"}`;
  if (n.type === "text_transform") return p.operation || "";
  if (n.type === "json_extract") return Object.keys(p.paths || {}).join(", ").slice(0, 28);
  if (n.type === "prompt_template") return `→ ${p.output_key || "prompt"}`;
  return n.component_id ? "component" : "";
}

function drawGraph(wf) {
  if (!wf.nodes.length) { $("#canvas").innerHTML = `<div class="empty">Add nodes in the Definition tab.</div>`; return; }
  const { pos, W, H, width, height } = layout(wf);
  const steps = Object.fromEntries((state.lastRun?.steps || []).map((s) => [s.node_id, s]));
  const edges = wf.edges.filter((e) => pos[e.source] && pos[e.target]).map((e) => {
    const a = pos[e.source], b = pos[e.target];
    const x1 = a.x + W, y1 = a.y + H / 2, x2 = b.x, y2 = b.y + H / 2, mid = (x1 + x2) / 2;
    const done = steps[e.source]?.status === "success" && steps[e.target]?.status === "success";
    return `<path class="edge ${done ? "done" : ""}" d="M${x1},${y1} C${mid},${y1} ${mid},${y2} ${x2 - 6},${y2}" marker-end="url(#arrow)"/>`;
  }).join("");
  const nodes = wf.nodes.map((n) => {
    const p = pos[n.id], st = steps[n.id]?.status;
    const color = `var(--t-${n.type}, #64748b)`;
    const ms = steps[n.id]?.duration_ms;
    return `<g class="node ${st ? "st-" + st : ""} ${state.selectedNode === n.id ? "selected" : ""}" data-node="${esc(n.id)}" transform="translate(${p.x},${p.y})">
      <rect class="box" width="${W}" height="${H}" rx="12"/>
      <rect width="5" height="${H - 20}" x="0" y="10" rx="2" fill="${color}"/>
      <rect x="${W - 74}" y="10" width="62" height="18" rx="9" fill="${color}"/>
      <text class="badge" x="${W - 43}" y="23" text-anchor="middle">${TYPE_LABEL[n.type] || "NODE"}</text>
      <text class="title" x="16" y="28">${esc((n.label || n.id).slice(0, 18))}</text>
      <text class="sub" x="16" y="50">${esc(nodeSub(n).slice(0, 28))}</text>
      ${ms !== undefined && st !== "skipped" ? `<text class="sub" x="${W - 12}" y="${H - 10}" text-anchor="end">${ms} ms</text>` : ""}
    </g>`;
  }).join("");
  $("#canvas").innerHTML = `<svg width="100%" style="max-width:${width}px;height:auto" viewBox="0 0 ${width} ${height}" preserveAspectRatio="xMidYMin meet">
    <defs><marker id="arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="#4b5694"/></marker></defs>
    ${edges}${nodes}</svg>`;
}

function showNode(id) {
  const n = state.current.nodes.find((x) => x.id === id);
  const step = state.lastRun?.steps.find((s) => s.node_id === id);
  state.selectedNode = id; drawGraph(state.current);
  const box = $("#node-detail");
  box.innerHTML = `<button class="btn small ghost close">✕</button>
    <h2>${esc(n.label || n.id)} <span class="muted">(${esc(n.type || "component")})</span></h2>
    <dl class="kv" style="margin-top:10px">
      <dt>params</dt><dd><pre style="margin:0">${esc(pretty(n.params))}</pre></dd>
      ${step ? `<dt>status</dt><dd>${esc(step.status)}${step.duration_ms ? ` · ${step.duration_ms} ms` : ""}</dd>
      ${step.status !== "skipped" ? `<dt>inputs</dt><dd><pre style="margin:0">${esc(pretty(step.inputs))}</pre></dd>` : ""}
      ${step.status === "success" ? `<dt>outputs</dt><dd><pre style="margin:0">${esc(pretty(step.outputs))}</pre></dd>` : ""}
      ${step.error ? `<dt>error</dt><dd style="color:#fca5a5">${esc(step.error)}</dd>` : ""}` : `<dt>last run</dt><dd class="muted">Run the workflow to see this node's inputs and outputs.</dd>`}
    </dl>`;
  box.classList.remove("hidden");
}

// ---------- run ----------
async function runWorkflow() {
  let input;
  try { input = JSON.parse($("#run-input").value || "{}"); }
  catch (e) { toast("Input is not valid JSON"); return; }
  const btn = $("#run-btn"); btn.disabled = true; btn.innerHTML = `<span class="spinner"></span> Running…`;
  const res = await api(`/workflows/${state.current.id}/run`, { method: "POST", body: { input } });
  btn.disabled = false; btn.textContent = "▶ Run workflow";
  if (!res.data?.steps) { $("#run-result").innerHTML = `<p class="error">${esc(res.message)}</p>`; return; }
  state.lastRun = res.data;
  renderRun(res.data, $("#run-result"));
  drawGraph(state.current);
  loadHistory();
}

function renderRun(run, target) {
  const tokens = run.steps.reduce((t, s) => t + (s.meta?.prompt_tokens || 0) + (s.meta?.completion_tokens || 0), 0);
  target.innerHTML = `
    <div class="result-head"><span class="status ${run.status}">${run.status === "success" ? "✓ Success" : "✕ Failed"}</span>
      <span class="muted">${run.duration_ms} ms${tokens ? ` · ${tokens} tokens` : ""}</span></div>
    ${run.status === "success" ? `<div class="output">${esc(pretty(run.output))}</div>` : `<div class="output" style="color:#fca5a5">${esc(run.error)}</div>`}
    <h3>Step-by-step trace</h3>
    ${run.steps.map((s) => `
      <div class="step ${s.status}">
        <div class="step-head"><span>${esc(s.node_id)} <span class="muted">· ${esc(s.type)}</span></span><span class="step-meta">${s.status === "skipped" ? "skipped" : s.duration_ms + " ms"}</span></div>
        ${s.meta?.provider ? `<div class="step-meta">${esc(s.meta.provider)} · ${esc(s.meta.model)} · ${s.meta.prompt_tokens ?? "?"}+${s.meta.completion_tokens ?? "?"} tokens${s.meta.cached ? " · ⚡ cached" : ""}</div>` : ""}
        ${s.status === "success" ? `<pre>${esc(pretty(s.outputs))}</pre>` : ""}
        ${s.error ? `<div class="err">${esc(s.error)}</div>` : ""}
      </div>`).join("")}`;
}

async function loadHistory() {
  if (!state.current?.id) return;
  const res = await api(`/workflows/${state.current.id}/executions?limit=15`);
  const items = res.data || [];
  $("#history").innerHTML = items.length ? items.map((ex, i) => `
    <div class="hist" data-hist="${i}"><div class="step-head"><span class="status ${ex.status}">${ex.status}</span>
    <span class="step-meta">${new Date(ex.started_at).toLocaleString()} · ${ex.duration_ms} ms</span></div>
    <div class="step-meta" style="margin-top:6px">${esc(JSON.stringify(ex.input).slice(0, 90))}</div></div>`).join("")
    : `<p class="muted">No runs yet.</p>`;
  state.history = items;
}

// ---------- definition ----------
function readDefinition() {
  const parsed = JSON.parse($("#def-json").value);
  return { name: $("#def-name").value.trim() || "Untitled workflow", description: parsed.description || null,
    nodes: parsed.nodes || [], edges: parsed.edges || [] };
}

function showProblems(res, target) {
  const list = Array.isArray(res.data) ? res.data.map((p) => (typeof p === "string" ? p : `${p.field}: ${p.message}`)) : [];
  target.innerHTML = `<p class="error" style="margin-top:10px">${esc(res.message)}</p>${list.length ? `<ul class="problems">${list.map((p) => `<li>${esc(p)}</li>`).join("")}</ul>` : ""}`;
}

async function validateDefinition() {
  let def; try { def = readDefinition(); } catch (e) { toast("Workflow JSON is not valid JSON"); return; }
  const res = await api("/workflows/validate", { method: "POST", body: def });
  if (res.status) $("#def-result").innerHTML = `<p class="ok-note">✓ Valid. Run order: ${esc(res.data.run_order.join(" → "))}</p>`;
  else showProblems(res, $("#def-result"));
}

async function saveDefinition() {
  let def; try { def = readDefinition(); } catch (e) { toast("Workflow JSON is not valid JSON"); return; }
  const isNew = !state.current?.id;
  const res = isNew ? await api("/workflows", { method: "POST", body: def })
    : await api(`/workflows/${state.current.id}`, { method: "PATCH", body: def });
  if (!res.status) { showProblems(res, $("#def-result")); return; }
  toast(isNew ? "Workflow created" : "Workflow saved");
  await loadWorkflows(); selectWorkflow(res.data.id);
}

async function deleteWorkflow() {
  if (!state.current?.id) return;
  const res = await api(`/workflows/${state.current.id}`, { method: "DELETE" });
  if (!res.status) { toast(res.message); return; }
  toast("Workflow deleted"); state.current = null;
  await loadWorkflows();
  if (state.workflows.length) selectWorkflow(state.workflows[0].id);
  else { $("#canvas").innerHTML = `<div class="empty">Your workflow graph appears here.</div>`; $("#wf-name").textContent = "No workflow selected"; }
}

async function createFromExample(i) {
  const ex = EXAMPLES[i];
  const existing = state.workflows.find((w) => w.name === ex.workflow.name);
  if (existing) { selectWorkflow(existing.id); return; }
  const res = await api("/workflows", { method: "POST", body: ex.workflow });
  if (!res.status) { toast(res.message); return; }
  toast(`Created "${ex.workflow.name}"`);
  await loadWorkflows(); selectWorkflow(res.data.id);
}

function newBlank() {
  state.current = { id: null, name: "New workflow", description: "", nodes: [
    { id: "step1", type: "prompt_template", params: { template: "Write a haiku about {topic}" } },
    { id: "step2", type: "llm", params: { provider: "openai", prompt: "{prompt}" } }],
    edges: [{ source: "step1", target: "step2" }] };
  state.lastRun = null;
  showWorkflow(state.current);
  $("#run-input").value = pretty({ topic: "" });
  switchPanel("definition");
  toast("Edit the JSON, then Save");
}

function switchPanel(name) {
  document.querySelectorAll("[data-panel]").forEach((b) => b.classList.toggle("active", b.dataset.panel === name));
  document.querySelectorAll("[data-panel-body]").forEach((el) => el.classList.toggle("hidden", el.dataset.panelBody !== name));
}

// ---------- events ----------
document.addEventListener("click", (e) => {
  const t = e.target.closest("[data-auth],[data-panel],[data-example],#workflow-list li[data-id],.node,.close,[data-hist]");
  if (!t) return;
  if (t.dataset.auth) setAuthMode(t.dataset.auth);
  else if (t.dataset.panel) switchPanel(t.dataset.panel);
  else if (t.dataset.example !== undefined) createFromExample(Number(t.dataset.example));
  else if (t.dataset.id) selectWorkflow(t.dataset.id);
  else if (t.dataset.node) showNode(t.dataset.node);
  else if (t.classList.contains("close")) { $("#node-detail").classList.add("hidden"); state.selectedNode = null; drawGraph(state.current); }
  else if (t.dataset.hist !== undefined) {
    state.lastRun = state.history[Number(t.dataset.hist)];
    $("#run-input").value = pretty(state.lastRun.input);
    renderRun(state.lastRun, $("#run-result")); drawGraph(state.current); switchPanel("run");
  }
});
$("#auth-form").addEventListener("submit", submitAuth);
$("#logout").addEventListener("click", logout);
$("#run-btn").addEventListener("click", runWorkflow);
$("#validate-btn").addEventListener("click", validateDefinition);
$("#save-btn").addEventListener("click", saveDefinition);
$("#delete-btn").addEventListener("click", deleteWorkflow);
$("#new-blank").addEventListener("click", newBlank);
setAuthMode("login");
boot();
