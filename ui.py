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
<link rel="manifest" href="/manifest.webmanifest">
<meta name="theme-color" content="#121724">
<link rel="icon" href="/icon.svg" type="image/svg+xml">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="Aanvi">
<style>
:root{
  --bg:#0b0e14; --panel:#121724; --panel2:#171e30; --line:#232c44;
  --text:#eef1fa; --muted:#aeb9d4; --accent:#6ea8fe; --accent2:#9d7bff;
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
textarea{min-height:84px;resize:vertical;font-size:14px}
.row{display:flex;gap:8px;flex-wrap:wrap;margin-top:12px;align-items:center}
.row input{flex:1}
.chips{display:flex;gap:6px;flex-wrap:wrap;margin-top:10px}
.chip{font-size:12.5px;padding:5px 11px;border-radius:999px;color:var(--muted)}
.out{background:#0d1220;border:1px solid var(--line);border-radius:10px;padding:12px 14px;
  min-height:64px;white-space:pre-wrap;word-break:break-word;font-size:14px}
.out:empty::before{content:"Your answer will appear here.";color:var(--muted)}
details{margin-top:12px;color:var(--muted);font-size:13px}
details summary{cursor:pointer;color:var(--muted)}
details summary:hover{color:var(--text)}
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
.mini{padding:2px 10px;font-size:12.5px;border-radius:999px}
.done{text-decoration:line-through;color:var(--muted)}
input[type=checkbox].tick{width:auto;accent-color:var(--ok);margin-right:8px}
.taskrow{display:flex;align-items:center;gap:6px}
.taskrow .grow{flex:1}
:focus-visible{outline:3px solid var(--accent);outline-offset:2px;border-radius:6px}
.skip{position:absolute;left:-9999px;top:0;background:var(--accent);color:#fff;padding:10px 16px;border-radius:0 0 10px 0;z-index:10;font-weight:700}
.skip:focus{left:0}
body.large-text{font-size:18px}
body.large-text .small,body.large-text header p{font-size:15px}
body.high-contrast{--bg:#000;--panel:#0a0a12;--panel2:#141422;--line:#5a6a94;--text:#fff;--muted:#d5dcee;--accent:#9cc2ff}
body.high-contrast .hero{background:#101426}
.mini{min-height:36px;padding:6px 12px}
input[type=checkbox].tick{width:22px;height:22px;flex:none}
@media(pointer:coarse){button,nav button{min-height:44px}.mini{min-height:44px}}
@media(max-width:820px){input,select,textarea{font-size:16px}table{display:block;overflow-x:auto}header,nav,main,footer{padding-left:16px;padding-right:16px}}
.appcard{display:flex;flex-direction:column;gap:6px}
.apphead{display:flex;align-items:center;gap:10px}
.appicon{font-size:26px;line-height:1}
.apphead h3{margin:0;flex:1}
.wizard{border-top:1px solid var(--line,#2a3040);margin-top:8px;padding-top:10px}
.wizard ol{margin:8px 0;padding-left:20px}
.wizard li{margin:6px 0}
@media(prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
.drop .file{color:var(--accent);font-weight:600}

/* ---------- premium polish layer ---------- */
:root{--bg:#070a12;--panel:rgba(20,26,44,.72);--panel2:rgba(28,36,60,.85);
 --line:rgba(140,165,255,.16);--text:#f4f6ff;--muted:#a9b6d8;
 --accent:#7db4ff;--accent2:#b18cff;--gold:#f2c879;--radius:20px}
body{background:
 radial-gradient(900px 520px at 88% -8%,rgba(125,180,255,.28),transparent 60%),
 radial-gradient(760px 480px at -10% 22%,rgba(177,140,255,.20),transparent 60%),
 radial-gradient(640px 420px at 55% 115%,rgba(242,200,121,.10),transparent 60%),
 var(--bg);background-attachment:fixed;letter-spacing:.1px}
header{padding:26px 34px 8px;max-width:1280px;margin:auto}
.logo{width:52px;height:52px;border-radius:16px;font-size:24px;
 background:linear-gradient(140deg,#7db4ff,#b18cff 60%,#f2c879);
 box-shadow:0 10px 34px rgba(125,180,255,.45),inset 0 1px 0 rgba(255,255,255,.5)}
header h1{font-size:25px;background:linear-gradient(90deg,#fff,#c9d9ff 55%,#e6d7ff);
 -webkit-background-clip:text;background-clip:text;color:transparent}
.pill{backdrop-filter:blur(14px);background:rgba(20,26,44,.55);
 box-shadow:inset 0 1px 0 rgba(255,255,255,.06)}
button{border-radius:13px;padding:9px 16px;backdrop-filter:blur(10px);
 transition:transform .16s ease,border-color .16s ease,box-shadow .16s ease}
button:hover{transform:translateY(-1px);box-shadow:0 8px 24px rgba(0,0,0,.35)}
button:active{transform:translateY(0) scale(.98)}
button.primary{background:linear-gradient(135deg,#6ea8fe,#9d7bff);
 box-shadow:0 10px 28px rgba(110,168,254,.38),inset 0 1px 0 rgba(255,255,255,.45)}
nav{padding:16px 34px;max-width:1280px;margin:auto}
nav button{border-radius:999px;padding:10px 18px;background:rgba(20,26,44,.55)}
nav button.active{box-shadow:0 10px 30px rgba(125,180,255,.40)}
main{padding:6px 34px 36px;max-width:1280px;margin:auto}
footer{max-width:1280px;margin:auto;padding:0 34px 30px}
.hero{border-radius:24px;padding:28px 30px;
 background:linear-gradient(135deg,rgba(125,180,255,.20),rgba(177,140,255,.14) 55%,rgba(242,200,121,.08));
 box-shadow:0 24px 60px rgba(0,0,0,.35),inset 0 1px 0 rgba(255,255,255,.10);
 backdrop-filter:blur(16px)}
.hero h2{font-size:30px;letter-spacing:.8px}
.card{border-radius:var(--radius);padding:22px;backdrop-filter:blur(16px);
 background:linear-gradient(165deg,rgba(28,36,60,.82),rgba(16,21,38,.78));
 box-shadow:0 20px 50px rgba(0,0,0,.32),inset 0 1px 0 rgba(255,255,255,.07);
 transition:transform .18s ease,box-shadow .18s ease}
.card:hover{transform:translateY(-2px);box-shadow:0 26px 60px rgba(0,0,0,.40),inset 0 1px 0 rgba(255,255,255,.09)}
.card h3{font-size:16px}
input,textarea,select{border-radius:13px;background:rgba(9,13,24,.72);padding:11px 13px;
 transition:border-color .15s ease,box-shadow .15s ease}
input:focus,textarea:focus,select:focus{border-color:var(--accent);outline:none;
 box-shadow:0 0 0 4px rgba(125,180,255,.18)}
.out{border-radius:16px;background:rgba(9,13,24,.62);padding:15px 17px}
.chip{transition:all .15s ease}.chip:hover{color:#fff;border-color:var(--accent)}
.tag{padding:2px 10px}
.drop{border-radius:20px;padding:28px}
.glasses{border-radius:28px;background:radial-gradient(420px 240px at 50% 0%,rgba(125,180,255,.22),transparent),linear-gradient(160deg,#101a30,#070c18)}
.overlay-card{border-radius:20px;box-shadow:0 22px 60px rgba(0,0,0,.55)}
/* live conversation */
.live-wrap{display:flex;gap:18px;align-items:center;flex-wrap:wrap}
.orb{width:104px;height:104px;border-radius:50%;flex:none;position:relative;
 background:radial-gradient(circle at 32% 28%,#fff 0,#cfe2ff 12%,#7db4ff 38%,#9d7bff 72%,#4b348f 100%);
 box-shadow:0 18px 50px rgba(125,180,255,.45),inset 0 -14px 30px rgba(0,0,0,.35),inset 0 10px 24px rgba(255,255,255,.45);
 transition:transform .25s ease}
.orb::after{content:"";position:absolute;inset:-14px;border-radius:50%;
 border:1px solid rgba(125,180,255,.35);opacity:.7}
.orb.listening{animation:orbPulse 1.15s ease-in-out infinite}
.orb.thinking{animation:orbSpin 1.6s linear infinite;filter:saturate(1.4)}
.orb.speaking{animation:orbTalk .55s ease-in-out infinite}
@keyframes orbPulse{0%,100%{transform:scale(1)}50%{transform:scale(1.09)}}
@keyframes orbTalk{0%,100%{transform:scale(1)}50%{transform:scale(1.05,1.10)}}
@keyframes orbSpin{from{transform:rotate(0)}to{transform:rotate(360deg)}}
.live-state{font-size:20px;font-weight:700;margin:0}
.transcript:empty::before{content:"Your conversation will appear here.";color:var(--muted)}
.transcript{display:flex;flex-direction:column;gap:9px;max-height:330px;overflow:auto;padding:4px}
.bubble{max-width:86%;padding:11px 15px;border-radius:19px;line-height:1.45;
 animation:fade .22s ease;white-space:pre-wrap;word-break:break-word}
.bubble.you{align-self:flex-end;background:linear-gradient(135deg,#6ea8fe,#9d7bff);color:#fff;border-bottom-right-radius:6px}
.bubble.aanvi{align-self:flex-start;background:rgba(28,36,60,.92);border:1px solid var(--line);border-bottom-left-radius:6px}
.bubble small{display:block;opacity:.75;font-size:11.5px;margin-bottom:3px;letter-spacing:.4px}
.interim{opacity:.65;font-style:italic}
@media(max-width:820px){header,nav,main,footer{padding-left:16px;padding-right:16px}
 .hero{padding:22px}.hero h2{font-size:24px}.orb{width:82px;height:82px}}
.appcard{display:flex;flex-direction:column;gap:6px}
.apphead{display:flex;align-items:center;gap:10px}
.appicon{font-size:26px;line-height:1}
.apphead h3{margin:0;flex:1}
.wizard{border-top:1px solid var(--line,#2a3040);margin-top:8px;padding-top:10px}
.wizard ol{margin:8px 0;padding-left:20px}
.wizard li{margin:6px 0}
@media(prefers-reduced-motion:reduce){.orb{animation:none!important}}

</style>
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header>
  <div class="logo">A</div>
  <div>
    <h1>AANVI · AI Portfolio</h1>
    <p>Your assistant, your memory, and a second pair of eyes on your money.</p>
  </div>
  <div class="spacer"></div>
  <span class="pill"><b>●</b> private · stays on this device</span>
  <span class="pill" id="llmPill">smart answers: checking…</span>
  <span class="pill" id="profilePill">Guest</span>
  <span class="pill" id="netPill">online</span>
  <button id="a11yText" aria-pressed="false" title="Make text bigger">A+ Larger text</button>
  <button id="a11yContrast" aria-pressed="false" title="Stronger colours for easier reading">High contrast</button>
  <button id="demoBtn" class="primary">Try with sample data</button>
</header>

<nav id="tabs" role="tablist" aria-label="Sections"></nav>
<main id="main" tabindex="-1"><div id="panels"></div></main>
<footer>Everything here stays on this device. Nothing is sent, paid or deleted without your OK.
<details><summary>For the curious — how it works, honestly</summary>
<p>Aanvi follows simple rules you can predict, memory search matches by meaning,
and money checks look for repeats and unusual amounts. Smarter answers are
optional: connect a free helper that runs on this device (see PROFILE).
Voice uses your browser's listening and speaking tools. Glasses and controlling
other devices are future plans, not features yet. Anything important waits for
your approval — Aanvi never does it on her own.</p></details></footer>

<script>
const MODULES = [
 {id:"today", name:"TODAY", tag:"your day at a glance",
  blurb:"What needs you today: tasks due, things waiting for your OK, and the memories you pinned. Add a task in plain words — \u201cbook dentist tomorrow\u201d works."},
 {id:"aanvi", name:"AANVI", tag:"your assistant",
  blurb:"Just ask in plain words. Try: remember …, recall …, add task …, add Oat Milk to Groceries."},
 {id:"glance", name:"GLANCE", tag:"your memory",
  blurb:"Save what matters and find it later in your own words — no need to remember exactly how you said it. You choose what stays visible."},
 {id:"near", name:"NEAR", tag:"share with someone close",
  blurb:"A shared space for two people. Nothing is shared until the other person says yes."},
 {id:"fintrace", name:"FINTRACE", tag:"check your money",
  blurb:"Upload a bank statement or a list of payments. We point out entries that look odd — the same payment twice, very large amounts, weekend entries — so you can check them yourself."},
 {id:"worldlens", name:"WORLDLENS", tag:"understand foreign words",
  blurb:"Type words you don't know and get plain meanings back."},
 {id:"buywise", name:"BUYWISE", tag:"compare true prices",
  blurb:"See what you really pay, delivery included — not just the sticker price."},
 {id:"overlay", name:"OVERLAY", tag:"simple cards, at a glance",
  blurb:"One clear card with only what matters right now. Nothing else competing for attention."},
 {id:"apps", name:"APPS", tag:"connect your other apps",
  blurb:"Tap Connect, sign in with that app, done. Aanvi can then read a little of it for you — recent mail, what is coming up, your files. Nothing is sent, posted or deleted, and Disconnect removes your key from this device."},
 {id:"profile", name:"PROFILE", tag:"your account",
  blurb:"Make it yours: your own private space, smarter answers if you want them, and take everything with you to another device."},
];
const $ = (s, el=document) => el.querySelector(s);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
async function api(path, body){
  let r;
  try{
    r = await fetch(path, {method:"POST", headers:{"Content-Type":"application/json"},
      body: JSON.stringify(body || {})});
  }catch(e){
    /* Offline: queue what you asked Aanvi; it runs when you are back.
       Nothing is lost because the Mac slept or the train lost signal. */
    if(path === "/api/aanvi" && body && body.text){
      const q = JSON.parse(localStorage.getItem("aanvi-offline-queue") || "[]");
      q.push(body.text);
      localStorage.setItem("aanvi-offline-queue", JSON.stringify(q));
      return {result:{reply:"You're offline — I've kept that safe and I'll do it the moment we're back.", chat:true, emotion:"calm"},
              state:null, queued:true};
    }
    throw new Error("offline");
  }
  const data = await r.json().catch(() => ({}));
  if(!r.ok) throw new Error(data.error || ("HTTP " + r.status));
  return data;
}
async function flushOfflineQueue(){
  const q = JSON.parse(localStorage.getItem("aanvi-offline-queue") || "[]");
  if(!q.length) return;
  localStorage.setItem("aanvi-offline-queue", "[]");
  for(const text of q){ try{ await api("/api/aanvi", {text}); }catch(e){} }
  refreshToday().catch(() => {});
}
function netStatus(){
  const q = JSON.parse(localStorage.getItem("aanvi-offline-queue") || "[]");
  $("#netPill").textContent = navigator.onLine
    ? (q.length ? q.length + " waiting to sync" : "online")
    : "offline — Aanvi keeps your words safe";
}
window.addEventListener("online", () => { netStatus(); flushOfflineQueue(); });
window.addEventListener("offline", netStatus);
function show(el, html){ el.innerHTML = html; }
const FRIENDLY = [
 [/scanned|text layer|no readable/i, "This looks like a scanned paper statement, so we can't read it yet. Try the PDF your bank app downloads."],
 [/not a PDF/i, "That file isn't a PDF. Please choose a PDF or CSV file."],
 [/CSV/i, "We couldn't read that file. Please check it's a CSV list of payments."],
 [/sync bundle/i, "That isn't a data file from Aanvi. Please choose the file you downloaded here."],
 [/username: 3-32/i, "Pick a username with 3–32 letters or numbers."],
 [/log in first/i, "Please log in first."],
 [/expected|unknown .* action|HTTP/i, "Something went wrong. Please try again."],
];
function fail(el, e){
  const hit = FRIENDLY.find(([re]) => re.test(e.message || ""));
  el.innerHTML = '<span class="err">' + esc(hit ? hit[1] : e.message) + "</span>";
}

/* ---------- tabs / toggles ---------- */
const tabs = $("#tabs"), panels = $("#panels");
MODULES.forEach(m => {
  const b = document.createElement("button");
  b.dataset.module = m.id;
  b.id = "tab-" + m.id;
  b.setAttribute("role", "tab");
  b.setAttribute("aria-selected", "false");
  b.setAttribute("aria-controls", "panel-" + m.id);
  b.innerHTML = '<span class="dot"></span>' + m.name;
  b.onclick = () => select(m.id);
  tabs.appendChild(b);
  const s = document.createElement("section");
  s.className = "panel"; s.id = "panel-" + m.id;
  s.setAttribute("role", "tabpanel");
  s.setAttribute("aria-labelledby", "tab-" + m.id);
  s.innerHTML = `<div class="hero"><h2>${m.name} <span class="muted" style="font-size:15px">· ${m.tag}</span></h2><p>${m.blurb}</p></div><div id="body-${m.id}"></div>`;
  panels.appendChild(s);
});
function select(id){
  document.querySelectorAll("#tabs button").forEach(b => {
    const on = b.dataset.module === id;
    b.classList.toggle("active", on);
    b.setAttribute("aria-selected", on ? "true" : "false");
    b.tabIndex = on ? 0 : -1;
  });
  document.querySelectorAll(".panel").forEach(p => p.classList.toggle("active", p.id === "panel-" + id));
  history.replaceState(null, "", "#" + id);
}


/* keyboard: arrows move between sections, / jumps to search */
$("#tabs").addEventListener("keydown", e => {
  const ids = MODULES.map(m => m.id);
  const current = ids.indexOf(document.activeElement.dataset.module);
  if(current < 0) return;
  let next = null;
  if(e.key === "ArrowRight") next = ids[(current + 1) % ids.length];
  else if(e.key === "ArrowLeft") next = ids[(current - 1 + ids.length) % ids.length];
  else if(e.key === "Home") next = ids[0];
  else if(e.key === "End") next = ids[ids.length - 1];
  if(next){ e.preventDefault(); select(next); $("#tab-" + next).focus(); }
});
document.addEventListener("keydown", e => {
  const typing = /INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName);
  if(e.key === "/" && !typing){
    e.preventDefault(); select("today"); $("#tSearch").focus();
  }
});

/* ---------- TODAY ---------- */
$("#body-today").innerHTML = `
<div class="card" style="margin-bottom:16px"><h3 id="greeting">Hello.</h3>
 <p class="muted small" id="greetingSub">Aanvi learns how you like things — a little more every day. You can see or erase what she has learned in PROFILE.</p></div>
<div class="grid">
 <div class="card"><h3>Add something</h3>
  <div class="row" style="margin-top:0"><input id="tAdd" aria-label="New task" placeholder="book dentist tomorrow">
  <button class="primary" id="tAddGo">Add task</button></div>
  <details><summary>More options — pick a date</summary>
   <div class="row"><input type="date" id="tDue" aria-label="Due date">
   <select id="tPriority" aria-label="Importance">
     <option value="normal">Normal</option><option value="high">Important</option>
     <option value="low">Low</option></select></div></details>
  <div class="chips">${["remind me to call mum tomorrow","add task pay rent today","add Milk to Groceries","today"].map(c=>`<button class="chip" data-today-cmd="${esc(c)}">${esc(c)}</button>`).join("")}</div>
  <label>Find anything — memories, tasks, lists <span class="muted">(press / anywhere)</span></label>
  <div class="row" style="margin-top:0"><input id="tSearch" aria-label="Search everything" placeholder="passport, dentist, milk…">
  <button id="tSearchGo">Search</button></div>
  <div class="out" id="tSearchOut" style="margin-top:10px"></div></div>
 <div class="card"><h3>Your day</h3><div class="out" id="tOut"></div></div>
</div>`;
const dueTag = t => t.due ? ` <span class="tag ${t.due < new Date().toISOString().slice(0,10) && !t.done ? "bad" : "info"}">${esc(t.due)}</span>` : "";
const taskLi = t => `<li class="taskrow"><input type="checkbox" class="tick" data-act="task-done" data-id="${t.id}" aria-label="Mark done: ${esc(t.text)}" ${t.done ? "checked" : ""}>
  <span class="grow ${t.done ? "done" : ""}">${esc(t.text)}${t.priority === "high" ? ' <span class="tag warn">important</span>' : ""}${dueTag(t)}</span>
  <button class="mini" data-act="task-delete" data-id="${t.id}" title="Delete task" aria-label="Delete task ${esc(t.text)}">✕</button></li>`;
const ledgerLi = e => `<li class="taskrow"><span class="grow">${esc(e.action)}${e.amount ? " · " + esc(e.amount) : ""}</span>` +
  ((e.status !== "approved" && e.status !== "rejected")
    ? `<button class="mini" data-act="ledger-approve" data-id="${e.id}">Approve</button>
       <button class="mini" data-act="ledger-reject" data-id="${e.id}">Reject</button>`
    : `<span class="tag ${e.status === "approved" ? "ok" : "bad"}">${esc(e.status)}</span>`) + "</li>";
function renderToday(t){
  const el = $("#tOut"); if(!el || !t) return;
  if(t.greeting) $("#greeting").textContent = t.greeting;
  const section = (title, items, f) => items.length
    ? `<h3 style="margin-top:12px">${title}</h3><ul class="clean">${items.map(f).join("")}</ul>` : "";
  el.innerHTML =
    section("Overdue", t.overdue, taskLi) +
    section("Due today", t.due_today, taskLi) +
    section("Coming up", t.upcoming, taskLi) +
    section("No date yet", t.no_date, taskLi) +
    section("Waiting for your OK", t.approvals_waiting, ledgerLi) +
    section("Pinned memories", t.pinned_memories, m => `<li>📌 ${esc(m.text)}</li>`) +
    section("Recent memories", t.recent_memories, m => `<li>${esc(m.text)}</li>`) ||
    "<p class='muted'>Nothing yet — add a task, or try the sample data.</p>";
}
async function refreshToday(){
  const r = await api("/api/today", {});
  renderToday(r.today); renderState(r.state);
}
$("#tAddGo").onclick = async () => { if(!$("#tAdd").value.trim()) return;
  const r = await api("/api/tasks", {action:"add", text:$("#tAdd").value,
    due:$("#tDue").value || undefined, priority:$("#tPriority").value});
  $("#tAdd").value = ""; $("#tDue").value = ""; renderState(r.state); };
$("#tAdd").addEventListener("keydown", e => { if(e.key === "Enter") $("#tAddGo").click(); });
document.querySelectorAll("[data-today-cmd]").forEach(b => b.onclick = async () => {
  await api("/api/aanvi", {text:b.dataset.todayCmd}); refreshToday(); });
async function runSearch(){
  const q = $("#tSearch").value.trim(); if(!q) return;
  try{
    const r = await api("/api/search", {query:q});
    const parts = [];
    if(r.memories.length) parts.push("<b>Memories</b><ul class='clean'>" + r.memories.map(m => "<li>" + esc(m.text) + "</li>").join("") + "</ul>");
    if(r.tasks.length) parts.push("<b>Tasks</b><ul class='clean'>" + r.tasks.map(taskLi).join("") + "</ul>");
    if(r.list_items.length) parts.push("<b>Lists</b><ul class='clean'>" + r.list_items.map(i => "<li>" + esc(i.list) + ": " + esc(i.text) + "</li>").join("") + "</ul>");
    if(r.near.length) parts.push("<b>Shared</b><ul class='clean'>" + r.near.map(i => "<li>" + esc(i.text) + "</li>").join("") + "</ul>");
    show($("#tSearchOut"), parts.join("") || "Nothing found for that yet.");
  }catch(e){ fail($("#tSearchOut"), e); }
}
$("#tSearchGo").onclick = runSearch;
$("#tSearch").addEventListener("keydown", e => { if(e.key === "Enter") runSearch(); });

/* one delegated handler for every tick / approve / delete button */
document.addEventListener("click", async e => {
  const b = e.target.closest("[data-act]"); if(!b) return;
  const act = b.dataset.act, id = Number(b.dataset.id);
  try{
    if(act === "task-delete"){
      if(!confirm("Delete this task?")) return;
      renderState((await api("/api/tasks", {action:"delete", id})).state);
    }
    else if(act === "ledger-approve" || act === "ledger-reject")
      renderState((await api("/api/ledger", {action:act === "ledger-approve" ? "approve" : "reject", id})).state);
    else if(act === "list-remove")
      renderState((await api("/api/lists", {action:"remove", list:b.dataset.list, item:b.dataset.item})).state);
    else if(act === "near-delete"){ await api("/api/near", {action:"delete", id}); nearTimeline(); }
    else if(act === "mem-pin" || act === "mem-delete"){
      if(act === "mem-delete" && !confirm("Forget this memory for good?")) return;
      await api("/api/glance", act === "mem-pin"
        ? {action:"pin", id, pinned:b.dataset.pinned !== "1"} : {action:"delete", id});
      loadMemories(); refreshToday();
    }
  }catch(err){ alert(err.message); }
});
document.addEventListener("change", async e => {
  const b = e.target.closest("[data-act]"); if(!b) return;
  try{
    if(b.dataset.act === "task-done")
      renderState((await api("/api/tasks", {action:b.checked ? "done" : "undone", id:Number(b.dataset.id)})).state);
    else if(b.dataset.act === "list-toggle")
      renderState((await api("/api/lists", {action:"toggle", list:b.dataset.list, item:b.dataset.item, done:b.checked})).state);
  }catch(err){ alert(err.message); }
});

/* ---------- AANVI ---------- */
$("#body-aanvi").innerHTML = `
<div class="card" style="margin-bottom:16px"><h3>Talk with Aanvi <span>live conversation — she listens, answers, and does it</span></h3>
 <div class="live-wrap">
  <div class="orb" id="liveOrb" aria-hidden="true"></div>
  <div style="flex:1;min-width:240px">
   <p class="live-state" id="liveState">Tap Start talking, then just speak.</p>
   <p class="muted small" id="liveHint">Try: “Remind me to book dentist tomorrow”, “Remember train platform nine”, “I am tired today”, “What is on today?” Actions happen as you talk. Say “stop” or tap End to finish.</p>
   <div class="row"><button class="primary" id="liveStart">🎙 Start talking</button>
   <button id="liveStop" disabled>End conversation</button>
   <label class="switch"><input type="checkbox" id="liveSpeak" checked><span class="track"></span> she speaks back</label></div>
  </div>
 </div>
 <label>Conversation</label>
 <div class="transcript out" id="transcript" aria-live="polite"></div>
</div>
<div class="grid">
 <div class="card"><h3>Ask Aanvi <span>type, or tap Speak</span></h3>
  <div class="row" style="margin-top:0"><input id="aCmd" aria-label="Ask Aanvi" placeholder='remember Berlin train platform nine' value="recall train platform">
  <button class="primary" id="aGo">Ask</button><button id="aMic" title="Speak instead of typing">🎙 Speak</button>
  <button id="aAsk" title="A fuller answer, using what Aanvi remembers about you">Ask smarter</button></div>
  <div class="row"><label class="switch"><input type="checkbox" id="aSpeak"><span class="track"></span> read replies aloud</label>
  <span class="muted small" id="voiceNote"></span></div>
  <div class="chips">${["remember Berlin train platform nine","recall train platform","remind me to book dentist tomorrow","today","add Oat Milk to Groceries","request pay rent 500","translate Bahnhof Ausgang Rechnung","negotiate: today only, trust me, revised price"].map(c=>`<button class="chip" data-cmd="${esc(c)}">${esc(c)}</button>`).join("")}</div>
  <label>Answer</label><div class="out" id="aOut"></div>
  <details><summary>Everything you can ask</summary>
  <ul class="clean">
   <li><b>remember …</b> — save a memory</li>
   <li><b>recall …</b> — find a memory</li>
   <li><b>remind me to … tomorrow</b> — task with a date</li>
   <li><b>add task … today / friday / 2027-02-03</b>, add <b>urgent</b> for important</li>
   <li><b>done 3</b> · <b>delete task 3</b> · <b>tasks</b></li>
   <li><b>add Milk to Groceries</b> · <b>lists</b></li>
   <li><b>request pay rent 500</b> — waits for your OK, then <b>approve 1</b> or <b>reject 1</b></li>
   <li><b>translate Bahnhof Ausgang</b></li>
   <li><b>today</b> — your day · <b>search …</b> — find anything</li>
   <li>Checking a price someone quoted? Add <b>negotiate</b> and paste their words.</li>
  </ul></details></div>
 <div class="card"><h3>Your day <span>tasks, lists, and things waiting for your OK</span></h3><div id="aState" class="out"></div></div>
</div>`;
async function aanviRun(text){
  const out = $("#aOut");
  try{
    const r = await api("/api/aanvi", {text});
    show(out, humanResult(r.result));
    if(r.state) renderState(r.state);
    netStatus();
    if(typeof speak === "function") speak(
      r.result.reply || (r.result.results || []).map(m => m.text).join(". ")
      || "Done.", r.result.voice);
  }catch(e){ fail(out, e); }
}
const itemText = x => typeof x === "string" ? x : (x.done ? "✓ " : "") + (x.text || "");
function humanResult(r){
  if(!r) return "Done.";
  if(r.error) return '<span class="err">' + esc(
    r.error.startsWith("usage: add") ? "Try: add Oat Milk to Groceries"
    : r.error.startsWith("usage: request") ? "Try: request pay rent 500"
    : r.error) + "</span>";
  if(r.stored) return "Saved. I'll remember that.";
  if(r.duplicate) return "Already saved — no need to remember it twice.";
  if(r.reason === "permission_denied") return "That source is switched off in GLANCE, so I didn't save it.";
  if(r.results) return r.results.length
    ? "<ul class='clean'>" + r.results.map(m => "<li>" + esc(m.text) + "</li>").join("") + "</ul>"
    : "I don't remember anything about that yet.";
  if(r.action && r.status) return "Noted: <b>" + esc(r.action) + "</b>" +
    (r.amount ? " · " + esc(r.amount) : "") +
    (r.status === "approved" ? ". Approved." : ". I won't do it without your OK.");
  if(r.flags) return (r.flags.length
    ? "Careful — " + r.flags.map(f => ({pressure:"they're rushing you",
        vague_terms:"the terms are vague", number_change:"the price changed"}[f] || f)).join(", ") + ". "
    : "Nothing pushy spotted. ") + esc(r.move || "");
  if(r.glossary){ const e = Object.entries(r.glossary);
    return e.length ? "<table>" + e.map(([k,v]) => `<tr><td>${esc(k)}</td><td>${esc(v)}</td></tr>`).join("") + "</table>"
                    : "I don't know those words yet."; }
  if(r.tasks) return r.tasks.length ? "Your tasks:<ul class='clean'>" +
    r.tasks.map(t => "<li>" + esc(itemText(t)) + "</li>").join("") + "</ul>" : "No tasks yet.";
  if(r.lists){ const e = Object.entries(r.lists);
    return e.length ? e.map(([k,v]) => "<b>" + esc(k) + "</b>: " + esc(v.map(itemText).join(", "))).join("<br>")
                    : "No lists yet."; }
  if(r.ledger) return r.ledger.length ? r.ledger.map(e =>
    esc(e.action) + (e.amount ? " · " + esc(e.amount) : "") +
    (e.status === "approved" ? " — approved" : " — waiting for your OK")).join("<br>")
    : "Nothing waiting for your OK.";
  if(r.today){ const t = r.today; const n = t.overdue.length + t.due_today.length;
    return n ? `You have ${n} task${n === 1 ? "" : "s"} for today` +
      (t.approvals_waiting.length ? ` and ${t.approvals_waiting.length} waiting for your OK.` : ".")
      : "Nothing due today. Enjoy the quiet."; }
  if(r.entry) return "Noted: <b>" + esc(r.entry.action) + "</b> — " + esc(r.entry.status) + ".";
  if(r.task) return (r.reply ? esc(r.reply) : (r.task.done ? "Done: " : "Added: ") + esc(r.task.text) +
    (r.task.due ? " · due " + esc(r.task.due) : ""));
  if(r.deleted) return "Deleted: " + esc(r.deleted);
  if(r.memories || r.list_items) return "Found it — see TODAY search for details.";
  if(r.reply) return esc(r.reply);
  return "Done.";
}
function renderState(s){
  if(!s) return;
  const li = (items, f) => items.length ? "<ul class='clean'>" + items.map(f).join("") + "</ul>" : "<p class='muted'>Nothing yet — try the sample data, or add your own.</p>";
  const listLi = ([name, items]) => "<li><b>" + esc(name) + "</b><ul class='clean'>" +
    items.map(i => `<li class="taskrow"><input type="checkbox" class="tick" aria-label="Tick off ${esc(i.text)}" data-act="list-toggle" data-list="${esc(name)}" data-item="${esc(i.text)}" ${i.done ? "checked" : ""}>
      <span class="grow ${i.done ? "done" : ""}">${esc(i.text)}</span>
      <button class="mini" data-act="list-remove" data-list="${esc(name)}" data-item="${esc(i.text)}" title="Remove" aria-label="Remove ${esc(i.text)} from ${esc(name)}">✕</button></li>`).join("") + "</ul></li>";
  $("#aState").innerHTML =
    "<h3>Tasks</h3>" + li(s.tasks, taskLi) +
    "<h3 style='margin-top:14px'>Lists</h3>" + li(Object.entries(s.lists), listLi) +
    "<h3 style='margin-top:14px'>Waiting for your OK</h3>" + li(s.ledger, ledgerLi);
  if(s.today) renderToday(s.today);
}
$("#aGo").onclick = () => aanviRun($("#aCmd").value);
$("#aCmd").addEventListener("keydown", e => { if(e.key === "Enter") aanviRun(e.target.value); });
document.querySelectorAll("[data-cmd]").forEach(b => b.onclick = () => { $("#aCmd").value = b.dataset.cmd; aanviRun(b.dataset.cmd); });

/* voice: browser-native, free. Note: some browsers (Chrome) process
   speech recognition on the vendor's servers — the toggle is yours. */
const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
if(!SR) $("#voiceNote").textContent = "Speaking isn't available in this browser — typing works as always.";
/* Emotional voice: warm voice choice + feeling-based pace, pitch and
   pauses between sentences, so replies sound spoken, not read out. */
function warmVoice(lang){
  const voices = speechSynthesis.getVoices();
  const saved = localStorage.getItem("aanvi-voice");
  return voices.find(v => v.name === saved)
    || voices.find(v => v.lang && v.lang.startsWith(lang) &&
        /natural|neural|premium|enhanced|samantha|zira|aria|jenny|veena|lekha/i.test(v.name))
    || voices.find(v => v.lang && v.lang.startsWith(lang))
    || voices[0];
}
function speak(text, voice){
  if(!$("#aSpeak").checked || !("speechSynthesis" in window)) return;
  speechSynthesis.cancel();
  const lang = (window.__profile && window.__profile.language) || "en";
  const v = voice || {rate:.98, pitch:1.05, pause_ms:260};
  const sentences = String(text).slice(0, 900)
    .match(/[^.!?…]+[.!?…]*/g) || [String(text)];
  sentences.forEach((sentence, i) => {
    const u = new SpeechSynthesisUtterance(sentence.trim());
    u.lang = lang; u.rate = v.rate; u.pitch = v.pitch;
    const chosen = warmVoice(lang); if(chosen) u.voice = chosen;
    if(i) u.text = sentence.trim();
    speechSynthesis.speak(u);
    if(i < sentences.length - 1 && v.pause_ms > 300){
      const pause = new SpeechSynthesisUtterance("…");
      pause.rate = 0.5; pause.volume = 0.01;
      speechSynthesis.speak(pause);
    }
  });
}
$("#aMic").onclick = () => {
  if(!SR){ $("#voiceNote").textContent = "Speaking isn't available in this browser."; return; }
  const rec = new SR();
  rec.lang = (window.__profile && window.__profile.language) || "en";
  rec.interimResults = false;
  $("#aMic").textContent = "● Listening…";
  rec.onresult = e => { const text = e.results[0][0].transcript;
    $("#aCmd").value = text; aanviRun(text); };
  rec.onend = () => { $("#aMic").textContent = "🎙 Speak"; };
  rec.onerror = () => { $("#aMic").textContent = "🎙 Speak";
    $("#voiceNote").textContent = "I couldn't hear you — please allow microphone access."; };
  rec.start();
};
$("#aAsk").onclick = async () => { const out = $("#aOut"); try{
  show(out, "Thinking…");
  const r = await api("/api/llm", {action:"ask", text:$("#aCmd").value});
  show(out, esc(r.reply) + `<br><span class="muted small">${r.available
    ? "Answered with your smart helper" : "Answered from what Aanvi remembers"} · used ${r.memories_used} ${r.memories_used === 1 ? "memory" : "memories"}</span>`);
  speak(r.reply, r.voice);
}catch(e){ fail(out, e); } };


/* ---------- live voice conversation: talk, she acts ---------- */
const live = {on:false, rec:null, speaking:false, restart:null};
function setLive(state, text){
  const orb = $("#liveOrb");
  orb.className = "orb" + (state ? " " + state : "");
  if(text) $("#liveState").textContent = text;
  $("#liveStart").disabled = live.on;
  $("#liveStop").disabled = !live.on;
}
function addBubble(who, text, interim=false){
  const box = $("#transcript");
  let el = interim ? box.querySelector(".bubble.interim") : null;
  if(!el){ el = document.createElement("div"); box.appendChild(el); }
  el.className = "bubble " + who + (interim ? " interim" : "");
  el.innerHTML = "<small>" + (who === "you" ? "You" : "Aanvi") + "</small>" + esc(text);
  box.scrollTop = box.scrollHeight;
  return el;
}
function speakLive(text, voice){
  return new Promise(resolve => {
    if(!$("#liveSpeak").checked || !("speechSynthesis" in window)){
      resolve(); return;
    }
    live.speaking = true; setLive("speaking", "Aanvi is speaking…");
    const lang = (window.__profile && window.__profile.language) || "en";
    const v = voice || {rate:.98, pitch:1.05, pause_ms:260};
    const sentences = String(text).slice(0, 900).match(/[^.!?…]+[.!?…]*/g) || [String(text)];
    let left = sentences.length;
    const done = () => { if(--left <= 0){ live.speaking = false; resolve(); } };
    speechSynthesis.cancel();
    sentences.forEach(sentence => {
      const u = new SpeechSynthesisUtterance(sentence.trim());
      u.lang = lang; u.rate = v.rate; u.pitch = v.pitch;
      const chosen = warmVoice(lang); if(chosen) u.voice = chosen;
      u.onend = done; u.onerror = done;
      speechSynthesis.speak(u);
    });
    setTimeout(() => { if(live.speaking){ live.speaking = false; resolve(); } },
               4000 + String(text).length * 90);
  });
}
async function liveTurn(text){
  addBubble("you", text);
  setLive("thinking", "Aanvi is thinking — and doing it…");
  let reply = "Done.", voice = null;
  try{
    const r = await api("/api/aanvi", {text});
    if(r.state) renderState(r.state);
    reply = r.result.reply
      || (r.result.results || []).map(m => m.text).join(". ")
      || (r.result.stored ? "Saved. I'll remember that."
        : r.result.task ? "Done: " + r.result.task.text
        : r.result.today ? $("#greeting").textContent
        : "Done.");
    if(r.result.today) reply = r.result.today.greeting || reply;
    voice = r.result.voice;
    refreshToday().catch(() => {}); refreshPersona().catch(() => {});
  }catch(e){ reply = "I lost the connection for a moment — your words are kept safe and will sync."; }
  addBubble("aanvi", reply);
  await speakLive(reply, voice);
  if(live.on) startListening();
}
function startListening(){
  if(!live.on) return;
  if(!SR){ setLive("", "Live listening isn't available in this browser — typing below still works, and she can speak back."); return; }
  const rec = new SR(); live.rec = rec;
  rec.lang = (window.__profile && window.__profile.language) || "en";
  rec.interimResults = true; rec.continuous = false;
  setLive("listening", "Listening… speak naturally.");
  let finalText = "";
  rec.onresult = e => {
    let interim = "";
    for(const res of e.results){
      if(res.isFinal) finalText += res[0].transcript;
      else interim += res[0].transcript;
    }
    if(interim) addBubble("you", interim, true);
    if(finalText.trim()){
      const said = finalText.trim();
      const ghost = $("#transcript").querySelector(".bubble.interim");
      if(ghost) ghost.remove();
      if(/^(stop|end|bye|goodbye|that's all|thats all)\b/i.test(said)){
        addBubble("you", said); stopLive("Lovely talking with you. I'll keep everything safe here.");
        return;
      }
      liveTurn(said);
    }
  };
  rec.onerror = e => {
    if(!live.on) return;
    if(e.error === "not-allowed" || e.error === "service-not-allowed"){
      stopLive("I need microphone permission to listen — allow it, then tap Start talking.");
    } else if(e.error === "no-speech"){
      setLive("listening", "Still here… take your time.");
      live.restart = setTimeout(startListening, 350);
    }
  };
  rec.onend = () => {
    if(live.on && !live.speaking && !finalText.trim() &&
       $("#liveState").textContent.startsWith("Listening"))
      live.restart = setTimeout(startListening, 350);
  };
  try{ rec.start(); }catch(e){ live.restart = setTimeout(startListening, 600); }
}
async function stopLive(message){
  live.on = false; clearTimeout(live.restart);
  try{ live.rec && live.rec.stop(); }catch(e){}
  if(message){ addBubble("aanvi", message); await speakLive(message); }
  setLive("", message || "Tap Start talking, then just speak.");
}
$("#liveStart").onclick = () => {
  live.on = true;
  $("#aSpeak").checked = $("#liveSpeak").checked;
  setLive("listening", "Listening… speak naturally.");
  addBubble("aanvi", $("#greeting").textContent || "Hello, I'm listening.");
  startListening();
};
$("#liveStop").onclick = () => stopLive("Lovely talking with you. I'll keep everything safe here.");

/* ---------- GLANCE ---------- */
$("#body-glance").innerHTML = `
<div class="grid">
 <div class="card"><h3>Save a memory</h3>
  <label>What should Aanvi remember?</label><input id="gText" value="Passport renewal appointment on Friday at the Bürgeramt">
  <label>Where did it come from?</label><input id="gSource" value="chat">
  <label>Labels (optional)</label><input id="gTags" value="documents">
  <div class="row"><button class="primary" id="gCapture">Save</button>
  <label class="switch"><input type="checkbox" id="gPerm" checked><span class="track"></span> keep memories from here visible</label></div>
  <label>Shorten a long text</label>
  <textarea id="gLong">Berlin trains were delayed again on Monday morning. The platform was crowded and cold. Commuters checked their phones for updates. By nine the trains were running again and the platform emptied.</textarea>
  <div class="row"><button id="gSum">Shorten it</button><button id="gExport">Download my memories</button><button id="gContra">Check for conflicts</button><label class="switch" style="cursor:pointer"><input type="file" id="gImportFile" accept=".json,application/json" style="display:none"><span class="track"></span> bring memories in</label></div>
 </div>
 <div class="card"><h3>Find a memory <span>in your own words</span></h3>
  <div class="row" style="margin-top:0"><input id="gQuery" value="passport appointment"><button class="primary" id="gRecall">Find</button></div>
  <label>Found</label><div class="out" id="gOut"></div>
  <h3 style="margin-top:16px">Your memories <span>pin the important ones</span></h3>
  <div class="out" id="gList"></div></div>
</div>`;
const gOut = () => $("#gOut");
async function loadMemories(){
  try{
    const r = await api("/api/glance", {action:"list", limit:30});
    show($("#gList"), r.memories.length ? "<ul class='clean'>" + r.memories.map(m =>
      `<li class="taskrow"><span class="grow">${m.pinned ? "📌 " : ""}${esc(m.text)}
       <span class="muted small">· from ${esc(m.source)}</span></span>
       <button class="mini" data-act="mem-pin" data-id="${m.id}" data-pinned="${m.pinned ? 1 : 0}">${m.pinned ? "Unpin" : "Pin"}</button>
       <button class="mini" data-act="mem-delete" data-id="${m.id}" title="Forget this" aria-label="Forget memory ${esc(m.text)}">✕</button></li>`).join("") + "</ul>"
      : "No memories yet — save one, or try the sample data.");
  }catch(e){ fail($("#gList"), e); }
}
$("#gCapture").onclick = async () => { try{
  const r = await api("/api/glance", {action:"capture", text:$("#gText").value, source:$("#gSource").value, tags:$("#gTags").value});
  show(gOut(), r.stored ? `<span class="tag ok">saved</span> Aanvi will remember that.`
    : `<span class="tag warn">${r.duplicate ? "already saved" : "not saved"}</span>` +
      (r.reason === "permission_denied" ? " Memories from here are switched off." : ""));
  loadMemories();
}catch(e){ fail(gOut(), e); } };
$("#gPerm").onchange = async e => { try{
  await api("/api/glance", {action:"permission", source:$("#gSource").value, allowed:e.target.checked});
  show(gOut(), e.target.checked
    ? `Memories from <b>${esc($("#gSource").value)}</b> are visible again.`
    : `Memories from <b>${esc($("#gSource").value)}</b> are now hidden — Aanvi won't use or download them.`);
}catch(err){ fail(gOut(), err); } };
$("#gRecall").onclick = async () => { try{
  const r = await api("/api/glance", {action:"recall", query:$("#gQuery").value});
  show(gOut(), r.results.length ? "<ul class='clean'>" + r.results.map(m =>
    `<li>${esc(m.text)}<br><span class="muted small">from ${esc(m.source)}</span></li>`).join("") + "</ul>"
    : "Nothing found. Save a memory first, or try the sample data.");
}catch(e){ fail(gOut(), e); } };
$("#gSum").onclick = async () => { try{
  const r = await api("/api/glance", {action:"summarize", text:$("#gLong").value});
  show(gOut(), esc(r.summary));
}catch(e){ fail(gOut(), e); } };
$("#gExport").onclick = async () => { try{
  const r = await api("/api/glance", {action:"export"});
  const blob = new Blob([r.json], {type:"application/json"});
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob); a.download = "my-memories.json"; a.click();
  URL.revokeObjectURL(a.href);
  show(gOut(), "Downloaded. Keep the file somewhere safe — it's your memories.");
}catch(e){ fail(gOut(), e); } };
$("#gContra").onclick = async () => { try{
  const r = await api("/api/glance", {action:"contradictions"});
  show(gOut(), r.contradictions.length
    ? "Some memories may disagree with each other:<ul class='clean'>" +
      r.contradictions.map(c => "<li>Two memories about " + esc(c.shared.join(", ")) + " say opposite things.</li>").join("") + "</ul>"
    : "No conflicts — your memories agree with each other.");
}catch(e){ fail(gOut(), e); } };

$("#gImportFile").onchange = async e => { const f = e.target.files[0]; if(!f) return; try{
  const r = await api("/api/glance", {action:"import", json: await f.text()});
  show(gOut(), `<span class="tag ok">done</span> Brought in ${r.imported} new ` +
    `${r.imported === 1 ? "memory" : "memories"}. Anything already here was left as it was.`);
  loadMemories();
}catch(err){ fail(gOut(), err); } };

/* ---------- NEAR ---------- */
$("#body-near").innerHTML = `
<div class="grid">
 <div class="card"><h3>Share something</h3>
  <label>Person</label><input id="nPerson" value="Partner">
  <label>Kind</label><select id="nKind"><option>note</option><option>photo</option><option>plan</option><option>voice note</option></select>
  <label>Text</label><input id="nText" value="Sunset at Tempelhofer Feld, Saturday 19:40">
  <div class="row"><label class="switch"><input type="checkbox" id="nConsent"><span class="track"></span> they said yes to sharing</label></div>
  <div class="row"><button class="primary" id="nShare">Share</button></div>
  <p class="muted small">Try sharing before they say yes — Aanvi will refuse. That refusal protects both of you.</p></div>
 <div class="card"><h3>Shared together</h3><div class="out" id="nOut"></div></div>
</div>`;
async function nearTimeline(){
  const r = await api("/api/near", {action:"timeline"});
  show($("#nOut"), r.items.length ? "<ul class='clean'>" + r.items.map(i =>
    `<li class="taskrow"><span class="grow"><span class="tag info">${esc(i.kind)}</span> ${esc(i.text)} <span class="muted small">· with ${esc(i.person)}</span></span>
     <button class="mini" data-act="near-delete" data-id="${i.id}" title="Remove" aria-label="Remove shared note ${esc(i.text)}">✕</button></li>`).join("") + "</ul>"
    : "Nothing shared yet.");
}
$("#nConsent").onchange = async e => { await api("/api/near", {action:"consent", person:$("#nPerson").value, ok:e.target.checked}); };
$("#nShare").onclick = async () => { try{
  const r = await api("/api/near", {action:"share", person:$("#nPerson").value, kind:$("#nKind").value, text:$("#nText").value});
  if(!r.shared) show($("#nOut"), `<span class="tag bad">not shared</span> ${esc($("#nPerson").value)} needs to say yes first.`);
  else await nearTimeline();
}catch(e){ fail($("#nOut"), e); } };

/* ---------- FINTRACE ---------- */
$("#body-fintrace").innerHTML = `
<div class="grid">
 <div>
  <div class="card"><h3>Upload your statement <span>it never leaves this device</span></h3>
   <div class="drop" id="fDrop" role="button" tabindex="0" aria-label="Upload PDF or CSV ledger">
     <b>Drop your statement here</b><br>PDF or CSV · or click to choose a file
     <div class="file" id="fFileName"></div></div>
   <input type="file" id="fFile" accept=".pdf,.csv,application/pdf,text/csv" hidden>
   <label>Flag amounts over</label><input id="fThreshold" type="number" value="10000">
   <label>Total you expect</label><input id="fExpected" type="number" value="21751">
   <p class="muted small">Use the PDF your bank app downloads. A photo or scan of a
   paper statement can't be read yet — we'll tell you instead of guessing.</p></div>
  <div class="card" style="margin-top:16px"><h3>…or paste your entries <span>one per line: date, what, amount, who</span></h3>
   <textarea id="fCsv" style="min-height:130px">date,description,amount,entity
2026-12-26,Invoice to Acme,10000,Acme
2026-12-26,Invoice to Acme,10000,Acme
2026-12-28,Salary,3000,Employer
2026-12-29,Rent to landlord,-1200,Landlord
2026-12-30,Software subscription,-49,SaaS Co</textarea>
   <div class="row"><button class="primary" id="fGo">Check my entries</button></div></div>
 </div>
 <div class="card"><h3>What we found</h3><div class="out" id="fOut"></div></div>
</div>`;
function renderFintrace(r){
  const out = $("#fOut");
  const FLAG = {duplicate:"same entry twice", large_amount:"very large",
    round_amount:"suspiciously round", weekend:"weekend entry", bad_date:"date looks wrong"};
  const flags = f => f.map(x => `<span class="tag ${x === "duplicate" ? "bad" : "warn"}">${esc(FLAG[x] || x)}</span>`).join(" ");
  show(out,
    (r.filename ? `<p><b>${esc(r.filename)}</b></p>` : "") +
    `<p>${r.rows} entries checked · <b>${r.anomalies.length} to look at</b><br>` +
    `Total ${r.reconcile.total} · you expected ${r.reconcile.expected} ` +
    `<span class="tag ${r.reconcile.reconciled ? "ok" : "bad"}">${r.reconcile.reconciled ? "matches" : "difference of " + r.reconcile.difference}</span></p>` +
    (r.anomalies.length ? "<table><tr><th>Entry</th><th>Amount</th><th>Why we flagged it</th></tr>" +
      r.anomalies.map(a => `<tr><td>${esc(a.date)} · ${esc(a.description)}<br><span class="muted small">${esc(a.citation.replace(/^(PDF|CSV)\s+/i, ""))}</span></td><td>${a.amount}</td><td>${flags(a.flags)}</td></tr>`).join("") + "</table>"
      : "<p>Nothing looks odd. </p>") +
    (r.categories ? "<h3 style='margin-top:14px'>Where the money went</h3><table>" +
      Object.entries(r.categories).map(([k,v]) => `<tr><td>${esc(k)}</td><td>${v.total}</td><td class="muted">${v.count} ${v.count === 1 ? "entry" : "entries"}</td></tr>`).join("") + "</table>" : "") +
    "<h3 style='margin-top:14px'>Totals by person or company</h3><table>" +
    Object.entries(r.entities).map(([k,v]) => `<tr><td>${esc(k)}</td><td>${v.total}</td><td class="muted">${v.count} ${v.count === 1 ? "entry" : "entries"}</td></tr>`).join("") + "</table>" +
    "<details><summary>Extra check: do the numbers look natural?</summary>" +
    "<p>Real money amounts start with small digits more often than big ones. " +
    "Here is how often each first digit appears, next to what you'd expect:</p><p>" +
    Object.entries(r.benford).map(([d,v]) => d + ": " + v.observed + " (expected " + v.expected + ")").join(" · ") +
    "</p></details>" +
    '<div class="row"><button id="fSave">Save report</button></div>');
  window.__fintraceReport = r.report;
  const save = $("#fSave");
  if(save) save.onclick = () => {
    const blob = new Blob([window.__fintraceReport || ""], {type:"text/markdown"});
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob); a.download = "money-check-report.md"; a.click();
    URL.revokeObjectURL(a.href);
  };
}
$("#fGo").onclick = async () => { try{
  renderFintrace(await api("/api/fintrace", {csv:$("#fCsv").value,
    threshold:Number($("#fThreshold").value), expected:Number($("#fExpected").value)}));
}catch(e){ fail($("#fOut"), e); } };
async function fintraceUpload(file){
  if(!file) return;
  $("#fFileName").textContent = file.name;
  const out = $("#fOut");
  show(out, "Checking " + esc(file.name) + " …");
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
  <div class="row" style="margin-top:0"><input id="wText" aria-label="Words to translate" value="Bahnhof Ausgang Rechnung danke"><button class="primary" id="wGo">Translate</button></div>
  <p class="muted small">Words Aanvi doesn't know are skipped — never guessed.</p>
  <h3 style="margin-top:16px">Add your own word</h3>
  <div class="row"><input id="wWord" aria-label="Your word" placeholder="Heimweh"><input id="wMeaning" aria-label="What it means" placeholder="homesickness">
  <button id="wAdd">Save word</button></div>
  <p class="muted small">Your words are remembered and work everywhere, even after you close this.</p></div>
 <div class="card"><h3>Meanings</h3><div class="out" id="wOut"></div></div>
</div>`;
$("#wGo").onclick = async () => { try{
  const r = await api("/api/worldlens", {text:$("#wText").value});
  const entries = Object.entries(r.glossary);
  const yours = Object.entries(r.your_words || {});
  show($("#wOut"), (entries.length ? "<table>" + entries.map(([k,v]) => `<tr><td>${esc(k)}</td><td>${esc(v)}</td></tr>`).join("") + "</table>" : "Aanvi doesn't know those words yet — add your own on the left.")
    + (yours.length ? "<h3 style='margin-top:12px'>Your saved words</h3><table>" +
      yours.map(([k,v]) => `<tr><td>${esc(k)}</td><td>${esc(v)}</td></tr>`).join("") + "</table>" : ""));
}catch(e){ fail($("#wOut"), e); } };

$("#wAdd").onclick = async () => { try{
  const r = await api("/api/worldlens", {action:"add_word",
    word:$("#wWord").value, meaning:$("#wMeaning").value});
  show($("#wOut"), "Saved <b>" + esc(r.added) + "</b>. Try translating it now.");
  $("#wText").value = r.added; $("#wGo").click();
}catch(e){ fail($("#wOut"), e); } };

/* ---------- BUYWISE ---------- */
const offerRow = (name, price, shipping, rating, quantity=1) => `<tr>
  <td><input class="o-name" aria-label="Shop name" value="${name}"></td>
  <td><input class="o-price" aria-label="Price in euros" type="number" step="0.01" value="${price}"></td>
  <td><input class="o-ship" aria-label="Delivery in euros" type="number" step="0.01" value="${shipping}"></td>
  <td><input class="o-qty" aria-label="How many" type="number" step="1" min="1" value="${quantity}"></td>
  <td><input class="o-rating" aria-label="Rating" type="number" step="0.1" value="${rating}"></td>
  <td><button class="mini o-remove" aria-label="Remove this shop">✕</button></td></tr>`;
$("#body-buywise").innerHTML = `
<div class="grid">
 <div class="card"><h3>Offers</h3>
  <table id="bTable"><tr><th>Shop</th><th>Price €</th><th>Delivery €</th><th>How many</th><th>Rating</th><th></th></tr>
  ${offerRow("CheapSticker", 39.99, 12.99, 4.1)}${offerRow("HonestPrice", 47.50, 0, 4.8)}${offerRow("MiddleMart", 44.00, 4.99, 4.5)}</table>
  <div class="row"><button class="primary" id="bGo">Show true prices</button><button id="bAdd">Add another shop</button></div></div>
 <div class="card"><h3>Best first</h3><div class="out" id="bOut"></div></div>
</div>`;
$("#bGo").onclick = async () => { try{
  const offers = [...document.querySelectorAll("#body-buywise tbody tr, #body-buywise table tr")].slice(1).map(tr => ({
    name: tr.querySelector(".o-name").value,
    price: Number(tr.querySelector(".o-price").value),
    shipping: Number(tr.querySelector(".o-ship").value),
    quantity: Number(tr.querySelector(".o-qty").value) || 1,
    rating: Number(tr.querySelector(".o-rating").value)}));
  const r = await api("/api/buywise", {offers});
  show($("#bOut"), "<table><tr><th>#</th><th>Shop</th><th>You pay</th><th></th></tr>" +
    r.ranked.map((o,i) => `<tr><td>${i+1}</td><td>${esc(o.name)}</td><td><b>€${o.total.toFixed(2)}</b> <span class="muted small">(${o.price} + ${o.shipping} delivery${o.quantity > 1 ? " · €" + o.unit_price.toFixed(2) + " each" : ""})</span></td><td>${i === 0 ? '<span class="tag ok">best</span>' + (o.saves_vs_worst > 0 ? ` <span class="muted small">saves €${o.saves_vs_worst.toFixed(2)}</span>` : "") : ""}</td></tr>`).join("") + "</table>");
}catch(e){ fail($("#bOut"), e); } };

$("#bAdd").onclick = () => {
  $("#bTable").insertAdjacentHTML("beforeend", offerRow("New shop", 0, 0, 4.0));
};
document.addEventListener("click", e => {
  if(e.target.classList.contains("o-remove")) e.target.closest("tr").remove();
});

/* ---------- OVERLAY ---------- */
$("#body-overlay").innerHTML = `
<div class="grid">
 <div class="card"><h3>Card content</h3>
  <label>Title</label><input id="oTitle" value="Next train">
  <label>Lines (one per row)</label><textarea id="oLines">S9 to Spandau · platform 9
Departs 13:42 · on time
Passport appointment Friday</textarea>
  <div class="row"><button class="primary" id="oGo">Show card</button><button id="oCopy">Copy card text</button><button id="oFromToday">Use my day</button></div>
  <details><summary>Text version of the card</summary><div class="out" id="oText"></div></details></div>
 <div class="card"><h3>Your card</h3>
  <div class="glasses"><div class="overlay-card" id="oCard"></div></div></div>
</div>`;
async function overlayRender(){ try{
  const lines = $("#oLines").value.split("\n").filter(s => s.trim());
  const r = await api("/api/overlay", {title:$("#oTitle").value, lines});
  $("#oText").textContent = r.card;
  $("#oCard").innerHTML = "<h4>" + esc(r.title) + "</h4>" + r.lines.map(l => "<p>" + esc(l) + "</p>").join("");
}catch(e){ fail($("#oText"), e); } }
$("#oGo").onclick = overlayRender;
$("#oCopy").onclick = async () => {
  await overlayRender();
  try{ await navigator.clipboard.writeText($("#oText").textContent);
    $("#oCopy").textContent = "Copied ✓";
    setTimeout(() => $("#oCopy").textContent = "Copy card text", 1600);
  }catch(e){ $("#oCopy").textContent = "Copy not available here"; }
};

$("#oFromToday").onclick = async () => { try{
  const r = await api("/api/today", {});
  const t = r.today;
  const lines = [...t.overdue, ...t.due_today].map(x => x.text)
    .concat(t.approvals_waiting.map(x => "Waiting for your OK: " + x.action))
    .concat(t.pinned_memories.map(x => x.text));
  $("#oTitle").value = "Today";
  $("#oLines").value = (lines.length ? lines : ["Nothing due today"]).join("\n");
  overlayRender();
}catch(e){ fail($("#oText"), e); } };


/* ---------- APPS: connect your other apps, one tap ---------- */
$("#body-apps").innerHTML = `
<div class="card" style="margin-bottom:16px"><h3>Your apps</h3>
 <p class="muted small">Connect an app and Aanvi can read a little of it for
 you. Your keys stay on this device, are never shown back, and
 <b>Disconnect</b> deletes them here. Read-only, always — nothing is
 sent, posted, paid or deleted through a connection.</p>
 <div class="out" id="appsOut" role="status" aria-live="polite"></div></div>
<div class="grid" id="appsGrid"></div>`;
let APPS = [];
function appCard(a){
  const status = a.connected
    ? `<span class="tag ok">connected${a.account ? " · " + esc(a.account) : ""}</span>`
    : `<span class="tag">not connected</span>`;
  const main = a.connected
    ? `<div class="row"><button class="primary" data-app-try="${a.id}">${esc(a.try_label)}</button>
       <button data-app-disconnect="${a.id}">Disconnect</button></div>
       ${a.needs_text ? `<label>${esc(a.needs_text)}</label><input id="try-${a.id}" placeholder="${esc(a.needs_text)}">` : ""}
       <div class="out" id="out-${a.id}"></div>`
    : `<div class="row"><button class="primary" data-app-connect="${a.id}">Connect ${esc(a.name)}</button></div>
       <div class="wizard" id="wiz-${a.id}" hidden></div>`;
  return `<div class="card appcard">
    <div class="apphead"><span class="appicon" aria-hidden="true">${a.icon}</span>
     <h3>${esc(a.name)}</h3>${status}</div>
    <p class="muted small" style="margin:0">${esc(a.what)}</p>
    <p class="muted small" style="margin:0">${esc(a.free)} ${esc(a.limit)}</p>
    ${main}</div>`;
}
function wizardHtml(a){
  const redirect = location.origin + "/api/connectors/oauth/callback";
  const steps = "<ol>" + a.steps.map(s => "<li>" + esc(s) + "</li>").join("") + "</ol>";
  const openBtn = a.console
    ? `<div class="row"><a href="${esc(a.console)}" target="_blank" rel="noopener"><button type="button">Open ${esc(a.name)} setup page ↗</button></a></div>` : "";
  if(a.kind === "key"){
    const fields = a.fields.map(f =>
      `<label>${esc(f.label)}</label><input id="f-${a.id}-${f.name}" type="${f.secret ? "password" : "text"}"
        placeholder="${esc(f.placeholder || "")}" autocomplete="off">`).join("");
    return steps + openBtn + fields +
      `<div class="row"><button class="primary" data-app-key="${a.id}">Connect</button></div>
       <div class="out" id="wizout-${a.id}"></div>`;
  }
  const keyAlt = a.kind === "oauth_or_key"
    ? `<details><summary>Or paste an access key instead</summary>
       ${a.fields.map(f => `<label>${esc(f.label)}</label><input id="f-${a.id}-${f.name}" type="password" autocomplete="off">`).join("")}
       <div class="row"><button data-app-key="${a.id}">Connect with key</button></div></details>` : "";
  if(a.app_ready){
    return `<p>All set up. One tap and sign in with ${esc(a.name)}:</p>
      <div class="row"><button class="primary" data-app-signin="${a.id}">Sign in with ${esc(a.name)}</button></div>
      ${keyAlt}<div class="out" id="wizout-${a.id}"></div>`;
  }
  return steps + openBtn +
    `<label>Address to paste where it asks for a redirect address</label>
     <div class="row" style="margin-top:0"><input id="redir-${a.id}" readonly value="${esc(redirect)}">
     <button data-copy="redir-${a.id}">Copy</button></div>
     <label>First code it gives you</label>
     <input id="cid-${a.id}" autocomplete="off" placeholder="paste here">
     ${a.secret_required ? `<label>Second code it gives you</label>
     <input id="csec-${a.id}" type="password" autocomplete="off" placeholder="paste here">` : ""}
     <div class="row"><button class="primary" data-app-save="${a.id}">Save and sign in</button></div>
     <p class="muted small">You do this once. After that, Connect is one tap.
     The codes stay on this device.</p>
     ${keyAlt}<div class="out" id="wizout-${a.id}"></div>`;
}
async function refreshApps(){
  try{
    const r = await api("/api/connectors", {action:"status"});
    APPS = r.apps;
    $("#appsGrid").innerHTML = APPS.map(appCard).join("");
    wireApps();
  }catch(e){ fail($("#appsOut"), e); }
}
function wireApps(){
  document.querySelectorAll("[data-app-connect]").forEach(b => b.onclick = () => {
    const a = APPS.find(x => x.id === b.dataset.appConnect);
    const wiz = $("#wiz-" + a.id);
    wiz.hidden = !wiz.hidden;
    if(!wiz.hidden){ wiz.innerHTML = wizardHtml(a); wireWizard(a); }
  });
  document.querySelectorAll("[data-app-disconnect]").forEach(b => b.onclick = async () => {
    const a = APPS.find(x => x.id === b.dataset.appDisconnect);
    if(!confirm("Disconnect " + a.name + "? Your key is deleted from this device.")) return;
    await api("/api/connectors", {action:"disconnect", service:a.id});
    show($("#appsOut"), esc(a.name) + " disconnected. For a full cut, also remove Aanvi in " + esc(a.name) + "'s settings.");
    refreshApps();
  });
  document.querySelectorAll("[data-app-try]").forEach(b => b.onclick = async () => {
    const a = APPS.find(x => x.id === b.dataset.appTry);
    const out = $("#out-" + a.id);
    show(out, "Asking " + esc(a.name) + "…");
    try{
      const r = await api("/api/connectors", {action:"try", service:a.id,
        text: ($("#try-" + a.id) || {}).value || ""});
      show(out, "<ul class='clean'>" + r.lines.map(l => "<li>" + esc(l) + "</li>").join("") + "</ul>");
    }catch(e){ fail(out, e); }
  });
}
function wireWizard(a){
  const wiz = $("#wiz-" + a.id);
  wiz.querySelectorAll("[data-copy]").forEach(b => b.onclick = async () => {
    const el = document.getElementById(b.dataset.copy);
    el.select();
    try{ await navigator.clipboard.writeText(el.value); b.textContent = "Copied ✓"; }
    catch(e){ document.execCommand("copy"); b.textContent = "Copied ✓"; }
  });
  wiz.querySelectorAll("[data-app-key]").forEach(b => b.onclick = async () => {
    const fields = {};
    a.fields.forEach(f => fields[f.name] = ($("#f-" + a.id + "-" + f.name) || {}).value || "");
    const out = $("#wizout-" + a.id);
    show(out, "Connecting…");
    try{
      const r = await api("/api/connectors", {action:"connect_key", service:a.id, fields});
      show($("#appsOut"), `<span class="tag ok">connected</span> ${esc(a.name)}${r.account ? " · " + esc(r.account) : ""} — welcome in.`);
      refreshApps();
    }catch(e){ fail(out, e); }
  });
  wiz.querySelectorAll("[data-app-save]").forEach(b => b.onclick = async () => {
    const out = $("#wizout-" + a.id);
    try{
      await api("/api/connectors", {action:"save_app", service:a.id,
        client_id: $("#cid-" + a.id).value,
        client_secret: ($("#csec-" + a.id) || {}).value || ""});
      location.href = "/api/connectors/oauth/start?service=" + a.id;
    }catch(e){ fail(out, e); }
  });
  wiz.querySelectorAll("[data-app-signin]").forEach(b => b.onclick = () => {
    location.href = "/api/connectors/oauth/start?service=" + a.id;
  });
}

/* ---------- PROFILE: account, smarter answers, your data ---------- */
$("#body-profile").innerHTML = `
<div class="grid">
 <div class="card"><h3>Your profile <span>private, only on this device</span></h3>
  <label>Username</label><input id="pUser" autocomplete="username" placeholder="vaibhav">
  <label>Password (8+ characters)</label><input id="pPass" type="password" autocomplete="current-password">
  <label>Display name</label><input id="pName" placeholder="Vaibhav">
  <label>Your language</label>
  <select id="pLang"><option value="en">English</option><option value="te">Telugu</option>
  <option value="hi">Hindi</option><option value="ne">Nepali</option><option value="de">German</option></select>
  <div class="row"><button class="primary" id="pLogin">Log in</button>
  <button id="pRegister">Create profile</button><button id="pSave">Save changes</button><button id="pLogout">Log out</button></div>
  <label>Status</label><div class="out" id="pOut"></div></div>
 <div class="card"><h3>Smarter answers <span>optional and free</span></h3>
  <div class="out" id="llmOut"></div>
  <p class="muted small">With a free helper running on this device, <b>Ask smarter</b>
  gives fuller answers. Without it, Aanvi still answers from what she remembers.
  Either way, nothing leaves this device.</p>
  <details><summary>How to turn it on (for technical users)</summary>
  <p>Install Ollama from ollama.com, run <span class="mono">ollama pull llama3.2</span>,
  then use <b>Ask smarter</b> in AANVI. LM Studio works too:
  <span class="mono">AANVI_LLM_KIND=openai AANVI_LLM_URL=http://127.0.0.1:1234 python3 server.py</span>.</p></details>
  <h3 style="margin-top:16px">Take your data with you</h3>
  <div class="row"><button class="primary" id="sExport">Download my data</button>
  <label class="switch" style="cursor:pointer"><input type="file" id="sFile" accept=".json,application/json" style="display:none">
  <span class="track"></span> bring my data in</label></div>
  <p class="muted small">One file with everything — memories, tasks, lists and shared notes.
  Open it on another device to pick up where you left off. Bringing data in adds to
  what's already here; nothing is erased.</p>
  <div class="out" id="sOut"></div></div>
 <div class="card"><h3>How Aanvi knows you <span>yours to change or erase</span></h3>
  <div class="out" id="personaOut">Learning…</div>
  <label>Call you</label><input id="perName" placeholder="your name">
  <label>How she talks</label>
  <select id="perTone"><option value="warm">Warm</option><option value="playful">Playful</option>
  <option value="calm">Calm</option><option value="direct">Direct</option></select>
  <label>Answer length</label>
  <select id="perLength"><option value="short">Short</option><option value="normal">Normal</option>
  <option value="detailed">Detailed</option></select>
  <label>Mix in words from</label>
  <select id="perMix"><option value="">Just my language</option><option value="telugu">Telugu</option>
  <option value="hindi">Hindi</option><option value="nepali">Nepali</option><option value="german">German</option></select>
  <label>Her voice on this device</label><select id="voicePick"></select>
  <div class="row"><button class="primary" id="perSave">Save how she knows me</button>
  <button id="perForget">Forget what she learned</button></div>
  <p class="muted small">She also learns gently from what you tell her — “call me …”,
  “keep answers short”, “be playful”. Nothing sensitive is guessed, and this
  travels with your data file to your other devices.</p></div>
 <div class="card"><h3>Every device, even offline</h3>
  <p class="muted small">Install Aanvi like an app: browser menu → <b>Install</b> /
  <b>Add to Home Screen</b>. She opens full-screen on phone, tablet and computer.
  Offline, she keeps your words safe and syncs when you return.
  To reach the same Aanvi from every device while your computer sleeps, see
  <b>docs/OFFLINE-AND-DEVICES.md</b> and <b>docs/FREE-CLOUD.md</b> in the repo —
  free options, honest limits, no premium anything.</p></div>
</div>`;
async function refreshProfile(){
  try{
    const r = await api("/api/auth", {action:"me"});
    window.__profile = r.profile;
    document.documentElement.lang = (r.profile && r.profile.language) || "en";
    if(r.profile){ $("#pName").value = r.profile.display_name || "";
      $("#pLang").value = r.profile.language || "en"; }
    $("#profilePill").textContent = r.profile
      ? "👤 " + (r.profile.display_name || r.profile.username) : "guest";
    $("#llmPill").innerHTML = r.llm.available
      ? "<b>●</b> smart answers: on"
      : "smart answers: off (optional)";
    show($("#pOut"), r.profile
      ? `Welcome back, <b>${esc(r.profile.display_name || r.profile.username)}</b>. This is your private space.`
      : "You're visiting as a guest. Create a profile to keep your own private space.");
    show($("#llmOut"), r.llm.available
      ? `<span class="tag ok">on</span> Smarter answers are ready${r.llm.model_ready ? "" : " — one small download still needed (see below)"}.`
      : `<span class="tag warn">off</span> Aanvi still works — answers come from what she remembers.`);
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
    show($("#pOut"), `Welcome, <b>${esc(r.profile.display_name || r.profile.username)}</b>. This space is yours alone.`);
  }catch(e){ fail($("#pOut"), e); }
}
$("#pLogin").onclick = () => auth("login");
$("#pRegister").onclick = () => auth("register");
$("#pSave").onclick = async () => { try{
  const r = await api("/api/auth", {action:"update",
    display_name:$("#pName").value, language:$("#pLang").value});
  await refreshProfile();
  show($("#pOut"), "Saved. This page now speaks your language where it can.");
}catch(e){ fail($("#pOut"), e); } };
$("#pLogout").onclick = async () => { await api("/api/auth", {action:"logout"});
  await refreshProfile(); const s = await api("/api/state", {}); renderState(s.state); };
$("#sExport").onclick = async () => { try{
  const r = await api("/api/sync", {action:"export"});
  const blob = new Blob([JSON.stringify(r.bundle, null, 2)], {type:"application/json"});
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = "aanvi-sync-" + (r.bundle.profile.username || "guest") + ".json";
  a.click(); URL.revokeObjectURL(a.href);
  show($("#sOut"), `Downloaded — ${r.bundle.memories.length} memories and ${r.bundle.tasks.length} tasks. Open this file on any device to continue there.`);
}catch(e){ fail($("#sOut"), e); } };
$("#sFile").onchange = async e => { const f = e.target.files[0]; if(!f) return; try{
  const bundle = JSON.parse(await f.text());
  const r = await api("/api/sync", {action:"import", bundle});
  const added = Object.values(r.imported).reduce((a, b) => a + b, 0);
  show($("#sOut"), `<span class="tag ok">done</span> Added ${added} new ${added === 1 ? "item" : "items"}. Anything already here was left as it was.`);
  const s = await api("/api/state", {}); renderState(s.state);
}catch(err){ fail($("#sOut"), err); } };

/* ---------- persona: how Aanvi knows you ---------- */
async function refreshPersona(){
  try{
    const r = await api("/api/persona", {action:"get"});
    const p = r.persona;
    $("#perName").value = p.name || ""; $("#perTone").value = p.tone;
    $("#perLength").value = p.length; $("#perMix").value = p.language_mix || "";
    show($("#personaOut"),
      (p.name ? "She calls you <b>" + esc(p.name) + "</b>. " : "She doesn't know your name yet — tell her “call me …”. ") +
      "Tone: <b>" + esc(p.tone) + "</b> · answers: <b>" + esc(p.length) + "</b>" +
      (p.language_mix ? " · mixes in " + esc(p.language_mix) : "") + "<br>" +
      (p.interests.length ? "You often talk about: " + esc(p.interests.join(", ")) + ".<br>" : "") +
      "You've talked " + p.interactions + " time" + (p.interactions === 1 ? "" : "s") +
      (p.first_seen ? " since " + esc(p.first_seen) : "") + "." +
      (p.learned.length ? "<br>Learned: " + esc(p.learned.join("; ")) + "." : ""));
  }catch(e){ fail($("#personaOut"), e); }
}
$("#perSave").onclick = async () => { try{
  await api("/api/persona", {action:"set", name:$("#perName").value,
    tone:$("#perTone").value, length:$("#perLength").value,
    language_mix:$("#perMix").value});
  refreshPersona(); refreshToday();
}catch(e){ fail($("#personaOut"), e); } };
$("#perForget").onclick = async () => {
  if(!confirm("Forget name, tone and interests? Memories and tasks stay.")) return;
  await api("/api/persona", {action:"set", forget:true}); refreshPersona(); };
function loadVoices(){
  if(!("speechSynthesis" in window)) return;
  const pick = $("#voicePick"); if(!pick) return;
  const saved = localStorage.getItem("aanvi-voice");
  pick.innerHTML = speechSynthesis.getVoices().map(v =>
    `<option value="${esc(v.name)}" ${v.name === saved ? "selected" : ""}>${esc(v.name)} (${esc(v.lang)})</option>`).join("");
  pick.onchange = () => localStorage.setItem("aanvi-voice", pick.value);
}
if("speechSynthesis" in window){ loadVoices(); speechSynthesis.onvoiceschanged = loadVoices; }

/* ---------- accessibility wiring ---------- */
document.querySelectorAll(".out").forEach(el => {
  el.setAttribute("role", "status");
  el.setAttribute("aria-live", "polite");
});
document.querySelectorAll("label").forEach(label => {
  if(label.htmlFor || label.querySelector("input,select,textarea")) return;
  const field = label.nextElementSibling;
  if(field && /INPUT|SELECT|TEXTAREA/.test(field.tagName) && field.id)
    label.htmlFor = field.id;
});
function a11yToggle(id, className, key){
  const btn = $(id);
  const apply = on => { document.body.classList.toggle(className, on);
    btn.setAttribute("aria-pressed", on ? "true" : "false"); };
  apply(localStorage.getItem(key) === "1");
  btn.onclick = () => { const on = !document.body.classList.contains(className);
    localStorage.setItem(key, on ? "1" : "0"); apply(on); };
}
a11yToggle("#a11yText", "large-text", "aanvi-large-text");
a11yToggle("#a11yContrast", "high-contrast", "aanvi-high-contrast");

/* ---------- demo + boot ---------- */
async function loadDemo(){
  const r = await api("/api/demo", {});
  renderState(r.state);
  loadMemories().catch(() => {});
  await nearTimeline().catch(() => {});
  return r;
}
$("#demoBtn").onclick = async () => { await loadDemo(); aanviRun("recall train platform"); };
(async () => {
  const start = (location.hash || "#today").slice(1).split("?")[0];
  select(MODULES.some(m => m.id === start) ? start : "today");
  refreshApps().then(() => {
    const q = new URLSearchParams((location.hash.split("?")[1] || ""));
    if(q.get("connected")){
      const a = APPS.find(x => x.id === q.get("connected"));
      show($("#appsOut"), `<span class="tag ok">connected</span> ${esc(a ? a.name : q.get("connected"))} is in. Tap “${esc(a ? a.try_label : "try")}” on its card.`);
    } else if(q.get("error")){
      show($("#appsOut"), '<span class="err">' + esc(q.get("error")) + "</span>");
    }
  }).catch(() => {});
  overlayRender();
  refreshProfile(); refreshPersona(); netStatus(); flushOfflineQueue();
  if("serviceWorker" in navigator)
    navigator.serviceWorker.register("/sw.js").catch(() => {});
  const askParam = new URLSearchParams(location.search).get("ask");
  if(askParam){
    select("aanvi"); $("#aCmd").value = askParam;
    const s = await api("/api/state", {}).catch(() => null);
    if(s) renderState(s.state);
    aanviRun(askParam);
  } else if(new URLSearchParams(location.search).has("demo")){
    await loadDemo();
    aanviRun("recall train platform");
    $("#fGo").click(); $("#bGo").click(); $("#wGo").click(); $("#gRecall").click();
  } else {
    const r = await api("/api/state", {}).catch(() => null);
    if(r) renderState(r.state);
    loadMemories().catch(() => {});
    nearTimeline().catch(() => {});
  }
})();
</script>
</body>
</html>
"""


MANIFEST_JSON = """{
  "name": "Aanvi — your personal assistant",
  "short_name": "Aanvi",
  "description": "Your assistant, your memory, and a second pair of eyes on your money. Free and private.",
  "start_url": "/",
  "scope": "/",
  "display": "standalone",
  "background_color": "#0b0e14",
  "theme_color": "#121724",
  "icons": [{"src": "/icon.svg", "sizes": "any", "type": "image/svg+xml",
             "purpose": "any"}]
}
"""

ICON_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">
<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
<stop offset="0" stop-color="#6ea8fe"/><stop offset="1" stop-color="#9d7bff"/>
</linearGradient></defs>
<rect width="512" height="512" rx="110" fill="url(#g)"/>
<text x="256" y="350" font-family="sans-serif" font-size="300"
 font-weight="800" fill="#fff" text-anchor="middle">A</text></svg>
"""

# Offline shell: the page itself is cached so Aanvi opens with no
# network; API calls are never cached (your data stays live/local),
# and commands typed offline are queued by the page and synced later.
SERVICE_WORKER_JS = """
const CACHE = "aanvi-shell-v1";
self.addEventListener("install", e => {
  e.waitUntil(caches.open(CACHE).then(c =>
    c.addAll(["/", "/manifest.webmanifest", "/icon.svg"])));
  self.skipWaiting();
});
self.addEventListener("activate", e => {
  e.waitUntil(caches.keys().then(keys => Promise.all(
    keys.filter(k => k !== CACHE).map(k => caches.delete(k)))));
  self.clients.claim();
});
self.addEventListener("fetch", e => {
  const url = new URL(e.request.url);
  if (e.request.method !== "GET" || url.pathname.startsWith("/api/"))
    return;  // live data only, never cached
  e.respondWith(
    fetch(e.request).then(r => {
      const copy = r.clone();
      caches.open(CACHE).then(c => c.put(e.request, copy));
      return r;
    }).catch(() => caches.match(e.request).then(
      hit => hit || caches.match("/"))));
});
"""
