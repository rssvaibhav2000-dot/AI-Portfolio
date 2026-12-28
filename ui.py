"""Browser UI for the AI Portfolio demo server.

One self-contained page (no CDN, no build step) served by server.py.
Seven module toggles -- AANVI, GLANCE, NEAR, FINTRACE, WORLDLENS,
BUYWISE, OVERLAY -- each wired to the real local code through the
JSON API in server.py. Nothing here calls out to the network.
"""

INDEX_HTML = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>AANVI — AI Portfolio</title>
<style>
:root{
  --bg:#0b0e14; --panel:#121724; --panel2:#171e30; --line:#232c44;
  --text:#e8ecf6; --muted:#93a0bd; --accent:#6ea8fe; --accent2:#9d7bff;
  --ok:#3fb97f; --warn:#e0a83c; --bad:#e05c5c; --radius:14px;
}
*{box-sizing:border-box}
body{margin:0;background:radial-gradient(1100px 600px at 85% -10%,#1b2a52 0,var(--bg) 55%);
  color:var(--text);font:15px/1.55 -apple-system,"Segoe UI",Roboto,"Noto Sans",sans-serif}
a{color:var(--accent)}
header{display:flex;align-items:center;gap:14px;padding:18px 26px 6px;flex-wrap:wrap}
.logo{width:42px;height:42px;border-radius:12px;display:grid;place-items:center;
  background:linear-gradient(135deg,var(--accent),var(--accent2));font-weight:800;font-size:20px;color:#fff}
header h1{font-size:21px;margin:0;letter-spacing:.4px}
header p{margin:0;color:var(--muted);font-size:13px}
header .spacer{flex:1}
.pill{border:1px solid var(--line);border-radius:999px;padding:5px 12px;font-size:12.5px;color:var(--muted)}
.pill b{color:var(--ok)}
button{cursor:pointer;border:1px solid var(--line);background:var(--panel2);color:var(--text);
  border-radius:10px;padding:8px 14px;font-size:14px}
button:hover{border-color:var(--accent)}
button.primary{background:linear-gradient(135deg,var(--accent),var(--accent2));border:0;color:#fff;font-weight:600}
nav{display:flex;gap:8px;padding:14px 26px;flex-wrap:wrap}
nav button{display:flex;align-items:center;gap:8px;padding:9px 16px;border-radius:999px;font-weight:600;letter-spacing:.6px}
nav button .dot{width:8px;height:8px;border-radius:50%;background:var(--muted)}
nav button.active{background:linear-gradient(135deg,var(--accent),var(--accent2));color:#fff;border-color:transparent}
nav button.active .dot{background:#fff}
main{padding:4px 26px 30px;max-width:1180px}
.panel{display:none}
.panel.active{display:block;animation:fade .18s ease}
@keyframes fade{from{opacity:0;transform:translateY(4px)}to{opacity:1}}
.hero{background:linear-gradient(135deg,rgba(110,168,254,.16),rgba(157,123,255,.12));
  border:1px solid var(--line);border-radius:var(--radius);padding:20px 22px;margin-bottom:16px}
.hero h2{margin:0 0 4px;font-size:24px;letter-spacing:.6px}
.hero p{margin:0;color:var(--muted);max-width:72ch}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:16px}
@media(max-width:820px){.grid{grid-template-columns:1fr}}
.card{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:18px}
.card h3{margin:0 0 10px;font-size:15px;letter-spacing:.4px}
.card h3 span{color:var(--muted);font-weight:400;font-size:13px}
label{display:block;font-size:12.5px;color:var(--muted);margin:10px 0 4px}
input,textarea,select{width:100%;background:#0d1220;border:1px solid var(--line);color:var(--text);
  border-radius:10px;padding:9px 11px;font:inherit;font-size:14px}
textarea{min-height:84px;resize:vertical;font-family:ui-monospace,Menlo,Consolas,monospace;font-size:13px}
.row{display:flex;gap:8px;flex-wrap:wrap;margin-top:12px;align-items:center}
.row input{flex:1}
.chips{display:flex;gap:6px;flex-wrap:wrap;margin-top:10px}
.chip{font-size:12.5px;padding:5px 11px;border-radius:999px;color:var(--muted)}
.out{background:#0d1220;border:1px solid var(--line);border-radius:10px;padding:12px 14px;
  min-height:64px;white-space:pre-wrap;word-break:break-word;font-size:14px}
.out:empty::before{content:"Results appear here.";color:var(--muted)}
.mono{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:13px}
table{width:100%;border-collapse:collapse;font-size:13.5px}
th,td{text-align:left;padding:7px 8px;border-bottom:1px solid var(--line);vertical-align:top}
th{color:var(--muted);font-weight:600;white-space:nowrap}
td.mono{white-space:nowrap}
.tag{display:inline-block;border-radius:999px;padding:1px 9px;font-size:11.5px;font-weight:700;letter-spacing:.4px}
.tag.ok{background:rgba(63,185,127,.16);color:var(--ok)}
.tag.warn{background:rgba(224,168,60,.16);color:var(--warn)}
.tag.bad{background:rgba(224,92,92,.16);color:var(--bad)}
.tag.info{background:rgba(110,168,254,.16);color:var(--accent)}
ul.clean{list-style:none;margin:0;padding:0}
ul.clean li{padding:7px 0;border-bottom:1px solid var(--line)}
ul.clean li:last-child{border-bottom:0}
.muted{color:var(--muted)} .small{font-size:12.5px}
.switch{display:inline-flex;align-items:center;gap:9px;cursor:pointer}
.switch input{display:none}
.switch .track{width:44px;height:24px;border-radius:999px;background:#26304d;position:relative;transition:.15s;flex:none}
.switch .track::after{content:"";position:absolute;top:3px;left:3px;width:18px;height:18px;border-radius:50%;background:#fff;transition:.15s}
.switch input:checked + .track{background:var(--ok)}
.switch input:checked + .track::after{left:23px}
.glasses{background:linear-gradient(160deg,#101a30,#0a0f1c);border:1px solid var(--line);
  border-radius:22px;padding:26px;display:grid;place-items:center;min-height:230px}
.overlay-card{background:rgba(16,24,44,.92);border:1px solid rgba(110,168,254,.5);border-radius:16px;
  padding:18px 22px;min-width:280px;box-shadow:0 12px 40px rgba(0,0,0,.5)}
.overlay-card h4{margin:0 0 8px;letter-spacing:1.6px;font-size:14px;color:var(--accent)}
.overlay-card p{margin:3px 0}
footer{padding:0 26px 26px;color:var(--muted);font-size:12.5px;max-width:1180px}
.err{color:var(--bad)}
.drop{border:1.5px dashed var(--line);border-radius:var(--radius);padding:20px;text-align:center;
  color:var(--muted);cursor:pointer;transition:.15s;background:rgba(110,168,254,.04)}
.drop:hover,.drop.over{border-color:var(--accent);color:var(--text);background:rgba(110,168,254,.10)}
.drop b{color:var(--text);font-size:16px}
.drop .file{color:var(--accent);font-weight:600}
</style>
</head>
<body>
<header>
  <div class="logo">A</div>
  <div>
    <h1>AANVI · AI Portfolio</h1>
    <p>Local-first agent, memory and forensic checks. Python standard library only — no keys, no cloud.</p>
  </div>
  <div class="spacer"></div>
  <span class="pill"><b>●</b> running locally on 127.0.0.1</span>
  <span class="pill" id="llmPill">local LLM: checking…</span>
  <span class="pill" id="profilePill">guest</span>
  <button id="demoBtn" class="primary">Load demo data</button>
</header>

<nav id="tabs" aria-label="Modules"></nav>
<main id="panels"></main>
<footer>Honest scope: rule-based router, TF-IDF memory, PDF/CSV forensics and small local features.
No LLM is bundled — connect a free local one (Ollama) in PROFILE; voice uses your
browser's speech tools; glasses and device control are roadmap, not claimed.
Consequential actions are recorded as <span class="mono">approval_required</span>, never executed.</footer>

<script>
const MODULES = [
 {id:"aanvi", name:"AANVI", tag:"the agent",
  blurb:"One command box over memory, tasks, lists and an approval ledger. Try: remember …, recall …, add task …, add Oat Milk to Groceries, request pay rent 500."},
 {id:"glance", name:"GLANCE", tag:"memory layer",
  blurb:"Capture what matters with provenance and per-source permissions, then recall it by meaning, not exact words. Revoke a source and its memories vanish from recall and export."},
 {id:"near", name:"NEAR", tag:"shared life, consent first",
  blurb:"A shared space for two people. Nothing is shared until the other person consents — privacy by presence, not surveillance."},
 {id:"fintrace", name:"FINTRACE", tag:"forensic accounting",
  blurb:"Upload a PDF bank statement or a CSV ledger — or paste CSV below. Duplicates, round amounts, weekend entries and Benford first digits are flagged, each citing its source line so a human can verify. Scanned PDFs have no text layer and need OCR, which is not bundled."},
 {id:"worldlens", name:"WORLDLENS", tag:"glossary lens",
  blurb:"Point it at foreign words and get plain meanings back. Small honest glossary today; a real lens later."},
 {id:"buywise", name:"BUYWISE", tag:"true delivered price",
  blurb:"Rank offers by what you actually pay — price plus shipping — not the sticker that hides the delivery fee."},
 {id:"overlay", name:"OVERLAY", tag:"glasses-style cards",
  blurb:"The card AANVI would put in front of your eyes: one title, a few lines, nothing else competing for attention."},
 {id:"profile", name:"PROFILE", tag:"login · local LLM · sync",
  blurb:"Your own local profile with its own memory, an optional free local LLM (Ollama or LM Studio on this machine — no key, no cloud), and one-file sync to move everything to another device."},
];
const $ = (s, el=document) => el.querySelector(s);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
async function api(path, body){
  const r = await fetch(path, {method:"POST", headers:{"Content-Type":"application/json"},
    body: JSON.stringify(body || {})});
  const data = await r.json().catch(() => ({}));
  if(!r.ok) throw new Error(data.error || ("HTTP " + r.status));
  return data;
}
function show(el, html){ el.innerHTML = html; }
function fail(el, e){ el.innerHTML = '<span class="err">' + esc(e.message) + "</span>"; }

/* ---------- tabs / toggles ---------- */
const tabs = $("#tabs"), panels = $("#panels");
MODULES.forEach(m => {
  const b = document.createElement("button");
  b.dataset.module = m.id;
  b.innerHTML = '<span class="dot"></span>' + m.name;
  b.onclick = () => select(m.id);
  tabs.appendChild(b);
  const s = document.createElement("section");
  s.className = "panel"; s.id = "panel-" + m.id;
  s.innerHTML = `<div class="hero"><h2>${m.name} <span class="muted" style="font-size:15px">· ${m.tag}</span></h2><p>${m.blurb}</p></div><div id="body-${m.id}"></div>`;
  panels.appendChild(s);
});
function select(id){
  document.querySelectorAll("#tabs button").forEach(b => b.classList.toggle("active", b.dataset.module === id));
  document.querySelectorAll(".panel").forEach(p => p.classList.toggle("active", p.id === "panel-" + id));
  history.replaceState(null, "", "#" + id);
}

/* ---------- AANVI ---------- */
$("#body-aanvi").innerHTML = `
<div class="grid">
 <div class="card"><h3>Command <span>remember · recall · tasks · lists · request · translate</span></h3>
  <div class="row" style="margin-top:0"><input id="aCmd" placeholder='remember Berlin train platform nine' value="recall train platform">
  <button class="primary" id="aGo">Run</button><button id="aMic" title="Voice input (browser speech recognition)">🎙 Speak</button>
  <button id="aAsk" title="Ask the optional local LLM, grounded in your memories">Ask local LLM</button></div>
  <div class="row"><label class="switch"><input type="checkbox" id="aSpeak"><span class="track"></span> read replies aloud</label>
  <span class="muted small" id="voiceNote"></span></div>
  <div class="chips">${["remember Berlin train platform nine","recall train platform","add task book dentist","add Oat Milk to Groceries","request pay rent 500","translate Bahnhof Ausgang Rechnung","negotiate: today only, trust me, revised price"].map(c=>`<button class="chip" data-cmd="${esc(c)}">${esc(c)}</button>`).join("")}</div>
  <label>Result</label><div class="out" id="aOut"></div></div>
 <div class="card"><h3>State <span>tasks, lists, approval ledger</span></h3><div id="aState" class="out"></div></div>
</div>`;
async function aanviRun(text){
  const out = $("#aOut");
  try{
    const r = await api("/api/aanvi", {text});
    show(out, "<span class='mono'>" + esc(JSON.stringify(r.result, null, 2)) + "</span>");
    renderState(r.state);
    if(typeof speak === "function") speak(
      r.result.reply || (r.result.results || []).map(m => m.text).join(". ")
      || "Done.");
  }catch(e){ fail(out, e); }
}
function renderState(s){
  if(!s) return;
  const li = (items, f) => items.length ? "<ul class='clean'>" + items.map(f).join("") + "</ul>" : "<p class='muted'>Nothing yet — load demo data or add some.</p>";
  $("#aState").innerHTML =
    "<h3>Tasks</h3>" + li(s.tasks, t => "<li>" + esc(t) + "</li>") +
    "<h3 style='margin-top:14px'>Lists</h3>" + li(Object.entries(s.lists), ([k,v]) => "<li><b>" + esc(k) + "</b>: " + esc(v.join(", ")) + "</li>") +
    "<h3 style='margin-top:14px'>Approval ledger</h3>" + li(s.ledger, e =>
      `<li>${esc(e.action)}${e.amount ? " · " + esc(e.amount) : ""} <span class="tag ${e.status === "approved" ? "ok" : "warn"}">${esc(e.status)}</span></li>`);
}
$("#aGo").onclick = () => aanviRun($("#aCmd").value);
$("#aCmd").addEventListener("keydown", e => { if(e.key === "Enter") aanviRun(e.target.value); });
document.querySelectorAll("[data-cmd]").forEach(b => b.onclick = () => { $("#aCmd").value = b.dataset.cmd; aanviRun(b.dataset.cmd); });

/* voice: browser-native, free. Note: some browsers (Chrome) process
   speech recognition on the vendor's servers — the toggle is yours. */
const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
if(!SR) $("#voiceNote").textContent = "Voice input not supported in this browser; typing works as always.";
function speak(text){
  if(!$("#aSpeak").checked || !("speechSynthesis" in window)) return;
  speechSynthesis.cancel();
  const u = new SpeechSynthesisUtterance(String(text).slice(0, 600));
  u.lang = (window.__profile && window.__profile.language) || "en";
  speechSynthesis.speak(u);
}
$("#aMic").onclick = () => {
  if(!SR){ $("#voiceNote").textContent = "Voice input not supported in this browser."; return; }
  const rec = new SR();
  rec.lang = (window.__profile && window.__profile.language) || "en";
  rec.interimResults = false;
  $("#aMic").textContent = "● Listening…";
  rec.onresult = e => { const text = e.results[0][0].transcript;
    $("#aCmd").value = text; aanviRun(text); };
  rec.onend = () => { $("#aMic").textContent = "🎙 Speak"; };
  rec.onerror = () => { $("#aMic").textContent = "🎙 Speak";
    $("#voiceNote").textContent = "Mic blocked or unavailable — check browser permission."; };
  rec.start();
};
$("#aAsk").onclick = async () => { const out = $("#aOut"); try{
  show(out, "Asking local LLM…");
  const r = await api("/api/llm", {action:"ask", text:$("#aCmd").value});
  show(out, esc(r.reply) + `<br><span class="muted small">${r.available
    ? "local model " + esc(r.model) : "no local LLM running — memory fallback"} · ${r.memories_used} memories used</span>`);
  speak(r.reply);
}catch(e){ fail(out, e); } };

/* ---------- GLANCE ---------- */
$("#body-glance").innerHTML = `
<div class="grid">
 <div class="card"><h3>Capture a memory</h3>
  <label>Text</label><input id="gText" value="Passport renewal appointment on Friday at the Bürgeramt">
  <label>Source</label><input id="gSource" value="chat">
  <label>Tags</label><input id="gTags" value="documents">
  <div class="row"><button class="primary" id="gCapture">Capture</button>
  <label class="switch"><input type="checkbox" id="gPerm" checked><span class="track"></span> source allowed</label></div>
  <label>Summarize long text</label>
  <textarea id="gLong">Berlin trains were delayed again on Monday morning. The platform was crowded and cold. Commuters checked their phones for updates. By nine the trains were running again and the platform emptied.</textarea>
  <div class="row"><button id="gSum">Summarize</button><button id="gExport">Export JSON</button><button id="gContra">Check contradictions</button></div>
 </div>
 <div class="card"><h3>Recall <span>TF-IDF, with provenance</span></h3>
  <div class="row" style="margin-top:0"><input id="gQuery" value="passport appointment"><button class="primary" id="gRecall">Recall</button></div>
  <label>Result</label><div class="out" id="gOut"></div></div>
</div>`;
const gOut = () => $("#gOut");
$("#gCapture").onclick = async () => { try{
  const r = await api("/api/glance", {action:"capture", text:$("#gText").value, source:$("#gSource").value, tags:$("#gTags").value});
  show(gOut(), r.stored ? `<span class="tag ok">stored</span> memory #${r.id} from ${esc(r.source)}`
    : `<span class="tag warn">${r.duplicate ? "duplicate" : esc(r.reason || "not stored")}</span>`);
}catch(e){ fail(gOut(), e); } };
$("#gPerm").onchange = async e => { try{
  await api("/api/glance", {action:"permission", source:$("#gSource").value, allowed:e.target.checked});
  show(gOut(), `Source <b>${esc($("#gSource").value)}</b> is now ${e.target.checked ? "<span class='tag ok'>allowed</span>" : "<span class='tag bad'>revoked</span> — its memories are hidden from recall and export"}.`);
}catch(err){ fail(gOut(), err); } };
$("#gRecall").onclick = async () => { try{
  const r = await api("/api/glance", {action:"recall", query:$("#gQuery").value});
  show(gOut(), r.results.length ? "<ul class='clean'>" + r.results.map(m =>
    `<li>${esc(m.text)}<br><span class="muted small">from ${esc(m.provenance)} · score ${m.score} · ${esc(m.created || "")}</span></li>`).join("") + "</ul>"
    : "No matching memory. Capture one first, or load demo data.");
}catch(e){ fail(gOut(), e); } };
$("#gSum").onclick = async () => { try{
  const r = await api("/api/glance", {action:"summarize", text:$("#gLong").value});
  show(gOut(), esc(r.summary));
}catch(e){ fail(gOut(), e); } };
$("#gExport").onclick = async () => { try{
  const r = await api("/api/glance", {action:"export"});
  show(gOut(), "<span class='mono'>" + esc(r.json) + "</span>");
}catch(e){ fail(gOut(), e); } };
$("#gContra").onclick = async () => { try{
  const r = await api("/api/glance", {action:"contradictions"});
  show(gOut(), r.contradictions.length ? esc(JSON.stringify(r.contradictions, null, 2)) : "No contradictions found.");
}catch(e){ fail(gOut(), e); } };

/* ---------- NEAR ---------- */
$("#body-near").innerHTML = `
<div class="grid">
 <div class="card"><h3>Share something</h3>
  <label>Person</label><input id="nPerson" value="Partner">
  <label>Kind</label><select id="nKind"><option>note</option><option>photo</option><option>plan</option><option>voice note</option></select>
  <label>Text</label><input id="nText" value="Sunset at Tempelhofer Feld, Saturday 19:40">
  <div class="row"><label class="switch"><input type="checkbox" id="nConsent"><span class="track"></span> they consented to sharing</label></div>
  <div class="row"><button class="primary" id="nShare">Share</button></div>
  <p class="muted small">Try sharing with consent off first — NEAR refuses. That refusal is the feature.</p></div>
 <div class="card"><h3>Shared timeline</h3><div class="out" id="nOut"></div></div>
</div>`;
async function nearTimeline(){
  const r = await api("/api/near", {action:"timeline"});
  show($("#nOut"), r.items.length ? "<ul class='clean'>" + r.items.map(i =>
    `<li><span class="tag info">${esc(i.kind)}</span> ${esc(i.text)} <span class="muted small">· with ${esc(i.person)}</span></li>`).join("") + "</ul>"
    : "Nothing shared yet.");
}
$("#nConsent").onchange = async e => { await api("/api/near", {action:"consent", person:$("#nPerson").value, ok:e.target.checked}); };
$("#nShare").onclick = async () => { try{
  const r = await api("/api/near", {action:"share", person:$("#nPerson").value, kind:$("#nKind").value, text:$("#nText").value});
  if(!r.shared) show($("#nOut"), `<span class="tag bad">not shared</span> consent required from ${esc($("#nPerson").value)} first.`);
  else await nearTimeline();
}catch(e){ fail($("#nOut"), e); } };

/* ---------- FINTRACE ---------- */
$("#body-fintrace").innerHTML = `
<div class="grid">
 <div>
  <div class="card"><h3>Upload a ledger <span>PDF statement or CSV, max 10 MB, stays on this machine</span></h3>
   <div class="drop" id="fDrop" role="button" tabindex="0" aria-label="Upload PDF or CSV ledger">
     <b>Drop your PDF or CSV here</b><br>or click to choose a file
     <div class="file" id="fFileName"></div></div>
   <input type="file" id="fFile" accept=".pdf,.csv,application/pdf,text/csv" hidden>
   <label>Large-amount threshold</label><input id="fThreshold" type="number" value="10000">
   <label>Expected total (reconciliation)</label><input id="fExpected" type="number" value="21751">
   <p class="muted small">PDFs are read from their text layer. A scanned statement has none —
   FINTRACE will say so instead of guessing. With two amounts on a line, the last is
   treated as the running balance.</p></div>
  <div class="card" style="margin-top:16px"><h3>…or paste CSV <span>date, description, amount, entity</span></h3>
   <textarea id="fCsv" style="min-height:130px">date,description,amount,entity
2026-12-26,Invoice to Acme,10000,Acme
2026-12-26,Invoice to Acme,10000,Acme
2026-12-28,Salary,3000,Employer
2026-12-29,Rent to landlord,-1200,Landlord
2026-12-30,Software subscription,-49,SaaS Co</textarea>
   <div class="row"><button class="primary" id="fGo">Run forensic checks</button></div></div>
 </div>
 <div class="card"><h3>Findings</h3><div class="out" id="fOut"></div></div>
</div>`;
function renderFintrace(r){
  const out = $("#fOut");
  const flags = f => f.map(x => `<span class="tag ${x === "duplicate" ? "bad" : "warn"}">${esc(x)}</span>`).join(" ");
  show(out,
    (r.filename ? `<p><span class="tag info">${esc(r.kind.toUpperCase())}</span> <b>${esc(r.filename)}</b></p>` : "") +
    `<p>${r.rows} rows · <b>${r.anomalies.length} anomalies</b> · total ${r.reconcile.total} vs expected ${r.reconcile.expected} ` +
    `<span class="tag ${r.reconcile.reconciled ? "ok" : "bad"}">${r.reconcile.reconciled ? "reconciled" : "difference " + r.reconcile.difference}</span></p>` +
    (r.anomalies.length ? "<table><tr><th>Citation</th><th>Entry</th><th>Amount</th><th>Flags</th></tr>" +
      r.anomalies.map(a => `<tr><td class="mono">${esc(a.citation)}</td><td>${esc(a.date)} · ${esc(a.description)}</td><td>${a.amount}</td><td>${flags(a.flags)}</td></tr>`).join("") + "</table>" : "<p>No anomalies.</p>") +
    "<h3 style='margin-top:14px'>Entity totals</h3><table>" +
    Object.entries(r.entities).map(([k,v]) => `<tr><td>${esc(k)}</td><td>${v.total}</td><td class="muted">${v.count} entries</td></tr>`).join("") + "</table>" +
    "<h3 style='margin-top:14px'>Benford first digits</h3><p class='mono small'>" +
    Object.entries(r.benford).map(([d,v]) => d + ": " + v.observed + "/" + v.expected).join("  ") + "</p>");
}
$("#fGo").onclick = async () => { try{
  renderFintrace(await api("/api/fintrace", {csv:$("#fCsv").value,
    threshold:Number($("#fThreshold").value), expected:Number($("#fExpected").value)}));
}catch(e){ fail($("#fOut"), e); } };
async function fintraceUpload(file){
  if(!file) return;
  $("#fFileName").textContent = file.name;
  const out = $("#fOut");
  show(out, "Analysing " + esc(file.name) + " …");
  try{
    const q = new URLSearchParams({filename:file.name,
      threshold:$("#fThreshold").value, expected:$("#fExpected").value});
    const r = await fetch("/api/fintrace/upload?" + q,
      {method:"POST", headers:{"Content-Type":file.type || "application/octet-stream"}, body:file});
    const data = await r.json().catch(() => ({}));
    if(!r.ok) throw new Error(data.error || ("HTTP " + r.status));
    renderFintrace(data);
  }catch(e){ fail(out, e); }
}
const fDrop = $("#fDrop"), fFile = $("#fFile");
fDrop.onclick = () => fFile.click();
fDrop.onkeydown = e => { if(e.key === "Enter" || e.key === " ") fFile.click(); };
fFile.onchange = () => fintraceUpload(fFile.files[0]);
["dragenter","dragover"].forEach(ev => fDrop.addEventListener(ev, e => { e.preventDefault(); fDrop.classList.add("over"); }));
["dragleave","drop"].forEach(ev => fDrop.addEventListener(ev, e => { e.preventDefault(); fDrop.classList.remove("over"); }));
fDrop.addEventListener("drop", e => fintraceUpload(e.dataTransfer.files[0]));

/* ---------- WORLDLENS ---------- */
$("#body-worldlens").innerHTML = `
<div class="grid">
 <div class="card"><h3>Words to translate</h3>
  <div class="row" style="margin-top:0"><input id="wText" value="Bahnhof Ausgang Rechnung danke"><button class="primary" id="wGo">Translate</button></div>
  <p class="muted small">Known today: ausgang, bahnhof, rechnung, danke, panik, dhanyavadalu, shukriya. Unknown words are skipped, never guessed.</p></div>
 <div class="card"><h3>Meanings</h3><div class="out" id="wOut"></div></div>
</div>`;
$("#wGo").onclick = async () => { try{
  const r = await api("/api/worldlens", {text:$("#wText").value});
  const entries = Object.entries(r.glossary);
  show($("#wOut"), entries.length ? "<table>" + entries.map(([k,v]) => `<tr><td class="mono">${esc(k)}</td><td>${esc(v)}</td></tr>`).join("") + "</table>" : "No known words in that text.");
}catch(e){ fail($("#wOut"), e); } };

/* ---------- BUYWISE ---------- */
const offerRow = (name, price, shipping, rating) => `<tr>
  <td><input class="o-name" value="${name}"></td>
  <td><input class="o-price" type="number" step="0.01" value="${price}"></td>
  <td><input class="o-ship" type="number" step="0.01" value="${shipping}"></td>
  <td><input class="o-rating" type="number" step="0.1" value="${rating}"></td></tr>`;
$("#body-buywise").innerHTML = `
<div class="grid">
 <div class="card"><h3>Offers</h3>
  <table><tr><th>Shop</th><th>Price €</th><th>Shipping €</th><th>Rating</th></tr>
  ${offerRow("CheapSticker", 39.99, 12.99, 4.1)}${offerRow("HonestPrice", 47.50, 0, 4.8)}${offerRow("MiddleMart", 44.00, 4.99, 4.5)}</table>
  <div class="row"><button class="primary" id="bGo">Rank by delivered total</button></div></div>
 <div class="card"><h3>Ranking</h3><div class="out" id="bOut"></div></div>
</div>`;
$("#bGo").onclick = async () => { try{
  const offers = [...document.querySelectorAll("#body-buywise tbody tr, #body-buywise table tr")].slice(1).map(tr => ({
    name: tr.querySelector(".o-name").value,
    price: Number(tr.querySelector(".o-price").value),
    shipping: Number(tr.querySelector(".o-ship").value),
    rating: Number(tr.querySelector(".o-rating").value)}));
  const r = await api("/api/buywise", {offers});
  show($("#bOut"), "<table><tr><th>#</th><th>Shop</th><th>Delivered</th><th></th></tr>" +
    r.ranked.map((o,i) => `<tr><td>${i+1}</td><td>${esc(o.name)}</td><td><b>€${o.total.toFixed(2)}</b> <span class="muted small">(${o.price} + ${o.shipping} shipping)</span></td><td>${i === 0 ? '<span class="tag ok">best</span>' : ""}</td></tr>`).join("") + "</table>");
}catch(e){ fail($("#bOut"), e); } };

/* ---------- OVERLAY ---------- */
$("#body-overlay").innerHTML = `
<div class="grid">
 <div class="card"><h3>Card content</h3>
  <label>Title</label><input id="oTitle" value="Next train">
  <label>Lines (one per row)</label><textarea id="oLines">S9 to Spandau · platform 9
Departs 13:42 · on time
Passport appointment Friday</textarea>
  <div class="row"><button class="primary" id="oGo">Render card</button></div>
  <label>Plain-text card (what the code returns)</label><div class="out mono" id="oText"></div></div>
 <div class="card"><h3>Preview <span>as it would sit in your view</span></h3>
  <div class="glasses"><div class="overlay-card" id="oCard"></div></div></div>
</div>`;
async function overlayRender(){ try{
  const lines = $("#oLines").value.split("\n").filter(s => s.trim());
  const r = await api("/api/overlay", {title:$("#oTitle").value, lines});
  $("#oText").textContent = r.card;
  $("#oCard").innerHTML = "<h4>" + esc(r.title) + "</h4>" + r.lines.map(l => "<p>" + esc(l) + "</p>").join("");
}catch(e){ fail($("#oText"), e); } }
$("#oGo").onclick = overlayRender;

/* ---------- PROFILE: login, local LLM, sync ---------- */
$("#body-profile").innerHTML = `
<div class="grid">
 <div class="card"><h3>Local profile <span>own memory per profile, password hashed on this machine</span></h3>
  <label>Username</label><input id="pUser" autocomplete="username" placeholder="vaibhav">
  <label>Password (8+ characters)</label><input id="pPass" type="password" autocomplete="current-password">
  <label>Display name</label><input id="pName" placeholder="Vaibhav">
  <label>Language (voice + replies)</label>
  <select id="pLang"><option value="en">English</option><option value="te">Telugu</option>
  <option value="hi">Hindi</option><option value="ne">Nepali</option><option value="de">German</option></select>
  <div class="row"><button class="primary" id="pLogin">Log in</button>
  <button id="pRegister">Create profile</button><button id="pLogout">Log out</button></div>
  <label>Status</label><div class="out" id="pOut"></div></div>
 <div class="card"><h3>Local LLM <span>optional, free, on this machine</span></h3>
  <div class="out" id="llmOut"></div>
  <p class="muted small">Install <span class="mono">ollama.com</span>, run
  <span class="mono">ollama pull llama3.2</span>, then use
  <b>Ask local LLM</b> in AANVI. LM Studio works too:
  <span class="mono">AANVI_LLM_KIND=openai AANVI_LLM_URL=http://127.0.0.1:1234 python3 server.py</span>.
  Nothing leaves this machine; without a model the rule router answers.</p>
  <h3 style="margin-top:16px">Sync <span>one file, any device</span></h3>
  <div class="row"><button class="primary" id="sExport">Export sync file</button>
  <label class="switch" style="cursor:pointer"><input type="file" id="sFile" accept=".json,application/json" style="display:none">
  <span class="track"></span> import sync file</label></div>
  <p class="muted small">Export downloads memories, tasks, lists, ledger and NEAR as JSON.
  Import merges into the current profile — duplicates skipped, nothing wiped.
  Move the file to your other device and import there: same profile, same data.</p>
  <div class="out" id="sOut"></div></div>
</div>`;
async function refreshProfile(){
  try{
    const r = await api("/api/auth", {action:"me"});
    window.__profile = r.profile;
    $("#profilePill").textContent = r.profile
      ? "👤 " + (r.profile.display_name || r.profile.username) : "guest";
    $("#llmPill").innerHTML = r.llm.available
      ? "<b>●</b> local LLM: " + esc(r.llm.model)
      : "local LLM: off (optional)";
    show($("#pOut"), r.profile
      ? `Logged in as <b>${esc(r.profile.username)}</b> — this profile has its own memory, tasks and lists.`
      : "Guest mode. Create a profile to keep your own separated memory.");
    show($("#llmOut"), r.llm.available
      ? `<span class="tag ok">running</span> ${esc(r.llm.kind)} at ${esc(r.llm.url)} · model <b>${esc(r.llm.model)}</b>${r.llm.model_ready ? "" : " — model not pulled yet"}<br><span class="muted small">installed: ${esc((r.llm.models || []).join(", ") || "none")}</span>`
      : `<span class="tag warn">not running</span> ${esc(r.llm.hint || "")}`);
    return r;
  }catch(e){ fail($("#pOut"), e); }
}
async function auth(action){
  try{
    const r = await api("/api/auth", {action, username:$("#pUser").value,
      password:$("#pPass").value, display_name:$("#pName").value,
      language:$("#pLang").value});
    $("#pPass").value = "";
    await refreshProfile();
    const s = await api("/api/state", {}); renderState(s.state);
    nearTimeline().catch(() => {});
    show($("#pOut"), `Welcome, <b>${esc(r.profile.display_name || r.profile.username)}</b>. Your profile data is separate from guest.`);
  }catch(e){ fail($("#pOut"), e); }
}
$("#pLogin").onclick = () => auth("login");
$("#pRegister").onclick = () => auth("register");
$("#pLogout").onclick = async () => { await api("/api/auth", {action:"logout"});
  await refreshProfile(); const s = await api("/api/state", {}); renderState(s.state); };
$("#sExport").onclick = async () => { try{
  const r = await api("/api/sync", {action:"export"});
  const blob = new Blob([JSON.stringify(r.bundle, null, 2)], {type:"application/json"});
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = "aanvi-sync-" + (r.bundle.profile.username || "guest") + ".json";
  a.click(); URL.revokeObjectURL(a.href);
  show($("#sOut"), `Exported ${r.bundle.memories.length} memories, ${r.bundle.tasks.length} tasks. Import this file on any device.`);
}catch(e){ fail($("#sOut"), e); } };
$("#sFile").onchange = async e => { const f = e.target.files[0]; if(!f) return; try{
  const bundle = JSON.parse(await f.text());
  const r = await api("/api/sync", {action:"import", bundle});
  show($("#sOut"), `<span class="tag ok">merged</span> ${esc(JSON.stringify(r.imported))} new items; duplicates skipped.`);
  const s = await api("/api/state", {}); renderState(s.state);
}catch(err){ fail($("#sOut"), err); } };

/* ---------- demo + boot ---------- */
async function loadDemo(){
  const r = await api("/api/demo", {});
  renderState(r.state);
  await nearTimeline().catch(() => {});
  return r;
}
$("#demoBtn").onclick = async () => { await loadDemo(); aanviRun("recall train platform"); };
(async () => {
  const start = (location.hash || "#aanvi").slice(1);
  select(MODULES.some(m => m.id === start) ? start : "aanvi");
  overlayRender();
  refreshProfile();
  if(new URLSearchParams(location.search).has("demo")){
    await loadDemo();
    aanviRun("recall train platform");
    $("#fGo").click(); $("#bGo").click(); $("#wGo").click(); $("#gRecall").click();
  } else {
    const r = await api("/api/state", {}).catch(() => null);
    if(r) renderState(r.state);
    nearTimeline().catch(() => {});
  }
})();
</script>
</body>
</html>
"""
