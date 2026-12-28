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
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>AANVI: AI Portfolio</title>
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
 .hero{padding:16px 18px}.hero h2{font-size:22px}.orb{width:72px;height:72px}
 nav{flex-wrap:nowrap;overflow-x:auto;padding-bottom:8px}nav button{flex:none}}
.appcard{display:flex;flex-direction:column;gap:6px}
.apphead{display:flex;align-items:center;gap:10px}
.appicon{font-size:26px;line-height:1}
.apphead h3{margin:0;flex:1}
.wizard{border-top:1px solid var(--line,#2a3040);margin-top:8px;padding-top:10px}
.wizard ol{margin:8px 0;padding-left:20px}
.wizard li{margin:6px 0}
@media(prefers-reduced-motion:reduce){.orb{animation:none!important}}
/* talk first home + browser */
.talk-hero{display:flex;gap:20px;align-items:center;flex-wrap:wrap}
.talk-hero .orb{width:92px;height:92px}
.big-talk{font-size:19px;padding:16px 28px;border-radius:999px;font-weight:800}
/* talk strip on every module: same voice, right where you are */
.module-talk{margin-bottom:16px;padding:14px 18px}
.module-talk .row{margin-top:0;align-items:center}
.module-talk input{flex:1;min-width:180px}
.module-talk .talk-out{margin-top:10px}
.module-talk .talk-out:empty{display:none}
.module-talk .heard{opacity:.75;font-style:italic;margin:0 0 6px}
.watch-frame{width:100%;aspect-ratio:16/9;border:1px solid var(--line);border-radius:18px;background:#000}
#wControls[hidden],#wCheckRow[hidden]{display:none}
.watch-clock{font-size:28px;font-weight:800;font-variant-numeric:tabular-nums}
/* NEAR cinema: fullscreen means only the screen. Everything else
   goes black and blank; controls fade away until touched. */
.watch-stage{position:relative;background:#000;border-radius:18px;overflow:hidden}
.watch-stage[hidden]{display:none}
.watch-stage .watch-frame{border:0;border-radius:0;display:block}
.watch-overlay{display:flex;gap:8px;flex-wrap:wrap;align-items:center;
 justify-content:center;padding:10px;background:#000}
.watch-overlay button{background:rgba(20,24,38,.88);color:#fff;
 border:1px solid rgba(255,255,255,.28)}
#wExitFs{display:none}
.watch-cinema-info{color:#fff;text-align:center;padding:28px 20px}
.watch-cinema-info .watch-clock{font-size:min(18vw,96px);display:block}
body.cinema-open{overflow:hidden}
.watch-stage.cinema,.watch-stage:fullscreen{position:fixed;inset:0;
 z-index:200;border-radius:0;background:#000;display:flex;
 align-items:center;justify-content:center;width:100%;height:100%}
.watch-stage.cinema #wPlayerWrap,.watch-stage:fullscreen #wPlayerWrap{
 width:100%;height:100%;display:flex;align-items:center;justify-content:center}
.watch-stage.cinema .watch-frame,.watch-stage:fullscreen .watch-frame{
 width:min(100vw,177.78vh);height:min(100vh,56.25vw);aspect-ratio:auto}
.watch-stage.cinema .watch-overlay,.watch-stage:fullscreen .watch-overlay{
 position:absolute;left:0;right:0;bottom:0;padding:16px;
 background:linear-gradient(transparent,rgba(0,0,0,.85));
 opacity:0;pointer-events:none;transition:opacity .25s ease}
.watch-stage.cinema.show-controls .watch-overlay,
.watch-stage:fullscreen.show-controls .watch-overlay{
 opacity:1;pointer-events:auto}
.watch-stage.cinema #wExitFs,.watch-stage:fullscreen #wExitFs{display:inline-block}
.watch-stage.cinema #wPlayerWrap:empty,.watch-stage:fullscreen #wPlayerWrap:empty{display:none}
.watch-stage.cinema .watch-cinema-info,.watch-stage:fullscreen .watch-cinema-info{margin:auto}
.watch-stage.cinema #wFullscreen,.watch-stage:fullscreen #wFullscreen{display:none}
/* floating partner camera over the film */
.cam-float{position:absolute;top:12px;right:12px;z-index:6;
 width:min(44%,260px);aspect-ratio:4/3;background:#0b0f1e;
 border:1px solid rgba(255,255,255,.35);border-radius:16px;
 overflow:hidden;box-shadow:0 14px 40px rgba(0,0,0,.55);
 touch-action:none;cursor:grab}
.cam-float[hidden]{display:none}
.cam-float video{width:100%;height:100%;object-fit:cover;display:block}
.cam-self{position:absolute;left:8px;top:8px;width:30%;aspect-ratio:4/3;
 border-radius:10px;overflow:hidden;border:1px solid rgba(255,255,255,.4)}
.cam-self video{transform:scaleX(-1)}
.cam-wait{position:absolute;inset:0;display:flex;align-items:center;
 justify-content:center;text-align:center;color:#dbe4ff;padding:12px;
 font-size:13px;background:radial-gradient(circle at 50% 35%,#24304f,#0b0f1e)}
.cam-wait[hidden]{display:none}
.cam-bar{position:absolute;right:8px;bottom:8px;display:flex;gap:6px}
.cam-bar button{min-height:34px;padding:3px 9px;border-radius:999px;
 background:rgba(10,14,28,.78);color:#fff;white-space:nowrap;
 border:1px solid rgba(255,255,255,.35);font-size:12px}
.browser-frame{width:100%;height:62vh;min-height:380px;border:1px solid var(--line);
 border-radius:18px;background:#fff}
.browser-bar{display:flex;gap:8px;flex-wrap:wrap;align-items:center}
.browser-bar input{flex:1;min-width:200px}
.brief-lines li{margin:5px 0}
.install-steps{margin:8px 0;padding-left:20px}
.install-steps li{margin:5px 0}
/* what can you do: capability cards */
.history-card{margin-top:16px}
.history-list{list-style:none;margin:0;padding:0}
.history-list li{display:flex;gap:8px;align-items:baseline;padding:6px 0;border-bottom:1px solid var(--line)}
.history-list li:last-child{border-bottom:none}
.history-list .grow{flex:1}
.via{font-size:11px;padding:1px 8px;border-radius:999px;border:1px solid var(--line);color:var(--muted);white-space:nowrap}
.via.aanvi{color:var(--accent);border-color:var(--accent)}
.caps-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:14px;margin-top:14px}
.cap-card{background:linear-gradient(165deg,rgba(28,36,60,.82),rgba(16,21,38,.78));
 border:1px solid var(--line);border-radius:var(--radius);padding:18px}
.cap-card h4{margin:0 0 2px;font-size:16px;letter-spacing:.6px}
.cap-card .tagline{color:var(--accent);font-size:12.5px;margin:0 0 8px}
.cap-card ul{margin:8px 0;padding-left:18px}
.cap-card li{margin:4px 0}
.cap-card .limit{color:var(--muted);font-size:12.5px}
/* first open onboarding: profile before homepage.
   A scene, not a stock login box: Aanvi at the centre, her fourteen
   ways of helping orbiting her, and your profile form beside her. */
.onboarding{position:fixed;inset:0;z-index:60;display:grid;place-items:center;
 padding:18px;overflow:auto;
 background:radial-gradient(820px 520px at 88% -12%,rgba(255,180,84,.30),transparent 62%),
 radial-gradient(720px 520px at -12% 112%,rgba(255,122,147,.24),transparent 62%),
 radial-gradient(560px 420px at 45% 118%,rgba(87,217,197,.13),transparent 62%),
 rgba(13,10,18,.96);backdrop-filter:blur(18px)}
.onboarding[hidden]{display:none}
.onboard-card{width:min(940px,100%);border-radius:32px;overflow:hidden;
 display:grid;grid-template-columns:1fr 1.08fr;
 background:linear-gradient(165deg,rgba(46,32,52,.97),rgba(20,14,28,.98));
 border:1px solid rgba(255,205,150,.26);
 box-shadow:0 40px 110px rgba(0,0,0,.62),inset 0 1px 0 rgba(255,230,200,.14)}
.onboard-scene{position:relative;min-height:560px;overflow:hidden;
 display:grid;place-items:center;padding:34px 26px;
 background:radial-gradient(340px 340px at 50% 46%,rgba(255,180,84,.34),transparent 68%),
 radial-gradient(460px 300px at 12% 0%,rgba(255,122,147,.22),transparent 65%),
 radial-gradient(420px 300px at 100% 100%,rgba(87,217,197,.16),transparent 65%),
 linear-gradient(200deg,#2b1b33,#170f20 70%)}
.onboard-scene::before{content:"";position:absolute;inset:0;opacity:.55;
 background-image:radial-gradient(rgba(255,226,180,.20) 1px,transparent 1.6px);
 background-size:24px 24px}
.orbit-ring{position:absolute;left:50%;top:46%;border-radius:50%;
 border:1.5px dashed rgba(255,205,150,.34);transform:translate(-50%,-50%)}
.orbit-ring.r1{width:252px;height:252px}
.orbit-ring.r2{width:372px;height:372px;border-color:rgba(255,160,175,.22)}
.onboard-scene .orb{width:128px;height:128px;position:relative;z-index:2;
 background:radial-gradient(circle at 32% 26%,#fff8ec 0,#ffe3b3 14%,#ffb454 42%,#ff7a93 76%,#8c3a5b 100%);
 box-shadow:0 24px 64px rgba(255,150,90,.45),inset 0 -16px 34px rgba(90,20,40,.40),inset 0 12px 28px rgba(255,255,255,.55)}
.onboard-scene .orb::after{border-color:rgba(255,205,150,.45)}
.orbit-chip{position:absolute;z-index:2;display:flex;align-items:center;gap:7px;
 padding:7px 13px;border-radius:999px;font-size:12px;font-weight:700;letter-spacing:1.1px;
 color:#ffe9cf;background:rgba(24,15,32,.66);border:1px solid rgba(255,205,150,.34);
 backdrop-filter:blur(8px);animation:orbitFloat 5.5s ease-in-out infinite}
.orbit-chip i{width:7px;height:7px;border-radius:50%;background:var(--chip,#ffb454);flex:none}
@keyframes orbitFloat{0%,100%{transform:translateY(0)}50%{transform:translateY(-7px)}}
.oc-today{left:20%;top:7%;--chip:#ffd98a}
.oc-aanvi{left:36%;top:3%;--chip:#ff7a93;animation-delay:.9s}
.oc-browser{left:59%;top:7%;--chip:#57d9c5;animation-delay:1.6s}
.oc-glance{right:8%;top:18%;--chip:#57d9c5;animation-delay:.7s}
.oc-grow{left:8%;top:18%;--chip:#ffd98a;animation-delay:2s}
.oc-profile{right:3%;top:34%;--chip:#c9a7ff;animation-delay:1.1s}
.oc-near{left:3%;top:34%;--chip:#ff7a93;animation-delay:1.3s}
.oc-fintrace{right:3%;top:51%;--chip:#ffb454;animation-delay:.4s}
.oc-worldlens{left:2%;top:51%;--chip:#8ad6ff;animation-delay:1.9s}
.oc-overlay{right:8%;top:67%;--chip:#ffd98a;animation-delay:.2s}
.oc-buywise{left:8%;top:67%;--chip:#ffd98a;animation-delay:2.2s}
.oc-apps{left:60%;top:77%;--chip:#57d9c5;animation-delay:1.4s}
.oc-study{left:21%;top:77%;--chip:#c9a7ff;animation-delay:1.8s}
.oc-learn{left:39%;top:81%;--chip:#8ad6ff;animation-delay:1s}
.scene-line{position:absolute;left:26px;right:26px;bottom:24px;z-index:2;margin:0;
 text-align:center;color:#f3ddc4;font-size:15px;line-height:1.5}
.scene-line b{color:#fff3df}
.onboard-form{padding:32px 34px 26px}
.onboard-card h2{margin:0;font-size:34px;line-height:1.12;
 font-family:"Iowan Old Style","Palatino Linotype",Palatino,Georgia,serif;
 font-weight:600;letter-spacing:.2px;color:#fff6e8}
.onboard-card .lede{color:var(--muted);margin:10px 0 6px;font-size:15.5px}
.onboard-promises{list-style:none;margin:16px 0 4px;padding:0;display:grid;gap:8px}
.onboard-promises li{display:flex;gap:10px;align-items:baseline;color:#e8d9e6;font-size:14px}
.onboard-promises li::before{content:"✦";color:#ffb454;font-size:12px}
.onboard-card .primary{width:100%;padding:15px;font-size:16.5px;margin-top:18px;border-radius:999px}
.onboard-alt{width:100%;margin-top:10px;padding:12px;border-radius:999px}
.onboard-guest{width:100%;margin-top:8px;background:transparent;border-color:transparent;color:var(--muted)}
.onboard-guest:hover{color:var(--text)}
.onboard-note{color:var(--muted);font-size:12.5px;margin:12px 0 0;text-align:center}
.onboard-out{margin-top:12px}
.onboard-out:empty{display:none}
@media(max-width:780px){.onboarding{place-items:start center}
 .onboard-card{grid-template-columns:1fr}
 .onboard-scene{min-height:238px;padding:20px}
 .onboard-scene .orb{width:84px;height:84px;margin-bottom:34px}
 .orbit-ring.r1{width:176px;height:176px}.orbit-ring.r2{width:262px;height:262px}
 .orbit-chip{font-size:10.5px;padding:5px 10px}
 .scene-line{bottom:14px;font-size:13.5px}
 .onboard-form{padding:24px 22px 20px}
 .onboard-card h2{font-size:27px}}

/* ---------- Aanvi signature layer: dawn, not stock ----------
   Warm marigold and rose on plum ink, serif display type, a whisper
   of grain. High-contrast mode keeps its own palette untouched. */
:root{--bg:#0d0a12;--panel:rgba(38,26,46,.72);--panel2:rgba(52,36,62,.85);
 --line:rgba(255,205,150,.17);--text:#fdf4e7;--muted:#c4aec2;
 --accent:#ffb454;--accent2:#ff7a93;--gold:#ffd98a;--ok:#57d9c5}
body:not(.high-contrast){background:
 radial-gradient(900px 540px at 88% -8%,rgba(255,180,84,.24),transparent 60%),
 radial-gradient(760px 500px at -12% 24%,rgba(255,122,147,.17),transparent 60%),
 radial-gradient(680px 440px at 55% 118%,rgba(87,217,197,.10),transparent 60%),
 var(--bg);background-attachment:fixed}
body:not(.high-contrast)::before{content:"";position:fixed;inset:0;z-index:0;
 pointer-events:none;opacity:.5;
 background-image:radial-gradient(rgba(255,226,180,.07) 1px,transparent 1.6px);
 background-size:24px 24px}
header,nav,main,footer{position:relative;z-index:1}
::selection{background:rgba(255,180,84,.45)}
.logo{background:linear-gradient(140deg,#ffd98a,#ffb454 45%,#ff7a93);
 color:#38160c;font-family:"Iowan Old Style",Palatino,Georgia,serif;
 box-shadow:0 12px 36px rgba(255,150,90,.42),inset 0 1px 0 rgba(255,255,255,.65)}
header h1{font-family:"Iowan Old Style","Palatino Linotype",Palatino,Georgia,serif;
 font-weight:600;font-size:27px;letter-spacing:.2px;
 background:linear-gradient(90deg,#fff6e8,#ffd98a 58%,#ffb3c2);
 -webkit-background-clip:text;background-clip:text;color:transparent}
.hero{background:linear-gradient(135deg,rgba(255,180,84,.20),rgba(255,122,147,.13) 55%,rgba(87,217,197,.08))}
.hero h2,.card h3{font-family:"Iowan Old Style","Palatino Linotype",Palatino,Georgia,serif;font-weight:600}
.hero h2{font-size:33px;letter-spacing:.2px}
.card{background:linear-gradient(165deg,rgba(52,36,62,.82),rgba(26,17,36,.80));
 box-shadow:0 20px 50px rgba(0,0,0,.34),inset 0 1px 0 rgba(255,226,180,.12)}
.cap-card{background:linear-gradient(165deg,rgba(52,36,62,.82),rgba(26,17,36,.80))}
button.primary,nav button.active{
 background:linear-gradient(135deg,#ffd98a,#ffb454 48%,#ff7a93);color:#38160c;
 box-shadow:0 12px 30px rgba(255,150,90,.36),inset 0 1px 0 rgba(255,255,255,.55)}
nav button.active .dot{background:#38160c}
.bubble.you{background:linear-gradient(135deg,#ffd98a,#ffb454 48%,#ff7a93);color:#38160c}
.bubble.aanvi{background:rgba(52,36,62,.92)}
.orb{background:radial-gradient(circle at 32% 26%,#fff8ec 0,#ffe3b3 14%,#ffb454 42%,#ff7a93 76%,#8c3a5b 100%);
 box-shadow:0 18px 52px rgba(255,150,90,.42),inset 0 -14px 30px rgba(90,20,40,.38),inset 0 10px 24px rgba(255,255,255,.5)}
.orb::after{border-color:rgba(255,205,150,.4)}
input:focus,textarea:focus,select:focus{box-shadow:0 0 0 4px rgba(255,180,84,.20)}
.tag.info{background:rgba(255,180,84,.16);color:var(--accent)}
.via.aanvi{color:var(--accent);border-color:var(--accent)}


/* Short copy, purpose built for phone and web. */
html{-webkit-text-size-adjust:100%}
body{overflow-x:hidden}
header,nav,main,footer{width:min(1280px,100%)}
main,footer{margin-inline:auto}
.grid>* ,.card,.cap-card,.hero{min-width:0}
.hero p,.card p,.cap-card p{max-width:62ch}
.row>*{min-width:0}
.row input,.row select,.row textarea{flex:1 1 180px}
button{max-width:100%;white-space:normal}
table{display:block;max-width:100%;overflow-x:auto;-webkit-overflow-scrolling:touch}
pre,iframe,img,video{max-width:100%}
.caps-grid{grid-template-columns:repeat(auto-fit,minmax(min(300px,100%),1fr))}
.module-talk input{flex:1 1 220px}
.onboarding{height:100dvh;padding:max(18px,env(safe-area-inset-top)) max(18px,env(safe-area-inset-right)) max(18px,env(safe-area-inset-bottom)) max(18px,env(safe-area-inset-left))}
.onboard-card{max-height:100%}
.onboard-form{min-width:0}
@media(min-width:1024px){
 .grid{grid-template-columns:repeat(2,minmax(0,1fr))}
 .hero{padding:26px 30px}
 .onboard-form{overflow:auto}
}
@media(max-width:820px){
 header{gap:10px;padding-top:18px}
 header .pill{order:3}
 nav{scrollbar-width:none;scroll-snap-type:x proximity}
 nav::-webkit-scrollbar{display:none}
 nav button{scroll-snap-align:start}
 main{padding-bottom:28px}
 .grid{gap:12px}
 .card{padding:17px}
 .hero{padding:18px}
 .hero h2{font-size:24px}
 .talk-hero{gap:14px}
 .talk-hero .orb{width:68px;height:68px}
 .big-talk{width:100%;padding:15px 18px}
 .module-talk{padding:13px}
 .module-talk .row{display:grid;grid-template-columns:1fr auto}
 .module-talk [data-talk]{grid-column:1/-1;width:100%}
 .browser-frame{height:58dvh;min-height:320px}
 .bubble{max-width:92%}
 .onboarding{place-items:start center;padding:10px}
 .onboard-card{border-radius:24px;max-height:calc(100dvh - 20px);overflow-y:auto;-webkit-overflow-scrolling:touch}
 .onboard-scene{min-height:196px;padding:16px}
 .onboard-scene .orb{width:72px;height:72px;margin-bottom:30px}
 .orbit-ring.r1{width:150px;height:150px}
 .orbit-ring.r2{width:224px;height:224px}
 .scene-line{left:16px;right:16px;bottom:12px}
 .onboard-form{padding:21px 19px 18px}
 .onboard-promises{gap:6px;margin-top:12px}
}
@media(max-width:420px){
 header,nav,main,footer{padding-left:13px;padding-right:13px}
 .logo{width:44px;height:44px}
 header h1{font-size:23px}
 .card{padding:15px;border-radius:17px}
 .row{gap:7px}
 .row button{flex:1 1 auto}
 .module-talk .row{grid-template-columns:1fr}
 .module-talk [data-talk-ask]{width:100%}
 .orbit-chip{font-size:9.5px;padding:4px 8px;letter-spacing:.8px}
 .oc-near{left:2%}.oc-fintrace{right:2%}
 .oc-study{left:5%}.oc-learn{right:5%}
}
/* Onboarding on a phone: all fourteen modules, none hidden.
   The orbit becomes a readable chip cloud under her orb. */
@media(max-width:820px){
 .onboard-scene{display:flex;flex-wrap:wrap;justify-content:center;
  align-content:flex-start;gap:7px;min-height:0;padding:18px 14px 16px}
 .onboard-scene .orb{flex:0 0 64px;width:64px;height:64px;
  margin:0 calc(50% - 32px) 8px}
 .orbit-ring{display:none}
 .orbit-chip{position:static;display:flex;animation:none;
  font-size:10.5px;padding:6px 9px;letter-spacing:.7px}
 .scene-line{position:static;flex:1 1 100%;margin-top:9px;font-size:13px}
}
@media(max-width:420px){
 .onboard-scene{gap:6px;padding:15px 10px 14px}
 .orbit-chip{font-size:10px;padding:5px 8px;letter-spacing:.6px}
 .scene-line{font-size:12.5px}
}

@media (max-width:820px){
 header{gap:8px;padding:12px 2px 8px}
 header .spacer{display:none}
 header>div:nth-child(2){flex:1 1 calc(100% - 62px);min-width:0}
 header .pill{font-size:11px;padding:5px 8px}
 header button{padding:7px 10px;flex:1 1 auto}
 #llmPill,#netPill{display:none}
 .scene-line{font-size:15px;bottom:10px}
 .talk-hero{flex-wrap:nowrap;gap:12px;align-items:flex-start}
 .talk-hero .orb{width:58px;height:58px;flex:0 0 58px}
 .talk-hero .greeting{min-width:0}
}
@media (max-width:420px){
 header>div:nth-child(2) h1{font-size:21px}
 header>div:nth-child(2) p{font-size:12px}
 .talk-hero .row button{padding:9px 11px}
}
</style>
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<!-- First open: make it yours before the homepage. Returning profiles and
     people who explicitly chose guest skip straight in (checked below). -->
<section class="onboarding" id="onboarding" role="dialog" aria-modal="true"
 aria-labelledby="onboardTitle">
 <div class="onboard-card">
  <div class="onboard-scene" aria-hidden="true">
   <div class="orbit-ring r2"></div><div class="orbit-ring r1"></div>
   <div class="orb"></div>
   <span class="orbit-chip oc-today"><i></i>TODAY</span>
   <span class="orbit-chip oc-aanvi"><i></i>AANVI</span>
   <span class="orbit-chip oc-browser"><i></i>BROWSER</span>
   <span class="orbit-chip oc-glance"><i></i>GLANCE</span>
   <span class="orbit-chip oc-near"><i></i>NEAR</span>
   <span class="orbit-chip oc-fintrace"><i></i>FINTRACE</span>
   <span class="orbit-chip oc-worldlens"><i></i>WORLDLENS</span>
   <span class="orbit-chip oc-buywise"><i></i>BUYWISE</span>
   <span class="orbit-chip oc-overlay"><i></i>OVERLAY</span>
   <span class="orbit-chip oc-apps"><i></i>APPS</span>
   <span class="orbit-chip oc-learn"><i></i>LEARN</span>
   <span class="orbit-chip oc-study"><i></i>STUDY</span>
   <span class="orbit-chip oc-grow"><i></i>GROW</span>
   <span class="orbit-chip oc-profile"><i></i>PROFILE</span>
   <p class="scene-line">14 ways to help <b>you.</b></p>
  </div>
  <div class="onboard-form">
   <h2 id="onboardTitle">Hi, I'm Aanvi.</h2>
   <p class="lede" id="onboardLede">Before we start, make this space yours. It stays private.</p>
   <ul class="onboard-promises">
    <li>Your space stays yours</li>
    <li>She learns how you like things</li>
    <li>Talk or type anywhere</li>
   </ul>
  <div id="onboardCreateFields">
   <label for="oName">What should Aanvi call you?</label>
   <input id="oName" autocomplete="name" placeholder="Your name">
  </div>
  <label for="oUser">Username</label>
  <input id="oUser" autocomplete="username" autocapitalize="none" autocorrect="off" spellcheck="false" placeholder="username">
  <label class="switch"><input type="checkbox" id="oRemember" checked><span class="track"></span> Remember my username on this device</label>
  <label class="switch"><input type="checkbox" id="oAutoBackup" checked><span class="track"></span> Automatic backup</label>
  <p class="muted small">Selected for you. It saves itself, no button needed.</p>
  <p class="muted small">Only the username is remembered. Never your password. Signed in 90 days.</p>
  <label for="oPass">Password (8+ characters)</label>
  <input id="oPass" type="password" autocomplete="new-password">
  <div id="onboardPrefs">
   <label for="oLang">Your language</label>
   <select id="oLang"><option value="en">English</option><option value="te">Telugu</option>
   <option value="hi">Hindi</option><option value="ne">Nepali</option><option value="de">German</option></select>
   <label for="oTone">How should she talk to you?</label>
   <select id="oTone"><option value="warm">Warm</option><option value="playful">Playful</option>
   <option value="calm">Calm</option><option value="direct">Direct</option></select>
  </div>
  <button class="primary" id="oSubmit">Create my profile</button>
  <button class="onboard-alt" id="oToggle">I already have a profile: log in</button>
  <button class="onboard-guest" id="oGuest">Continue as guest</button>
  <p class="onboard-note">Guest space is shared. A profile keeps yours separate.</p>
  <div class="out onboard-out" id="oOut" role="status" aria-live="polite"></div>
  </div>
 </div>
</section>
<script>
/* No flash for returning users: a saved profile/guest choice (or the demo
   preview) goes straight to the homepage; first open stays here. */
try{
  if(localStorage.getItem("aanvi-onboarding") ||
     new URLSearchParams(location.search).has("demo"))
    document.getElementById("onboarding").hidden = true;
}catch(e){}
</script>
<header>
  <div class="logo">A</div>
  <div>
    <h1>AANVI · AI Portfolio</h1>
    <p>Your assistant and memory.</p>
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
<footer>Private on this device. Important actions wait for your OK.<details><summary>How it works</summary><p>Simple rules, memory search and money checks. Smarter answers are optional. Voice uses your browser. Glasses are a future plan.</p></details></footer>

<script>
const MODULES = [
 {id:"today", name:"TODAY", tag:"your day at a glance",
  blurb:"Your day, reminders and brief."},
 {id:"aanvi", name:"AANVI", tag:"your assistant",
  blurb:"Ask in plain words. She acts for you."},
 {id:"browser", name:"BROWSER", tag:"the web, inside Aanvi",
  blurb:"Browse here. She can watch pages for you."},
 {id:"glance", name:"GLANCE", tag:"your memory",
  blurb:"Save what matters. Find it later."},
 {id:"near", name:"NEAR", tag:"share with someone close",
  blurb:"Dates, films and games together."},
 {id:"fintrace", name:"FINTRACE", tag:"check your money",
  blurb:"Check statements and bills due."},
 {id:"worldlens", name:"WORLDLENS", tag:"understand foreign words",
  blurb:"Plain meanings for foreign words."},
 {id:"buywise", name:"BUYWISE", tag:"compare true prices",
  blurb:"Find the best delivered price."},
 {id:"overlay", name:"OVERLAY", tag:"simple cards, at a glance",
  blurb:"One clear card. Only what matters."},
 {id:"apps", name:"APPS", tag:"connect your other apps",
  blurb:"Connect apps. She reads only."},
 {id:"learn", name:"LEARN", tag:"any language, talk and learn",
  blurb:"Learn by talking, basic to expert."},
 {id:"study", name:"STUDY", tag:"student · research · professor",
  blurb:"Plans, quizzes and latest sources."},
 {id:"grow", name:"GROW", tag:"she grows with you",
  blurb:"Ask for a feature. Approve it first."},
 {id:"profile", name:"PROFILE", tag:"your account",
  blurb:"Your space, brain and data."},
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
      return {result:{reply:"You're offline: I've kept that safe and I'll do it the moment we're back.", chat:true, emotion:"calm"},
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
    : "offline: Aanvi keeps your words safe";
}
window.addEventListener("online", () => { netStatus(); flushOfflineQueue(); });
window.addEventListener("offline", netStatus);
function show(el, html){ el.innerHTML = html; }
const FRIENDLY = [
 [/scanned|text layer|no readable/i, "This looks like a scanned paper statement, so we can't read it yet. Try the PDF your bank app downloads."],
 [/not a PDF/i, "That file isn't a PDF. Please choose a PDF or CSV file."],
 [/CSV/i, "We couldn't read that file. Please check it's a CSV list of payments."],
 [/sync bundle/i, "That isn't a data file from Aanvi. Please choose the file you downloaded here."],
 [/username: 3-32/i, "Use 3 to 32 letters or numbers."],
 [/log in first/i, "Please log in first."],
 [/expected|unknown .* action|HTTP/i, "Something went wrong. Please try again."],
];
function fail(el, e){
  const hit = FRIENDLY.find(([re]) => re.test(e.message || ""));
  el.innerHTML = '<span class="err">' + esc(hit ? hit[1] : e.message) + "</span>";
}

/* ---------- tabs / toggles ---------- */
/* Every one of the 14 modules has the talking feature, right on its
   own screen: tap Talk, speak, she does it here and speaks back.
   The example under each button is a phrase that really routes to
   that module (covered by tests/test_module_talk.py). */
const TALK_HINTS = {
  today:"daily brief",
  aanvi:"what can you do?",
  browser:"search web for Berlin trains",
  glance:"recall passport",
  near:"daily prompt",
  fintrace:"check amounts 10, 10, 5000",
  worldlens:"translate Bahnhof Ausgang",
  buywise:"compare prices: Shop A 100 + 5 shipping, Shop B 90 + 20 shipping",
  overlay:"show overlay",
  apps:"which apps are connected",
  learn:"teach me German",
  study:"I am done studying",
  grow:"I wish you could track water glasses",
  profile:"my profile",
};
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
  s.innerHTML = `<div class="hero"><h2>${m.name} <span class="muted" style="font-size:15px">· ${m.tag}</span></h2><p>${m.blurb}</p></div>
  <div class="card module-talk" data-talk-module="${m.id}">
   <div class="row"><button class="primary" data-talk="${m.id}"
     aria-label="Talk in ${m.name}">🎙 Talk in ${m.name}</button>
    <input data-talk-input="${m.id}" aria-label="Or type to ${m.name}"
     placeholder="Type here. Try: ${esc(TALK_HINTS[m.id] || "")}">
    <button data-talk-ask="${m.id}">Ask</button></div>
   <p class="muted small" style="margin:8px 0 0">Tap Talk or type. Listening only starts when you tap.</p>
   <div class="out talk-out" id="talk-out-${m.id}" aria-live="polite"></div>
  </div><div id="body-${m.id}"></div>
  <div class="card history-card"><h3>🕘 ${m.name} history <span>asked or done here</span></h3>
  <div class="out" id="history-${m.id}"><p class="muted">Nothing yet.</p></div>
  <div class="row"><button class="mini" data-history-clear="${m.id}">Clear ${m.name} history</button></div></div>`;
  panels.appendChild(s);
});
function renderHistory(byModule){
  if(!byModule) return;
  MODULES.forEach(m => {
    const el = $("#history-" + m.id); if(!el) return;
    const items = byModule[m.id] || [];
    el.innerHTML = items.length
      ? "<ul class='history-list'>" + items.map(h =>
          `<li><span class="grow">${esc(h.summary)}</span>` +
          `<span class="via ${esc(h.via)}">${h.via === "aanvi" ? "via Aanvi" : esc(h.via)}</span>` +
          `<span class="muted small">${esc(String(h.when || "").replace("T", " "))}</span></li>`).join("") + "</ul>"
      : "<p class='muted'>Nothing yet.</p>";
  });
}
async function loadHistory(){
  try{ renderHistory((await api("/api/history", {})).by_module); }
  catch(e){ /* offline: history loads when she is back */ }
}
document.addEventListener("click", async e => {
  const b = e.target.closest("[data-history-clear]"); if(!b) return;
  if(!confirm("Clear this module's history?")) return;
  try{
    await api("/api/history", {action:"clear", module:b.dataset.historyClear});
    loadHistory();
  }catch(err){ alert(err.message); }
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
  if(typeof loadHistory === "function") loadHistory();
  /* PROFILE must never show stale guest state after login: entering
     it re-checks the session and reloads Her brain and backup. */
  if(id === "profile" && typeof refreshProfile === "function")
    refreshProfile().catch(() => {});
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
<div class="card" style="margin-bottom:16px"><div class="talk-hero">
 <div class="orb" id="homeOrb" aria-hidden="true"></div>
 <div style="flex:1;min-width:240px"><h3 id="greeting" style="font-size:21px">Hello.</h3>
 <p class="muted small" id="greetingSub">Tap Talk. She helps while you speak.</p>
 <div class="row"><button class="primary big-talk" id="homeTalk">🎙 Talk to Aanvi</button>
 <button id="homeBrief">☀ Daily brief</button>
 <button id="homeBrowser">🌐 Browser</button>
 <button id="homeCaps">✨ What can you do?</button>
 <button id="installBtn" hidden>📲 Install Aanvi on this phone</button></div>
 <p class="muted small" id="installNote"></p></div></div></div>
<div class="grid" style="margin-bottom:16px">
 <div class="card"><h3>☀ Daily brief <span>your whole day, in plain words</span></h3>
  <div class="out" id="briefOut"></div>
  <div class="row"><button class="primary" id="briefGo">Read my brief</button>
  <button id="briefSpeak">🔊 Say it aloud</button></div></div>
 <div class="card"><h3>⏰ Reminders <span>she nudges you here</span></h3>
  <div class="out" id="remOut"></div>
  <div class="row"><input id="remText" aria-label="Reminder" placeholder="call mum">
  <input type="datetime-local" id="remWhen" aria-label="When" style="max-width:220px">
  <button class="primary" id="remAdd">Remind me</button></div>
  <div class="row"><button id="notifyBtn">🔔 Allow phone notifications</button>
  <span class="muted small">Or just say: “remind me to call mum tomorrow at 5pm”.</span></div></div>
</div>
<div class="card" style="margin-bottom:16px"><h3>💸 Due payments <span>from Gmail, or told to Aanvi</span></h3>
 <div class="out" id="payOut"></div>
 <div class="out" id="payHandoff" aria-live="polite"></div>
 <div class="row"><button class="primary" id="payGmail">✉ Scan Gmail for bills</button>
 <button id="payPasteToggle">Paste a bill</button>
 <span class="muted small">Approve prepares details. She never links your bank.</span></div>
 <div id="payPaste" hidden>
  <label>Paste the bill or email text</label>
  <textarea id="payText" placeholder="Invoice from City Power: 84.20 due 30 Dec"></textarea>
  <div class="row"><button class="primary" id="payImport">Add to dashboard</button></div>
  <label>…or add it yourself</label>
  <div class="row"><input id="payPayee" aria-label="Payee" placeholder="Who is it to?">
  <input id="payAmount" aria-label="Amount" type="number" step="0.01" min="0" placeholder="84.20" style="max-width:130px">
  <input id="payDue" aria-label="Due date" type="date" style="max-width:180px">
  <input id="payRef" aria-label="Reference" placeholder="Reference (optional)">
  <button id="payAdd">Add</button></div>
  <p class="muted small">Or just tell Aanvi: “I owe City Power €84.20 due tomorrow”.</p></div>
</div>
<div class="grid">
 <div class="card"><h3>Add something</h3>
  <div class="row" style="margin-top:0"><input id="tAdd" aria-label="New task" placeholder="book dentist tomorrow">
  <button class="primary" id="tAddGo">Add task</button></div>
  <details><summary>More options: pick a date</summary>
   <div class="row"><input type="date" id="tDue" aria-label="Due date">
   <select id="tPriority" aria-label="Importance">
     <option value="normal">Normal</option><option value="high">Important</option>
     <option value="low">Low</option></select></div></details>
  <div class="chips">${["remind me to call mum tomorrow","add task pay rent today","add Milk to Groceries","today"].map(c=>`<button class="chip" data-today-cmd="${esc(c)}">${esc(c)}</button>`).join("")}</div>
  <label>Find anything: memories, tasks, lists <span class="muted">(press / anywhere)</span></label>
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
    "<p class='muted'>Nothing yet: add a task, or try the sample data.</p>";
}
async function refreshToday(){
  const r = await api("/api/today", {});
  renderToday(r.today); renderState(r.state);
}
function renderReminders(items){
  const el = $("#remOut"); if(!el) return;
  el.innerHTML = items && items.length ? "<ul class='clean'>" + items.map(r =>
    `<li class="taskrow"><span class="grow">${r.due_now ? "🔔 " : "⏰ "}${esc(r.text)}
     <span class="muted small">${esc(r.when.replace("T"," "))}${r.due_now ? " · now" : ""}</span></span>
     <button class="mini" data-rem-snooze="${r.id}">Snooze 10m</button>
     <button class="mini" data-rem-done="${r.id}">Done</button></li>`).join("") + "</ul>"
    : "No reminders yet: add one, or talk to Aanvi.";
  document.querySelectorAll("[data-rem-snooze]").forEach(b => b.onclick = async () => {
    renderState((await api("/api/reminders", {action:"snooze", id:Number(b.dataset.remSnooze), minutes:10})).state); });
  document.querySelectorAll("[data-rem-done]").forEach(b => b.onclick = async () => {
    renderState((await api("/api/reminders", {action:"done", id:Number(b.dataset.remDone)})).state); });
}
/* ---------- due payments: approve = bank handoff, never a payment --- */
const payMoney = e => ({EUR:"€",USD:"$",INR:"₹",GBP:"£"}[e.currency] || (e.currency + " "))
  + Number(e.amount).toFixed(2);
function renderPayments(summary){
  const el = $("#payOut"); if(!el || !summary) return;
  const items = summary.payments || [];
  const today = new Date().toISOString().slice(0,10);
  const totals = Object.entries(summary.totals || {})
    .map(([cur,total]) => payMoney({currency:cur, amount:total})).join(" + ");
  el.innerHTML = items.length
    ? (totals ? `<p><b>${esc(totals)} due</b> <span class="muted small">approve one and Aanvi prepares your bank handoff: nothing is paid here</span></p>` : "")
      + "<ul class='clean'>" + items.map(e => {
        const overdue = e.due && e.due < today && e.status === "due";
        const src = e.source === "gmail" ? "✉ from Gmail"
          : e.source === "manual" ? "added by you" : "you told Aanvi";
        return `<li class="taskrow"><span class="grow"><b>${esc(e.payee)}</b> · ${esc(payMoney(e))}
          ${e.due ? `<span class="tag ${overdue ? "bad" : "info"}">${overdue ? "overdue · " : "due "}${esc(e.due)}</span>` : '<span class="tag warn">no date yet</span>'}
          ${e.reference ? `<span class="muted small">ref ${esc(e.reference)}</span>` : ""}
          <br><span class="muted small">${esc(src)}${e.source_detail ? " · " + esc(e.source_detail) : ""}${e.iban_last4 ? " · IBAN ends …" + esc(e.iban_last4) : ""}</span></span>
          ${e.status === "due"
            ? `<button class="mini primary" data-pay-approve="${e.id}">Approve → bank handoff</button>
               <button class="mini" data-pay-dismiss="${e.id}">Dismiss</button>`
            : `<span class="tag ok">handoff ready</span>
               <button class="mini primary" data-pay-paid="${e.id}">Mark paid</button>
               <button class="mini" data-pay-approve="${e.id}">Show handoff</button>`}
          </li>`; }).join("") + "</ul>"
    : "<p class='muted'>No payments due. Scan Gmail for bills, paste one, or tell Aanvi: “I owe City Power €84.20 due tomorrow”.</p>";
  el.querySelectorAll("[data-pay-approve]").forEach(b => b.onclick = async () => {
    try{
      const r = await api("/api/payments", {action:"approve", id:Number(b.dataset.payApprove)});
      renderState(r.state);
      $("#payHandoff").innerHTML =
        `<div class="card" style="margin:10px 0"><h3>🏦 Bank handoff <span>nothing paid yet</span></h3>
         <pre style="white-space:pre-wrap">${esc(r.handoff)}</pre>
         <div class="row"><button id="payCopy">Copy handoff</button>
         <button class="primary" data-pay-paid="${r.payment.id}">I paid in my bank: mark paid</button></div></div>`;
      $("#payCopy").onclick = () => navigator.clipboard.writeText(r.handoff);
      bindPayPaid($("#payHandoff"));
    }catch(e){ fail($("#payHandoff"), e); }
  });
  el.querySelectorAll("[data-pay-dismiss]").forEach(b => b.onclick = async () => {
    renderState((await api("/api/payments", {action:"dismiss", id:Number(b.dataset.payDismiss)})).state); });
  bindPayPaid(el);
}
function bindPayPaid(root){
  root.querySelectorAll("[data-pay-paid]").forEach(b => b.onclick = async () => {
    const r = await api("/api/payments", {action:"mark_paid", id:Number(b.dataset.payPaid)});
    $("#payHandoff").innerHTML = "<p>✅ Marked paid. You paid in your bank: Aanvi only kept the record.</p>";
    renderState(r.state);
  });
}
$("#payGmail").onclick = async () => {
  const btn = $("#payGmail"); btn.disabled = true; btn.textContent = "Scanning Gmail…";
  try{
    const r = await api("/api/payments", {action:"gmail_scan"});
    renderState(r.state);
    $("#payHandoff").innerHTML = `<p>✉ Scanned ${r.scanned} bill like email(s): ${r.added.length} new due payment(s) added${r.skipped ? ", " + r.skipped + " already known" : ""}. Check each against its invoice before approving.</p>`;
  }catch(e){ fail($("#payHandoff"), e); }
  btn.disabled = false; btn.textContent = "✉ Scan Gmail for bills";
};
$("#payPasteToggle").onclick = () => { $("#payPaste").hidden = !$("#payPaste").hidden; };
$("#payImport").onclick = async () => {
  try{
    const r = await api("/api/payments", {action:"import_text", text:$("#payText").value});
    $("#payText").value = ""; renderState(r.state);
  }catch(e){ fail($("#payHandoff"), e); }
};
$("#payAdd").onclick = async () => {
  try{
    const r = await api("/api/payments", {action:"add", payee:$("#payPayee").value,
      amount:Number($("#payAmount").value), due:$("#payDue").value || undefined,
      reference:$("#payRef").value});
    renderState(r.state);
  }catch(e){ fail($("#payHandoff"), e); }
};
let lastBrief = "";
async function loadBrief(speakIt){
  try{
    const r = await api("/api/brief", {});
    lastBrief = r.brief.text;
    $("#briefOut").innerHTML = "<ul class='clean brief-lines'>" +
      r.brief.lines.map(l => "<li>" + esc(l) + "</li>").join("") + "</ul>";
    if(r.state) renderState(r.state);
    if(speakIt){
      const was = $("#aSpeak").checked; $("#aSpeak").checked = true;
      speak(lastBrief); $("#aSpeak").checked = was;
    }
  }catch(e){ fail($("#briefOut"), e); }
}
$("#briefGo").onclick = () => loadBrief(false);
$("#briefSpeak").onclick = () => loadBrief(true);
$("#homeBrief").onclick = () => loadBrief(true);
$("#homeBrowser").onclick = () => select("browser");
$("#homeCaps").onclick = () => { select("aanvi"); aanviRun("what can you do?"); };
$("#homeTalk").onclick = () => { const mic = requestMicrophone(); select("aanvi"); startLiveWithMic(mic); };
$("#remAdd").onclick = async () => {
  if(!$("#remText").value.trim()) return;
  const r = await api("/api/reminders", {action:"add", text:$("#remText").value,
    remind_at: $("#remWhen").value || undefined});
  $("#remText").value = ""; renderState(r.state);
};
/* due-reminder nudges while the app is open (phone truth: a closed
   app cannot wake itself: see docs/HOME-SCREEN-AND-BROWSER.md) */
const notifiedReminders = new Set();
function checkReminderNudges(items){
  (items || []).filter(r => r.due_now).forEach(r => {
    const key = r.id + "@" + r.when;
    if(notifiedReminders.has(key)) return;
    notifiedReminders.add(key);
    if("Notification" in window && Notification.permission === "granted")
      new Notification("Aanvi reminder", {body: r.text});
  });
}
$("#notifyBtn").onclick = async () => {
  if(!("Notification" in window)){
    $("#notifyBtn").textContent = "Notifications not available in this browser";
    return;
  }
  const permission = await Notification.requestPermission();
  $("#notifyBtn").textContent = permission === "granted"
    ? "🔔 Notifications on (while Aanvi is open)"
    : "Notifications off: reminders still show here";
};
setInterval(() => { if(!document.hidden) refreshToday().catch(() => {}); }, 60000);
/* one click install where the platform allows it */
let installPrompt = null;
window.addEventListener("beforeinstallprompt", e => {
  e.preventDefault(); installPrompt = e;
  $("#installBtn").hidden = false;
  $("#installNote").textContent = "One tap installs Aanvi like an app.";
});
$("#installBtn").onclick = async () => {
  if(!installPrompt) return;
  installPrompt.prompt();
  const choice = await installPrompt.userChoice;
  if(choice.outcome === "accepted"){
    $("#installBtn").hidden = true;
    $("#installNote").textContent = "Installed. Tap her icon and talk.";
  }
  installPrompt = null;
};
(function installNote(){
  const standalone = matchMedia("(display-mode: standalone)").matches
    || navigator.standalone;
  const note = $("#installNote"); if(!note) return;
  if(standalone) note.textContent = "You are in the installed app. Tap Talk and speak.";
  else if(/iphone|ipad/i.test(navigator.userAgent))
    note.innerHTML = "iPhone: tap <b>Share</b> → <b>Add to Home Screen</b>. Apple allows no one tap install button: that is the whole install, no code.";
  else if(location.protocol !== "https:" && !/^(localhost|127\.)/.test(location.hostname))
    note.innerHTML = "Install needs <b>HTTPS</b>. Use the verified SnapDeploy link once added.";
  else note.textContent = "Browser menu → Install app puts Aanvi on your home screen. No terminal, no code.";
})();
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
    if((r.ledger||[]).length) parts.push("<b>Waiting for your OK</b><ul class='clean'>" + r.ledger.map(e => "<li>" + esc(e.action) + ": " + esc(e.status) + "</li>").join("") + "</ul>");
    if(Object.keys(r.glossary||{}).length) parts.push("<b>Your words</b><ul class='clean'>" + Object.entries(r.glossary).map(([k,v]) => "<li>" + esc(k) + ": " + esc(v) + "</li>").join("") + "</ul>");
    if((r.payments||[]).length) parts.push("<b>Due payments</b><ul class='clean'>" + r.payments.map(e => "<li>" + esc(e.payee) + " · " + esc(payMoney(e)) + ": " + esc(e.status) + "</li>").join("") + "</ul>");
    if((r.checks||[]).length) parts.push("<b>Background checks</b><ul class='clean'>" + r.checks.map(c => "<li>" + esc(c.url) + "</li>").join("") + "</ul>");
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
<div class="card" style="margin-bottom:16px"><h3>Talk with Aanvi <span>talk and get things done</span></h3>
 <div class="live-wrap">
  <div class="orb" id="liveOrb" aria-hidden="true"></div>
  <div style="flex:1;min-width:240px">
   <p class="live-state" id="liveState">Tap Start talking, then just speak.</p>
   <p class="muted small" id="liveHint">Try: “What is on today?” Say “stop” to finish.</p>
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
  <div class="row"><label class="switch"><input type="checkbox" id="aSpeak" checked><span class="track"></span> read replies aloud</label>
  <span class="muted small" id="voiceNote"></span></div>
  <div class="chips">${["what can you do?","remember Berlin train platform nine","recall train platform","remind me to book dentist tomorrow","today","add Oat Milk to Groceries","request pay rent 500","translate Bahnhof Ausgang Rechnung","negotiate: today only, trust me, revised price","teach me Spanish","compare prices: Shop A 100 + 5 shipping, Shop B 90 + 20 shipping","check amounts 10, 10, 5000","share with Partner: sunset on Saturday","show my mail","history in near"].map(c=>`<button class="chip" data-cmd="${esc(c)}">${esc(c)}</button>`).join("")}</div>
  <label>Answer</label><div class="out" id="aOut"></div>
  <details><summary>Everything you can ask</summary>
  <ul class="clean">
   <li><b>remember …</b>: save a memory</li>
   <li><b>recall …</b>: find a memory</li>
   <li><b>remind me to … tomorrow</b>: task with a date</li>
   <li><b>add task … today / friday / 2027-02-03</b>, add <b>urgent</b> for important</li>
   <li><b>done 3</b> · <b>delete task 3</b> · <b>tasks</b></li>
   <li><b>add Milk to Groceries</b> · <b>lists</b></li>
   <li><b>request pay rent 500</b>: waits for your OK, then <b>approve 1</b> or <b>reject 1</b></li>
   <li><b>translate Bahnhof Ausgang</b></li>
   <li><b>today</b>: your day · <b>daily brief</b>: say it aloud</li>
   <li><b>remind me to … tomorrow at 5pm</b> · <b>reminders</b> · <b>snooze 3</b></li>
   <li><b>open youtube.com</b> · <b>search web for …</b>: browser tab</li>
   <li><b>watch example.com every 60 minutes for tickets</b>: background check, read only</li>
   <li><b>search …</b>: find anything of yours</li>
   <li>Checking a price someone quoted? Add <b>negotiate</b> and paste their words.</li>
   <li><b>Every module:</b> just ask here.</li>
  </ul></details></div>
 <div class="card"><h3>Your day <span>waiting for your OK</span></h3><div id="aState" class="out"></div></div>
</div>
<div class="card" style="margin-top:16px"><h3>✨ What Aanvi can do <span>tap an example to try it</span></h3>
 <p class="muted small" id="capsIntro">Ask: “What can you do?”</p>
 <div class="caps-grid" id="capsGrid" aria-live="polite"></div></div>`;
function renderCaps(found){
  if(!found) return;
  $("#capsIntro").textContent = found.intro;
  $("#capsGrid").innerHTML = found.modules.map(m => `
   <article class="cap-card"><h4>${esc(m.name)}</h4>
    <p class="tagline">${esc(m.tag)}</p><p>${esc(m.summary)}</p>
    <ul>${m.can.map(c => "<li>" + esc(c) + "</li>").join("")}</ul>
    <div class="chips">${m.examples.map(e =>
      `<button class="chip" data-cap-try="${esc(e)}" data-cap-tab="${esc(m.id)}">Try: ${esc(e)}</button>`).join("")}</div>
    ${m.limits.map(l => `<p class="limit">Honest limit: ${esc(l)}</p>`).join("")}
    <div class="row"><button class="mini" data-cap-open="${esc(m.id)}">Open ${esc(m.name)}</button></div>
   </article>`).join("") +
   ((found.skills || []).length ? `<article class="cap-card"><h4>YOUR SKILLS</h4>
    <p class="tagline">installed by you in GROW</p><ul>${
      found.skills.map(sk => "<li>" + esc(sk.title) + ": say “" +
        esc(sk.trigger) + " …”</li>").join("")}</ul></article>` : "");
  document.querySelectorAll("[data-cap-open]").forEach(b =>
    b.onclick = () => select(b.dataset.capOpen));
  document.querySelectorAll("[data-cap-try]").forEach(b =>
    b.onclick = () => { $("#aCmd").value = b.dataset.capTry;
      aanviRun(b.dataset.capTry); });
}
async function loadCaps(){
  try{ renderCaps((await api("/api/capabilities", {})).capabilities); }
  catch(e){ /* offline: cards load when she is back */ }
}
async function aanviRun(text){
  const out = $("#aOut");
  try{
    const r = await api("/api/aanvi", {text});
    show(out, humanResult(r.result));
    if(r.result.browser) openBrowser(r.result.browser.url);
    if(r.state) renderState(r.state);
    loadHistory();
    netStatus();
    if(typeof speak === "function") speak(
      r.result.spoken || r.result.reply || (r.result.results || []).map(m => m.text).join(". ")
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
  if(r.capabilities){ renderCaps(r.capabilities);
    return "<b>" + esc(r.capabilities.title) + "</b><br>" +
      r.capabilities.modules.map(m =>
        "<b>" + esc(m.name) + "</b>: " + esc(m.summary)).join("<br>") +
      "<br><span class='muted small'>Full cards with examples and honest limits are below.</span>"; }
  if(r.stored) return "Saved. I'll remember that.";
  if(r.duplicate) return "Already saved: no need to remember it twice.";
  if(r.reason === "permission_denied") return "That source is switched off in GLANCE, so I didn't save it.";
  if(r.results) return r.results.length
    ? "<ul class='clean'>" + r.results.map(m => "<li>" + esc(m.text) + "</li>").join("") + "</ul>"
    : "I don't remember anything about that yet.";
  if(r.action && r.status) return "Noted: <b>" + esc(r.action) + "</b>" +
    (r.amount ? " · " + esc(r.amount) : "") +
    (r.status === "approved" ? ". Approved." : ". I won't do it without your OK.");
  if(r.flags) return (r.flags.length
    ? "Careful: " + r.flags.map(f => ({pressure:"they're rushing you",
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
    (e.status === "approved" ? ": approved" : ": waiting for your OK")).join("<br>")
    : "Nothing waiting for your OK.";
  if(r.today){ const t = r.today; const n = t.overdue.length + t.due_today.length;
    return n ? `You have ${n} task${n === 1 ? "" : "s"} for today` +
      (t.approvals_waiting.length ? ` and ${t.approvals_waiting.length} waiting for your OK.` : ".")
      : "Nothing due today. Enjoy the quiet."; }
  if(r.entry) return "Noted: <b>" + esc(r.entry.action) + "</b>: " + esc(r.entry.status) + ".";
  if(r.task) return (r.reply ? esc(r.reply) : (r.task.done ? "Done: " : "Added: ") + esc(r.task.text) +
    (r.task.due ? " · due " + esc(r.task.due) : ""));
  if(r.deleted) return "Deleted: " + esc(r.deleted);
  if(r.brief) return "<ul class='clean'>" + r.brief.lines.map(l => "<li>" + esc(l) + "</li>").join("") + "</ul>";
  if(r.browser) return "Opening <b>" + esc(r.browser.label) + "</b> in BROWSER.";
  if(r.proposal) return esc(r.reply || "Proposal drafted: review in GROW.");
  if(r.check) return esc(r.reply || ("Watching " + r.check.url));
  if(r.checks) return esc(r.reply || (r.checks.length + " background check(s): see BROWSER."));
  if(r.reminders) return esc(r.reply || "No reminders.");
  if(r.ranked) return "<table>" + r.ranked.map(o =>
    `<tr><td>${esc(o.name)}</td><td>${esc(o.price)}</td><td>+ ${esc(o.shipping || 0)} delivery</td><td><b>${esc(o.total)}</b></td></tr>`).join("") +
    "</table>" + (r.reply ? "<p>" + esc(r.reply) + "</p>" : "");
  if(r.card) return "<pre class='overlay-card'>" + esc(r.card) + "</pre>";
  if(r.lesson) return "<b>" + esc(r.lesson.language) + "</b><ul class='clean'>" +
    r.lesson.phrases.map(x => "<li>" + esc(x.phrase) + ": " + esc(x.meaning) + "</li>").join("") +
    "</ul>" + (r.reply ? "<p class='muted small'>" + esc(r.reply) + "</p>" : "");
  if(r.quiz) return (r.reply ? esc(r.reply) : "Quiz ready in STUDY.");
  if(r.citation) return esc(r.reply || r.citation.reference);
  if(r.history_items) return r.history_items.length
    ? "<ul class='history-list'>" + r.history_items.map(h =>
        `<li><span class="grow">${esc(h.summary)}</span><span class="via ${esc(h.via)}">${h.via === "aanvi" ? "via Aanvi" : esc(h.via)}</span></li>`).join("") + "</ul>"
    : esc(r.reply || "No history yet.");
  if(r.money) return esc(r.reply || "Checked: FINTRACE has the report.");
  if(r.contradictions) return esc(r.reply || "Checked GLANCE for conflicts.");
  if(r.summary) return esc(r.reply || r.summary);
  if(r.apps) return esc(r.reply || "Your apps are in APPS.");
  if(r.deck_job) return esc(r.reply || "Preparing in STUDY: download there when ready.");
  if(r.near || r.date_plan || r.movie) return esc(r.reply || "Done: NEAR has it.");
  if(r.persona_view) return esc(r.reply || "PROFILE shows how she knows you.");
  if(r.memories && r.module === "glance") return r.memories.length
    ? "<ul class='clean'>" + r.memories.map(m => "<li>" + esc(m.text) + "</li>").join("") + "</ul>"
    : "No memories yet.";
  if(r.memories || r.list_items) return "Found it: see TODAY search for details.";
  if(r.reply) return esc(r.reply).replace(/\n/g, "<br>");
  return "Done.";
}
function renderState(s){
  if(!s) return;
  if(s.history) renderHistory(s.history);
  const li = (items, f) => items.length ? "<ul class='clean'>" + items.map(f).join("") + "</ul>" : "<p class='muted'>Nothing yet: try the sample data, or add your own.</p>";
  const listLi = ([name, items]) => "<li><b>" + esc(name) + "</b><ul class='clean'>" +
    items.map(i => `<li class="taskrow"><input type="checkbox" class="tick" aria-label="Tick off ${esc(i.text)}" data-act="list-toggle" data-list="${esc(name)}" data-item="${esc(i.text)}" ${i.done ? "checked" : ""}>
      <span class="grow ${i.done ? "done" : ""}">${esc(i.text)}</span>
      <button class="mini" data-act="list-remove" data-list="${esc(name)}" data-item="${esc(i.text)}" title="Remove" aria-label="Remove ${esc(i.text)} from ${esc(name)}">✕</button></li>`).join("") + "</ul></li>";
  $("#aState").innerHTML =
    "<h3>Tasks</h3>" + li(s.tasks, taskLi) +
    "<h3 style='margin-top:14px'>Lists</h3>" + li(Object.entries(s.lists), listLi) +
    "<h3 style='margin-top:14px'>Waiting for your OK</h3>" + li(s.ledger, ledgerLi);
  if(s.today) renderToday(s.today);
  if(s.payments && typeof renderPayments === "function") renderPayments(s.payments);
  if(s.reminders){ renderReminders(s.reminders); checkReminderNudges(s.reminders); }
  if(s.checks && typeof renderChecks === "function") renderChecks(s.checks);
  if((s.proposals || s.skills) && typeof renderGrow === "function" && $("#growProposals"))
    renderGrow({proposals:s.proposals || [], skills:s.skills || [],
                suggestions: window.__growSuggestions || []});
}
$("#aGo").onclick = () => aanviRun($("#aCmd").value);
$("#aCmd").addEventListener("keydown", e => { if(e.key === "Enter") aanviRun(e.target.value); });
document.querySelectorAll("[data-cmd]").forEach(b => b.onclick = () => { $("#aCmd").value = b.dataset.cmd; aanviRun(b.dataset.cmd); });

/* voice: browser native, free. Note: some browsers (Chrome) process
   speech recognition on the vendor's servers: the toggle is yours. */
const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
/* iPhone fix: SpeechRecognition alone never asks for the mic in
   Safari or an installed web app, it just fails not-allowed.
   Every Talk tap first calls getUserMedia in that same tap, which
   shows the real Allow prompt. If speech recognition is missing
   or refused by iOS, record instead and transcribe on the server
   with the user's connected Groq, OpenAI or Gemini brain. */
const MIC_DENIED = "Microphone is blocked. On iPhone: Settings, " +
  "Privacy and Security, Microphone, turn on Aanvi or Safari. " +
  "In Safari also tap aA, Website Settings, Microphone, Allow. " +
  "Then reopen Aanvi and tap Talk. Typing works now.";
function micError(kind, message){
  const e = new Error(message); e.kind = kind; return e;
}
function requestMicrophone(){
  if(!window.isSecureContext)
    return Promise.reject(micError("insecure",
      "Microphone needs the secure Aanvi link. Open the https link, " +
      "then tap Talk. Typing works now."));
  if(!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia)
    return Promise.reject(micError("unsupported",
      "This browser cannot open the microphone. Open Aanvi in Safari " +
      "or Chrome, or type instead."));
  return navigator.mediaDevices.getUserMedia({audio:{
    echoCancellation:true, noiseSuppression:true}});
}
function stopStream(stream){
  if(stream) stream.getTracks().forEach(t => t.stop());
}
async function micStream(micPromise){
  try{ return await micPromise; }
  catch(e){
    if(e && e.kind) throw e;
    if(e && (e.name === "NotAllowedError" ||
             e.name === "SecurityError"))
      throw micError("denied", MIC_DENIED);
    if(e && e.name === "NotFoundError")
      throw micError("unsupported",
        "No microphone was found on this device. Typing works now.");
    throw micError("failed",
      "Microphone could not open. Tap Talk again, or type instead.");
  }
}
function recordAndTranscribe(stream, lang, opts){
  return new Promise((resolve, reject) => {
    if(!window.MediaRecorder){
      stopStream(stream);
      reject(micError("unsupported",
        "Recording is not available in this browser. Type instead."));
      return;
    }
    const types = ["audio/mp4", "audio/webm;codecs=opus",
                   "audio/webm", "audio/ogg;codecs=opus"];
    const mime = types.find(t => {
      try{ return MediaRecorder.isTypeSupported(t); }
      catch(e){ return false; }});
    let rec;
    try{ rec = new MediaRecorder(stream, mime ? {mimeType:mime} : {}); }
    catch(e){ stopStream(stream);
      reject(micError("unsupported",
        "Recording could not start. Type instead.")); return; }
    const chunks = [];
    let stopped = false, heardSpeech = false, lastLoud = Date.now();
    const started = Date.now();
    let audioCtx = null, timer = null;
    const finish = () => {
      if(stopped) return; stopped = true;
      try{ if(rec.state !== "inactive") rec.stop(); }catch(e){}
    };
    if(opts && opts.onStopReady) opts.onStopReady(finish);
    rec.ondataavailable = e => { if(e.data && e.data.size) chunks.push(e.data); };
    rec.onerror = () => { stopStream(stream);
      reject(micError("failed",
        "Recording failed. Tap Talk again, or type instead.")); };
    rec.onstop = async () => {
      clearInterval(timer);
      if(audioCtx) audioCtx.close().catch(() => {});
      stopStream(stream);
      const blob = new Blob(chunks, {type:rec.mimeType || mime || "audio/mp4"});
      if(blob.size < 800){
        reject(micError("no-speech",
          "I did not hear anything. Tap Talk and speak, or type instead."));
        return;
      }
      if(opts && opts.onTranscribing) opts.onTranscribing();
      try{
        const r = await fetch("/api/transcribe?lang=" +
          encodeURIComponent(lang || "en"), {method:"POST",
          headers:{"Content-Type":blob.type || "audio/mp4"}, body:blob});
        const data = await r.json().catch(() => ({}));
        if(!r.ok) throw micError("transcribe",
          data.error || "Listening failed. Type instead.");
        resolve(data.text);
      }catch(e){
        reject(e && e.kind ? e : micError("transcribe",
          "Listening failed. Check connection, or type instead."));
      }
    };
    try{
      const AC = window.AudioContext || window.webkitAudioContext;
      if(AC){
        audioCtx = new AC();
        const src = audioCtx.createMediaStreamSource(stream);
        const analyser = audioCtx.createAnalyser();
        analyser.fftSize = 512; src.connect(analyser);
        const buf = new Uint8Array(analyser.fftSize);
        timer = setInterval(() => {
          analyser.getByteTimeDomainData(buf);
          let sum = 0;
          for(const v of buf){ const d = (v - 128) / 128; sum += d * d; }
          const rms = Math.sqrt(sum / buf.length);
          if(rms > 0.035){ heardSpeech = true; lastLoud = Date.now(); }
          const now = Date.now();
          if((heardSpeech && now - lastLoud > 1400) ||
             (!heardSpeech && now - started > 9000) ||
             now - started > 30000) finish();
        }, 120);
      }else{
        timer = setTimeout(finish, 12000);
      }
    }catch(e){ timer = setTimeout(finish, 12000); }
    rec.start(250);
    if(opts && opts.onRecording) opts.onRecording();
  });
}
function recogniseOnce(lang, opts){
  return new Promise((resolve, reject) => {
    const rec = new SR();
    if(opts && opts.onStopReady)
      opts.onStopReady(() => { try{ rec.stop(); }catch(e){} });
    rec.lang = lang || "en";
    rec.interimResults = true; rec.continuous = false;
    let finalText = "", settled = false;
    const done = (fn, value) => { if(!settled){ settled = true; fn(value); } };
    rec.onresult = e => {
      let interim = "";
      for(const res of e.results){
        if(res.isFinal) finalText += res[0].transcript;
        else interim += res[0].transcript;
      }
      if(interim && opts && opts.onInterim) opts.onInterim(interim);
      if(finalText.trim()) done(resolve, finalText.trim());
    };
    rec.onerror = e => {
      const code = e.error || "failed";
      if(code === "no-speech" || code === "aborted")
        done(reject, micError("no-speech",
          "I did not hear anything. Tap Talk and speak, or type instead."));
      else
        done(reject, micError("recognition-" + code,
          "Speech listening was refused by this browser."));
    };
    rec.onend = () => {
      if(finalText.trim()) done(resolve, finalText.trim());
      else done(reject, micError("no-speech",
        "I did not hear anything. Tap Talk and speak, or type instead."));
    };
    try{ rec.start(); }
    catch(e){ done(reject, micError("recognition-start",
      "Speech listening could not start.")); }
  });
}
async function listenOnce(micPromise, lang, opts){
  const stream = await micStream(micPromise);
  const isiOS = /iPad|iPhone|iPod/.test(navigator.userAgent) ||
    (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
  /* iOS installed apps: record directly, recognition is unreliable. */
  if(!SR || isiOS) return recordAndTranscribe(stream, lang, opts);
  stopStream(stream);
  try{
    return await recogniseOnce(lang, opts);
  }catch(e){
    if(e && e.kind === "no-speech") throw e;
    const again = await micStream(requestMicrophone());
    return recordAndTranscribe(again, lang, opts);
  }
}

/* Emotional voice: warm voice choice + feeling based pace, pitch and
   pauses between sentences, so replies sound spoken, not read out. */
let speechUnlocked = false;
function unlockSpeech(){
  /* iPhone Safari/PWA: speechSynthesis often stays silent when the
     first utterance is created after an async fetch or recording.
     Unlock it inside the user's tap, then later replies can speak. */
  if(!("speechSynthesis" in window)) return;
  try{
    speechSynthesis.resume();
    if(speechUnlocked) return;
    speechUnlocked = true;
    const u = new SpeechSynthesisUtterance(" ");
    u.volume = 0; u.rate = 1;
    speechSynthesis.speak(u);
  }catch(e){}
}
document.addEventListener("pointerdown", unlockSpeech, {passive:true});
function queueSpeech(text, voice, lang, onDone){
  if(!("speechSynthesis" in window)){ if(onDone) onDone(); return; }
  const v = voice || {rate:.98, pitch:1.05, pause_ms:260};
  const sentences = String(text).slice(0, 900)
    .match(/[^.!?…]+[.!?…]*/g) || [String(text)];
  const start = () => {
    try{ speechSynthesis.resume(); }catch(e){}
    let left = sentences.length;
    const done = () => { if(--left <= 0 && onDone) onDone(); };
    sentences.forEach(sentence => {
      const clean = sentence.trim(); if(!clean){ done(); return; }
      const u = new SpeechSynthesisUtterance(clean);
      u.lang = lang === "en" ? "en-US" : (lang || "en-US");
      u.rate = v.rate; u.pitch = v.pitch; u.volume = 1;
      const chosen = warmVoice(lang || "en"); if(chosen) u.voice = chosen;
      u.onend = done; u.onerror = done;
      speechSynthesis.speak(u);
    });
    if(onDone) setTimeout(onDone, 4000 + String(text).length * 90);
  };
  /* Safari can swallow speak() called in the same tick as cancel(). */
  if(speechSynthesis.speaking || speechSynthesis.pending){
    speechSynthesis.cancel(); setTimeout(start, 80);
  }else start();
}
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
  if(!$("#aSpeak").checked) return;
  const lang = (window.__profile && window.__profile.language) || "en";
  queueSpeech(text, voice, lang);
}
let aMicStop = null;
$("#aMic").onclick = () => { unlockSpeech();
  if(aMicStop){ aMicStop(); return; }
  const mic = requestMicrophone();
  $("#aMic").textContent = "● Listening… tap to stop";
  listenOnce(mic, (window.__profile && window.__profile.language) || "en",
    {onStopReady:fn => { aMicStop = fn; },
     onTranscribing:() => { $("#voiceNote").textContent = "Hearing you…"; }})
    .then(text => { $("#aCmd").value = text; aanviRun(text); })
    .catch(e => { $("#voiceNote").textContent = e.message;
      $("#aCmd").focus(); })
    .finally(() => { aMicStop = null;
      $("#aMic").textContent = "🎙 Speak"; });
};
$("#aAsk").onclick = async () => { unlockSpeech(); const out = $("#aOut"); try{
  show(out, "Thinking…");
  const r = await api("/api/llm", {action:"ask", text:$("#aCmd").value});
  if(r.capabilities) renderCaps(r.capabilities);
  show(out, esc(r.reply).replace(/\n/g, "<br>") + `<br><span class="muted small">${r.source === "capabilities"
    ? "Answered from Aanvi's own capability map"
    : r.source === "brain"
    ? "Answered by " + esc(r.brain) + " (" + esc(r.model) + ") behind Aanvi · est. $" + r.est_cost_usd
    : r.available ? "Answered with your smart helper"
    : "Answered from what Aanvi remembers" + (r.detail ? " · " + esc(r.detail) : "")} · used ${r.memories_used} ${r.memories_used === 1 ? "memory" : "memories"}</span>`);
  speak(r.reply, r.voice);
}catch(e){ fail(out, e); } };


/* ---------- live voice conversation: talk, she acts ---------- */
const live = {on:false, rec:null, speaking:false, restart:null, stopListen:null, mic:null};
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
    if(!$("#liveSpeak").checked){ resolve(); return; }
    live.speaking = true; setLive("speaking", "Aanvi is speaking…");
    const lang = (window.__profile && window.__profile.language) || "en";
    queueSpeech(text, voice, lang, () => {
      live.speaking = false; resolve(); });
  });
}
async function liveTurn(text){
  addBubble("you", text);
  setLive("thinking", "Aanvi is thinking: and doing it…");
  let reply = "Done.", voice = null;
  try{
    const r = await api("/api/aanvi", {text});
    if(r.state) renderState(r.state);
    if(r.result.browser) openBrowser(r.result.browser.url);
    reply = r.result.spoken || r.result.reply
      || (r.result.results || []).map(m => m.text).join(". ")
      || (r.result.stored ? "Saved. I'll remember that."
        : r.result.task ? "Done: " + r.result.task.text
        : r.result.today ? $("#greeting").textContent
        : "Done.");
    if(r.result.today) reply = r.result.today.greeting || reply;
    voice = r.result.voice;
    refreshToday().catch(() => {}); refreshPersona().catch(() => {});
  }catch(e){ reply = "I lost the connection for a moment: your words are kept safe and will sync."; }
  addBubble("aanvi", reply);
  await speakLive(reply, voice);
  if(live.on) startListening();
}
function startListening(){
  if(!live.on) return;
  const mic = live.mic || requestMicrophone();
  live.mic = null;
  setLive("listening", "Listening… speak naturally.");
  listenOnce(mic, (window.__profile && window.__profile.language) || "en", {
    onStopReady:fn => { live.stopListen = fn; },
    onInterim:text => addBubble("you", text, true),
    onTranscribing:() => setLive("thinking", "Hearing you…")})
  .then(said => {
    live.stopListen = null;
    if(!live.on) return;
    const ghost = $("#transcript").querySelector(".bubble.interim");
    if(ghost) ghost.remove();
    if(/^(stop|end|bye|goodbye|that's all|thats all)/i.test(said)){
      addBubble("you", said);
      stopLive("Lovely talking with you. I'll keep everything safe here.");
      return;
    }
    liveTurn(said);
  })
  .catch(e => {
    live.stopListen = null;
    if(!live.on) return;
    if(e.kind === "no-speech"){
      setLive("listening", "Still here… take your time.");
      live.restart = setTimeout(startListening, 350);
    }else{
      stopLive(e.message);
      $("#aCmd").focus();
    }
  });
}
async function stopLive(message){
  live.on = false; clearTimeout(live.restart);
  try{ live.stopListen && live.stopListen(); }catch(e){}
  live.stopListen = null; live.mic = null;
  if(message){ addBubble("aanvi", message); await speakLive(message); }
  setLive("", message || "Tap Start talking, then just speak.");
}
function startLiveWithMic(mic){
  live.mic = mic;
  live.on = true;
  $("#aSpeak").checked = $("#liveSpeak").checked;
  setLive("listening", "Listening… speak naturally.");
  addBubble("aanvi", $("#greeting").textContent || "Hello, I'm listening.");
  startListening();
}
$("#liveStart").onclick = () => { unlockSpeech(); startLiveWithMic(requestMicrophone()); };
$("#liveStop").onclick = () => stopLive("Lovely talking with you. I'll keep everything safe here.");
(function speakToggle(){
  let on = true;
  try{ on = localStorage.getItem("aanvi-speak") !== "0"; }catch(e){}
  $("#aSpeak").checked = on; $("#liveSpeak").checked = on;
  const sync = value => { $("#aSpeak").checked = value;
    $("#liveSpeak").checked = value;
    try{ localStorage.setItem("aanvi-speak", value ? "1" : "0"); }catch(e){}
    if(value) unlockSpeech(); };
  $("#aSpeak").onchange = () => sync($("#aSpeak").checked);
  $("#liveSpeak").onchange = () => sync($("#liveSpeak").checked);
})();

/* ---------- talking in every module ----------
   Same Aanvi, same routing, same history: from any of the 14
   screens, without switching to the AANVI tab. Tap to talk only:
   the microphone opens on your tap and closes after one turn. */
let moduleStop = null;
function speakModule(text, voice){
  if($("#liveSpeak") && !$("#liveSpeak").checked) return;
  const lang = (window.__profile && window.__profile.language) || "en";
  queueSpeech(text, voice, lang);
}
async function moduleTalkRun(id, text){
  const out = $("#talk-out-" + id);
  const said = String(text || "").trim();
  if(!said){ show(out, "Say or type something first: the example above works."); return; }
  show(out, `<p class="heard">You: ${esc(said)}</p><p>Aanvi is doing it…</p>`);
  try{
    const r = await api("/api/aanvi", {text:said});
    if(r.state) renderState(r.state);
    if(r.result.browser) openBrowser(r.result.browser.url);
    show(out, `<p class="heard">You: ${esc(said)}</p>` + humanResult(r.result));
    loadHistory(); netStatus();
    refreshToday().catch(() => {}); refreshPersona().catch(() => {});
    speakModule(r.result.spoken || r.result.reply
      || (r.result.results || []).map(m => m.text).join(". ")
      || (r.result.stored ? "Saved. I'll remember that."
        : r.result.task ? "Done: " + r.result.task.text
        : r.result.today ? (r.result.today.greeting || "Here is your day.")
        : "Done."), r.result.voice);
  }catch(e){ fail(out, e); }
}
function moduleTalk(id, btn){ unlockSpeech();
  const out = $("#talk-out-" + id);
  const input = document.querySelector(`[data-talk-input="${id}"]`);
  if(moduleStop){ moduleStop(); return; }
  const mic = requestMicrophone();
  if(live.on) stopLive();
  const label = btn.textContent;
  btn.textContent = "● Listening… tap to stop";
  show(out, "<p class=\"heard\">Listening… speak naturally.</p>");
  listenOnce(mic, (window.__profile && window.__profile.language) || "en", {
    onStopReady:fn => { moduleStop = fn; },
    onInterim:text => show(out, `<p class="heard">You: ${esc(text)}…</p>`),
    onTranscribing:() => show(out, "<p class=\"heard\">Hearing you…</p>")})
  .then(said => {
    if(input) input.value = said;
    moduleTalkRun(id, said);
  })
  .catch(e => {
    show(out, esc(e.message));
    if(input) input.focus();
  })
  .finally(() => { moduleStop = null; btn.textContent = label; });
}
document.addEventListener("click", e => {
  const talk = e.target.closest("[data-talk]");
  if(talk){ moduleTalk(talk.dataset.talk, talk); return; }
  const ask = e.target.closest("[data-talk-ask]");
  if(ask){
    const input = document.querySelector(
      `[data-talk-input="${ask.dataset.talkAsk}"]`);
    moduleTalkRun(ask.dataset.talkAsk, input ? input.value : "");
  }
});
document.addEventListener("keydown", e => {
  const input = e.target.closest && e.target.closest("[data-talk-input]");
  if(input && e.key === "Enter")
    moduleTalkRun(input.dataset.talkInput, input.value);
});

/* ---------- BROWSER: the web inside Aanvi + background checks ---------- */
$("#body-browser").innerHTML = `
<div class="card" style="margin-bottom:16px"><h3>Browser <span>talk or type a site</span></h3>
 <div class="browser-bar">
  <button id="brBack" aria-label="Back">←</button>
  <button id="brFwd" aria-label="Forward">→</button>
  <button id="brReload" aria-label="Reload">↻</button>
  <input id="brUrl" aria-label="Site or search" placeholder="youtube.com  ·  or type words to search">
  <button class="primary" id="brGo">Open</button>
  <button id="brExternal" title="Open in your normal browser">Open outside ↗</button>
  <button id="brBookmark">★ Save</button>
  <button id="brRemember" title="Save this page into Aanvi memory">Remember page</button>
 </div>
 <div class="chips" id="brChips"></div>
 <p class="muted small" id="brNote">Read only. No login, buying or sending. Some sites need <b>Open outside</b>.</p>
 <iframe class="browser-frame" id="brFrame" title="Browser"
   sandbox="allow-scripts allow-forms allow-popups"
   referrerpolicy="no-referrer"
   srcdoc="<body style='font-family:sans-serif;padding:28px;color:#223'><h2>Your browser, inside Aanvi</h2><p>Type a site above, tap a saved page, or go back to Talk and say <b>open youtube.com</b>.</p></body>"></iframe>
</div>
<div class="grid">
 <div class="card"><h3>👀 Background checks <span>results come to you</span></h3>
  <p class="muted small">She watches a public page and reports changes. Read only.</p>
  <label>Page to watch</label><input id="ckUrl" placeholder="example.com/tickets">
  <label>Tell me when this appears (optional)</label><input id="ckKeyword" placeholder="tickets">
  <label>Check every</label>
  <select id="ckEvery"><option value="15">15 minutes</option>
  <option value="60" selected>1 hour</option><option value="360">6 hours</option>
  <option value="1440">1 day</option></select>
  <div class="row"><button class="primary" id="ckAdd">Start watching</button></div>
  <div class="out" id="ckOut" style="margin-top:10px"></div></div>
 <div class="card"><h3>Watching now</h3><div class="out" id="ckList"></div>
  <p class="muted small">Login pages may read empty. Checks sleep with her server.</p></div>
</div>`;
const brHistory = {stack: [], index: -1};
function normalizeBrowserUrl(text){
  text = String(text || "").trim();
  if(!text) return null;
  if(/^(javascript|data|file|blob):/i.test(text)) return null;
  if(/^https?:\/\//i.test(text)) return text;
  if(/^[\w-]+(\.[\w-]+)+(\/\S*)?$/.test(text)) return "https://" + text;
  return "https://duckduckgo.com/?q=" + encodeURIComponent(text);
}
function loadBrowser(url, push=true){
  const frame = $("#brFrame"); if(!frame || !url) return;
  frame.removeAttribute("srcdoc");
  frame.src = url;
  $("#brUrl").value = url;
  if(push){
    brHistory.stack = brHistory.stack.slice(0, brHistory.index + 1);
    brHistory.stack.push(url); brHistory.index++;
    const recent = JSON.parse(localStorage.getItem("aanvi-browser-recent") || "[]");
    localStorage.setItem("aanvi-browser-recent",
      JSON.stringify([url, ...recent.filter(u => u !== url)].slice(0, 8)));
    renderBrowserChips();
  }
  $("#brBack").disabled = brHistory.index <= 0;
  $("#brFwd").disabled = brHistory.index >= brHistory.stack.length - 1;
}
function openBrowser(url){
  select("browser");
  const clean = normalizeBrowserUrl(url);
  if(clean) loadBrowser(clean);
}
function renderBrowserChips(){
  const saved = JSON.parse(localStorage.getItem("aanvi-browser-saved") || "[]");
  const recent = JSON.parse(localStorage.getItem("aanvi-browser-recent") || "[]");
  const chip = u => `<button class="chip" data-br-open="${esc(u)}">${esc(u.replace(/^https?:\/\/(www\.)?/, "").slice(0, 42))}</button>`;
  $("#brChips").innerHTML =
    (saved.length ? "<span class='muted small'>★</span>" + saved.map(chip).join("") : "") +
    (recent.length ? "<span class='muted small'>recent</span>" + recent.slice(0, 5).map(chip).join("") : "");
  document.querySelectorAll("[data-br-open]").forEach(b =>
    b.onclick = () => loadBrowser(b.dataset.brOpen));
}
$("#brGo").onclick = () => {
  const url = normalizeBrowserUrl($("#brUrl").value);
  if(url) loadBrowser(url);
  else $("#brNote").textContent = "That address can't open here: try a site like youtube.com, or words to search.";
};
$("#brUrl").addEventListener("keydown", e => { if(e.key === "Enter") $("#brGo").click(); });
$("#brBack").onclick = () => { if(brHistory.index > 0) loadBrowser(brHistory.stack[--brHistory.index], false); };
$("#brFwd").onclick = () => { if(brHistory.index < brHistory.stack.length - 1) loadBrowser(brHistory.stack[++brHistory.index], false); };
$("#brReload").onclick = () => { const f = $("#brFrame"); if(f.src) f.src = f.src; };
$("#brExternal").onclick = () => {
  const url = normalizeBrowserUrl($("#brUrl").value) || brHistory.stack[brHistory.index];
  if(url) window.open(url, "_blank", "noopener");
};
$("#brBookmark").onclick = () => {
  const url = brHistory.stack[brHistory.index] || normalizeBrowserUrl($("#brUrl").value);
  if(!url) return;
  const saved = JSON.parse(localStorage.getItem("aanvi-browser-saved") || "[]");
  localStorage.setItem("aanvi-browser-saved",
    JSON.stringify([url, ...saved.filter(u => u !== url)].slice(0, 20)));
  renderBrowserChips();
  $("#brNote").textContent = "Saved ★: it stays on this device.";
};
$("#brRemember").onclick = async () => {
  const url = brHistory.stack[brHistory.index] || normalizeBrowserUrl($("#brUrl").value);
  if(!url) return;
  await api("/api/glance", {action:"capture", text:"Page: " + url, source:"browser", tags:"browser"});
  $("#brNote").textContent = "Remembered. Ask Aanvi to recall it anytime.";
};
renderBrowserChips();
function renderChecks(checks){
  const el = $("#ckList"); if(!el) return;
  el.innerHTML = checks && checks.length ? "<ul class='clean'>" + checks.map(c =>
    `<li><b>${esc(c.url)}</b>${c.keyword ? " · watching for “" + esc(c.keyword) + "”" : " · any change"}
     <br><span class="muted small">every ${c.interval_minutes} min · ${c.active ? "watching" : "paused"}
     ${c.last_run ? " · last " + esc(c.last_run.replace("T"," ")) : " · not run yet"}
     ${c.next_run && c.active ? " · next " + esc(c.next_run.replace("T"," ")) : ""}</span>
     ${c.last_note ? "<br>" + esc(c.last_note) : ""}
     <div class="row"><button class="mini" data-ck-run="${c.id}">Check now</button>
     <button class="mini" data-ck-toggle="${c.id}" data-active="${c.active ? 1 : 0}">${c.active ? "Pause" : "Resume"}</button>
     <button class="mini" data-ck-delete="${c.id}">Stop</button></div></li>`).join("") + "</ul>"
    : "Nothing being watched yet. Add a page on the left: or say “watch example.com every 60 minutes for tickets”.";
  document.querySelectorAll("[data-ck-run]").forEach(b => b.onclick = async () => {
    show($("#ckOut"), "Aanvi is looking…");
    try{ const r = await api("/api/checks", {action:"run", id:Number(b.dataset.ckRun)});
      show($("#ckOut"), esc(r.check.last_note || "Done.")); renderState(r.state);
    }catch(e){ fail($("#ckOut"), e); } });
  document.querySelectorAll("[data-ck-toggle]").forEach(b => b.onclick = async () => {
    renderState((await api("/api/checks", {action: b.dataset.active === "1" ? "pause" : "resume",
      id:Number(b.dataset.ckToggle)})).state); });
  document.querySelectorAll("[data-ck-delete]").forEach(b => b.onclick = async () => {
    if(!confirm("Stop watching this page?")) return;
    renderState((await api("/api/checks", {action:"delete", id:Number(b.dataset.ckDelete)})).state); });
}
$("#ckAdd").onclick = async () => {
  try{
    const r = await api("/api/checks", {action:"add", url:$("#ckUrl").value,
      keyword:$("#ckKeyword").value, interval_minutes:Number($("#ckEvery").value)});
    show($("#ckOut"), "Watching <b>" + esc(r.check.url) + "</b> every " +
      r.check.interval_minutes + " minutes. First look runs in the background; tap Check now for an instant one.");
    renderState(r.state);
  }catch(e){ fail($("#ckOut"), e); }
};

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
      : "No memories yet: save one, or try the sample data.");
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
    : `Memories from <b>${esc($("#gSource").value)}</b> are now hidden: Aanvi won't use or download them.`);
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
  show(gOut(), "Downloaded. Keep the file somewhere safe: it's your memories.");
}catch(e){ fail(gOut(), e); } };
$("#gContra").onclick = async () => { try{
  const r = await api("/api/glance", {action:"contradictions"});
  show(gOut(), r.contradictions.length
    ? "Some memories may disagree with each other:<ul class='clean'>" +
      r.contradictions.map(c => "<li>Two memories about " + esc(c.shared.join(", ")) + " say opposite things.</li>").join("") + "</ul>"
    : "No conflicts: your memories agree with each other.");
}catch(e){ fail(gOut(), e); } };

$("#gImportFile").onchange = async e => { const f = e.target.files[0]; if(!f) return; try{
  const r = await api("/api/glance", {action:"import", json: await f.text()});
  show(gOut(), `<span class="tag ok">done</span> Brought in ${r.imported} new ` +
    `${r.imported === 1 ? "memory" : "memories"}. Anything already here was left as it was.`);
  loadMemories();
}catch(err){ fail(gOut(), err); } };

/* ---------- NEAR: long distance, together ---------- */
$("#body-near").innerHTML = `
<div class="card" style="margin-bottom:16px"><h3>💞 Near, from far <span>consent first</span></h3>
 <div class="row" style="margin-top:0"><input id="nPerson" aria-label="Person" value="Partner" style="max-width:220px">
 <label class="switch"><input type="checkbox" id="nConsent"><span class="track"></span> they said yes to sharing</label></div>
 <p class="muted small">Invite your partner. Nothing is shared until they join.</p>
 <div class="out" id="nJoin" hidden></div>
 <div class="row"><button class="primary" id="nInvite">💌 Invite my partner</button>
 <button id="nInviteCopy" hidden>Copy link</button>
 <button id="nInviteShare" hidden>Share…</button></div>
 <input id="nInviteLink" readonly hidden aria-label="Partner invite link">
 <div class="out" id="nLinks"></div>
 <div class="out" id="nMsg" role="status" aria-live="polite"></div></div>
<div class="grid">
 <div class="card"><h3>🗓 Plan a date <span>both cities, one time</span></h3>
  <label>Mood</label><select id="dMood"><option>cozy</option><option>fun</option>
  <option>romantic</option><option>free</option></select>
  <div class="row"><button id="dIdea">Give us an idea</button></div>
  <div class="out" id="dIdeaOut"></div>
  <label>Date title</label><input id="dTitle" placeholder="Cook the same pasta together">
  <label>When (your time)</label><input type="datetime-local" id="dWhen">
  <div class="row"><input id="dCityA" aria-label="Your city" placeholder="Your city (Berlin)">
  <input id="dCityB" aria-label="Their city" placeholder="Their city (Kathmandu)">
  <input id="dOffset" aria-label="Hours ahead of you" type="number" step="0.25" placeholder="hrs ahead" style="max-width:110px"></div>
  <div class="row"><button class="primary" id="dPlan">Plan our date</button></div>
  <h3 style="margin-top:14px">Coming up together</h3><div class="out" id="dList"></div></div>
 <div class="card"><h3>🎬 Watch together <span>same screen, same moment</span></h3>
  <label>Title</label><input id="mTitle" placeholder="Film or video you both want">
  <label>YouTube / Netflix / Prime / Hotstar… link</label><input id="mLink" placeholder="Paste the watch link">
  <div class="row"><button class="primary" id="wStart">▶ Watch together now</button>
  <button id="mAdd">Add to queue</button>
  <button id="mPick">Pick tonight's</button></div>
  <div class="out" id="wRoom" role="status" aria-live="polite"></div>
  <div id="wStage" class="watch-stage" hidden>
   <div id="wPlayerWrap"></div>
   <div id="wCinemaInfo" class="watch-cinema-info" hidden></div>
   <div id="camFloat" class="cam-float" hidden aria-label="Partner camera">
    <div class="cam-wait" id="camWait">Waiting for your partner</div>
    <video id="camPartner" autoplay playsinline></video>
    <div class="cam-self"><video id="camSelf" autoplay playsinline muted></video></div>
    <div class="cam-bar">
     <button id="camMute" aria-label="Mute microphone">Mute</button>
     <button id="camToggle" aria-label="Turn camera off">Camera off</button>
     <button id="camHangup" aria-label="End camera">End</button>
    </div>
   </div>
   <div class="watch-overlay" id="wOverlay">
    <button id="wFsCountdown">Play on zero</button>
    <button class="primary" id="wFsPlay">Play both</button>
    <button id="wFsPause">Pause both</button>
    <button id="wFullscreen">Full screen</button>
    <button id="wCamFs">See each other</button>
    <button id="wExitFs">Exit full screen</button>
   </div>
  </div>
  <div class="row" id="wControls" hidden>
   <button class="primary" id="wCountdown">⏱ Countdown: play on zero</button>
   <button id="wPlay">Play together</button>
   <button id="wPause">Pause together</button>
   <button id="wResync">↺ Jump to room time</button>
   <button id="wOpen">Open in my own app</button>
   <button id="wFullscreen2">Full screen</button>
   <button id="wCam">📷 See each other</button>
   <button id="wEnd">End</button></div>
  <p class="muted small" id="camStatus" role="status" aria-live="polite"></p>
  <div class="row" id="wCheckRow" hidden>
   <input id="wCheckAt" aria-label="Your timestamp, minutes colon seconds" placeholder="I'm at 12:34" style="max-width:150px">
   <button id="wCheck">Check in</button>
   <span class="muted small" id="wDrift"></span></div>
  <div class="out" id="mOut"></div>
  <h3 style="margin-top:14px">Our queue</h3><div class="out" id="mList"></div>
  <p class="muted small">YouTube plays here. Other apps sync by countdown.</p></div>
 <div class="card"><h3>💬 Daily prompt <span>one question, both answer</span></h3>
  <div class="out" id="pPrompt"></div>
  <label>Your answer</label><input id="pAnswer" placeholder="Honestly…">
  <div class="row"><button class="primary" id="pSave">Share my answer</button></div>
  <div class="out" id="pList" style="margin-top:10px"></div></div>
 <div class="card"><h3>🎮 Play together <span>and create your own</span></h3>
  <div class="out" id="wyrOut"></div>
  <div class="row"><button id="wyrNext">Would you rather… next</button></div>
  <h3 style="margin-top:14px">Word chain</h3>
  <p class="muted small">Each word starts with the last letter.</p>
  <div class="row"><input id="wcWord" aria-label="Word chain word" placeholder="start: love">
  <button id="wcGo">Play word</button></div>
  <div class="out" id="wcOut"></div>
  <h3 style="margin-top:14px">Create your game</h3>
  <label>Game name</label><input id="gName" placeholder="How well do you know me?">
  <label>Questions: one per line: question = answer</label>
  <textarea id="gQuestions" placeholder="My comfort food? = Momos&#10;City I want us to visit? = Pokhara"></textarea>
  <div class="row"><button class="primary" id="gCreate">Create our game</button></div>
  <div class="out" id="gList" style="margin-top:10px"></div>
  <div class="out" id="gPlay" style="margin-top:10px"></div></div>
 <div class="card"><h3>Share something</h3>
  <label>Kind</label><select id="nKind"><option>note</option><option>photo</option><option>plan</option><option>voice note</option></select>
  <label>Text</label><input id="nText" value="Sunset at Tempelhofer Feld, Saturday 19:40">
  <div class="row"><button class="primary" id="nShare">Share</button></div></div>
 <div class="card"><h3>Shared together</h3><div class="out" id="nOut"></div></div>
</div>`;
let nearState = null, wyrSeed = 0, ideaSeed = 0;
const nPerson = () => $("#nPerson").value.trim() || "Partner";
function nearMsg(html){ show($("#nMsg"), html); }
function renderNear(near){
  if(!near) return; nearState = near;
  if(near.watch !== undefined) renderWatch(near.watch);
  const consent = near.consent[nPerson()];
  $("#nConsent").checked = !!consent;
  $("#pPrompt").innerHTML = "<b>" + esc(near.prompt_today) + "</b>";
  $("#dList").innerHTML = near.dates.length ? "<ul class='clean'>" + near.dates.map(d =>
    `<li>💞 <b>${esc(d.title)}</b><br><span class="muted small">${esc(d.city_a || "You")} ${esc(d.when.replace("T"," "))}` +
    (d.city_b ? ` · ${esc(d.city_b)} ${esc(d.when_other.replace("T"," "))}` : "") +
    (d.in_hours >= 0 ? ` · in ${d.in_hours}h` : " · passed") +
    (d.idea ? "<br>" + esc(d.idea) : "") + "</span></li>").join("") + "</ul>"
    : "No date planned yet: pick an idea above.";
  $("#mList").innerHTML = near.movies.length ? "<ul class='clean'>" + near.movies.map(m =>
    `<li class="taskrow"><span class="grow ${m.watched ? "done" : ""}">🎬 ${esc(m.title)}
     <span class="muted small">· ${m.votes} vote${m.votes === 1 ? "" : "s"}${m.watched ? " · watched" : ""}</span></span>
     ${m.link ? `<button class="mini" data-movie-open="${esc(m.link)}">Watch</button>` : ""}
     <button class="mini" data-movie-vote="${m.id}">Vote</button>
     <button class="mini" data-movie-watched="${m.id}">Watched</button></li>`).join("") + "</ul>"
    : "Queue is empty: add a film you both want.";
  $("#pList").innerHTML = near.prompt_answers.length ? "<ul class='clean'>" +
    near.prompt_answers.slice(-6).reverse().map(a =>
      `<li><span class="muted small">${esc(a.date)} · ${esc(a.person)}</span><br>${esc(a.answer)}</li>`).join("") + "</ul>"
    : "No answers yet. Yours could be first.";
  $("#gList").innerHTML = near.games.length ? "<ul class='clean'>" + near.games.map(g =>
    `<li class="taskrow"><span class="grow">🎮 <b>${esc(g.name)}</b>
     <span class="muted small">· ${g.questions.length} questions · played ${g.plays}` +
     (g.best_score !== null && g.best_score !== undefined ? ` · best ${g.best_score}/${g.questions.length}` : "") +
     `</span></span><button class="mini" data-game-play="${g.id}">Play</button></li>`).join("") + "</ul>"
    : "No games yet: create one only you two could answer.";
  $("#nOut").innerHTML = near.items.length ? "<ul class='clean'>" + near.items.map(i =>
    `<li class="taskrow"><span class="grow"><span class="tag info">${esc(i.kind)}</span> ${esc(i.text)} <span class="muted small">· with ${esc(i.person)}</span></span>
     <button class="mini" data-act="near-delete" data-id="${i.id}" title="Remove" aria-label="Remove shared note ${esc(i.text)}">✕</button></li>`).join("") + "</ul>"
    : "Nothing shared yet.";
  document.querySelectorAll("[data-movie-vote]").forEach(b => b.onclick = async () =>
    renderNear((await api("/api/near", {action:"movie_vote", id:Number(b.dataset.movieVote)})).near));
  document.querySelectorAll("[data-movie-watched]").forEach(b => b.onclick = async () =>
    renderNear((await api("/api/near", {action:"movie_watched", id:Number(b.dataset.movieWatched)})).near));
  document.querySelectorAll("[data-movie-open]").forEach(b => b.onclick = () => startWatch("", b.dataset.movieOpen));
  document.querySelectorAll("[data-game-play]").forEach(b => b.onclick = () =>
    playGame(near.games.find(g => g.id === Number(b.dataset.gamePlay))));
}

/* ---------- NEAR watch room: YouTube inside, OTT by clock ---------- */
let watchRoom = null, watchSeq = -1, ytPlayer = null, ytReady = false,
    ytVideoId = null, watchApplying = false, watchNativeFs = false,
    watchControlsTimer = null, watchLocalIntentUntil = 0;
const fmtClock = sec => { sec = Math.max(0, Math.floor(sec || 0));
  const h = Math.floor(sec/3600), m = Math.floor(sec%3600/60), x = sec%60;
  return (h ? h + ":" + String(m).padStart(2,"0") : m) + ":" +
         String(x).padStart(2,"0"); };
const parseClock = v => { const parts = String(v||"").trim().split(":")
  .map(Number); if(parts.some(isNaN) || !parts.length) return null;
  return parts.reduce((a,b) => a*60 + b, 0); };
function loadYouTubeApi(){
  if(window.YT && window.YT.Player){ ytReady = true; return; }
  if(document.querySelector("#ytApi")) return;
  const tag = document.createElement("script");
  tag.id = "ytApi"; tag.src = "https://www.youtube.com/iframe_api";
  document.head.appendChild(tag);
  window.onYouTubeIframeAPIReady = () => { ytReady = true;
    if(watchRoom) renderWatch(watchRoom, true); };
}
function ytSeekPlay(room){
  if(!ytPlayer || !ytPlayer.seekTo) return;
  watchApplying = true;
  const target = room.room_position_seconds || 0;
  const mine = ytPlayer.getCurrentTime ? ytPlayer.getCurrentTime() : 0;
  if(Math.abs(mine - target) > 2) ytPlayer.seekTo(target, true);
  if(room.status === "playing") ytPlayer.playVideo();
  else if(ytPlayer.pauseVideo) ytPlayer.pauseVideo();
  setTimeout(() => { watchApplying = false; }, 800);
}
function renderWatch(room, force){
  watchRoom = room;
  const box = $("#wRoom"), wrap = $("#wPlayerWrap");
  if(!box) return;
  $("#wControls").hidden = !room;
  $("#wCheckRow").hidden = !room || room.embeddable;
  $("#wStage").hidden = !room;
  if(!room){ box.innerHTML = "Paste a YouTube link and it plays " +
    "here, together. OTT link? Aanvi syncs you by countdown + clock.";
    wrap.innerHTML = ""; ytPlayer = null; ytVideoId = null;
    exitWatchFullscreen(); return; }
  const info = $("#wCinemaInfo");
  info.hidden = !!room.embeddable;
  if(!room.embeddable) info.innerHTML =
    `<b>${esc(room.title)}</b><br><span>${esc(room.provider)} · ` +
    `${esc(room.status)}</span><span class="watch-clock">` +
    `${fmtClock(room.room_position_seconds)}</span>` +
    (room.countdown_seconds_left > 0
      ? `<span>Play in ${Math.ceil(room.countdown_seconds_left)}</span>`
      : `<span>Open your own app. Press play on zero, together.</span>`);
  const left = room.countdown_seconds_left;
  box.innerHTML = `<b>${esc(room.title)}</b> · ${esc(room.provider)} · ` +
    `${esc(room.status)} · <span class="watch-clock" id="wClock">` +
    `${fmtClock(room.room_position_seconds)}</span>` +
    (left !== null && left !== undefined && left > 0
      ? ` <span class="tag ok">play in ${Math.ceil(left)}…</span>` : "") +
    `<br><span class="muted small">${esc(room.note)}</span>` +
    (room.checkins && room.checkins.length
      ? `<br><span class="muted small">Last check in: ` +
        `${esc(room.checkins[room.checkins.length-1].person)} at ` +
        `${fmtClock(room.checkins[room.checkins.length-1].position_seconds)}` +
        ` (room ${fmtClock(room.checkins[room.checkins.length-1].room_seconds)})</span>`
      : "");
  if(room.embeddable && room.video_id){
    loadYouTubeApi();
    if(ytVideoId !== room.video_id){
      ytVideoId = room.video_id; ytPlayer = null;
      /* Plain embed first (plays even if the API script is blocked);
         the IFrame API then attaches to this same iframe for sync. */
      wrap.innerHTML = `<iframe id="ytPlayer" class="watch-frame" ` +
        `src="${esc(room.embed_url)}&start=` +
        `${Math.floor(room.start_seconds || 0)}" ` +
        `title="YouTube player" allowfullscreen ` +
        `allow="accelerometer; autoplay; encrypted-media; ` +
        `picture in picture"></iframe>`;
      const make = () => { if(!(window.YT && window.YT.Player))
          return setTimeout(make, 300);
        ytPlayer = new YT.Player("ytPlayer", {
          events: {onReady: () => ytSeekPlay(watchRoom),
            onStateChange: e => { if(watchApplying || !watchRoom) return;
              /* One side presses play or pause in the player itself:
                 the room changes, so the other screen follows. */
              if(e.data === YT.PlayerState.PLAYING &&
                 watchRoom.status !== "playing"){
                watchLocalIntentUntil = Date.now() + 3000;
                watchControl("play", ytPlayer.getCurrentTime()); }
              if(e.data === YT.PlayerState.PAUSED &&
                 watchRoom.status === "playing"){
                watchLocalIntentUntil = Date.now() + 3000;
                watchControl("pause", ytPlayer.getCurrentTime()); } }}});
      };
      make();
    } else if(force || room.seq !== watchSeq) ytSeekPlay(room);
  } else if(wrap.innerHTML){ wrap.innerHTML = ""; ytPlayer = null;
    ytVideoId = null; }
  watchSeq = room.seq;
}
async function startWatch(title, link){
  const r = await nearDo({action:"watch_start", person:nPerson(),
    title:title || $("#mTitle").value, link:link || $("#mLink").value});
  if(r && r.watch) nearMsg("🎬 Watch room open: <b>" +
    esc(r.watch.provider) + "</b>. Both sides see this same room: " +
    "hit Countdown when you're both ready.");
}
async function watchControl(control, position){
  const body = {action:"watch_control", person:nPerson(), control};
  if(position !== undefined && position !== null)
    body.position_seconds = position;
  const r = await nearDo(body);
  if(r && r.watch) renderWatch(r.watch, true);
  return r;
}
function showWatchControls(){
  const stage = $("#wStage"); if(!stage) return;
  stage.classList.add("show-controls");
  clearTimeout(watchControlsTimer);
  watchControlsTimer = setTimeout(() =>
    stage.classList.remove("show-controls"), 2600);
}
async function enterWatchFullscreen(){
  if(!watchRoom) return;
  const stage = $("#wStage");
  stage.hidden = false;
  stage.classList.add("cinema");
  document.body.classList.add("cinema-open");
  showWatchControls();
  try{
    if(stage.requestFullscreen && !document.fullscreenElement)
      await stage.requestFullscreen();
    watchNativeFs = document.fullscreenElement === stage;
  }catch(e){ watchNativeFs = false; }
  /* iPhone Safari has no element fullscreen: the cinema class alone
     still blanks everything except the screen. */
  try{ if(screen.orientation && screen.orientation.lock)
    await screen.orientation.lock("landscape"); }catch(e){}
}
function exitWatchFullscreen(){
  const stage = $("#wStage"); if(!stage) return;
  stage.classList.remove("cinema", "show-controls");
  document.body.classList.remove("cinema-open");
  watchNativeFs = false;
  if(document.fullscreenElement && document.exitFullscreen)
    document.exitFullscreen().catch(() => {});
}
document.addEventListener("fullscreenchange", () => {
  if(watchNativeFs && !document.fullscreenElement)
    exitWatchFullscreen();
});
document.addEventListener("keydown", e => {
  if(e.key === "Escape" && $("#wStage") &&
     $("#wStage").classList.contains("cinema"))
    exitWatchFullscreen();
});
const playTogether = () => watchControl("play",
  ytPlayer && ytPlayer.getCurrentTime ? ytPlayer.getCurrentTime()
  : (watchRoom ? watchRoom.room_position_seconds : 0));
const pauseTogether = () => watchControl("pause",
  ytPlayer && ytPlayer.getCurrentTime ? ytPlayer.getCurrentTime()
  : undefined);
$("#wStart").onclick = () => startWatch();
$("#wFullscreen").onclick = enterWatchFullscreen;
$("#wFullscreen2").onclick = enterWatchFullscreen;
$("#wExitFs").onclick = exitWatchFullscreen;
$("#wFsPlay").onclick = playTogether;
$("#wFsPause").onclick = pauseTogether;
$("#wFsCountdown").onclick = () => watchControl("countdown");
["mousemove", "touchstart", "click"].forEach(ev =>
  $("#wStage").addEventListener(ev, showWatchControls,
    {passive:true}));
$("#wCountdown").onclick = () => watchControl("countdown");
$("#wPlay").onclick = playTogether;
$("#wPause").onclick = pauseTogether;
$("#wResync").onclick = () => { if(watchRoom) renderWatch(watchRoom, true);
  nearMsg("↺ Room time is <b>" +
    fmtClock(watchRoom ? watchRoom.room_position_seconds : 0) +
    "</b>: jump your player there."); };
$("#wOpen").onclick = () => { if(watchRoom)
  window.open(watchRoom.link, "_blank", "noopener"); };
$("#wEnd").onclick = () => watchControl("end");
$("#wCheck").onclick = async () => {
  const at = parseClock($("#wCheckAt").value);
  if(at === null){ $("#wDrift").textContent = "Type it like 12:34"; return; }
  const r = await watchControl("checkin", at);
  if(r && r.watch){ const drift = at - r.watch.room_position_seconds;
    $("#wDrift").textContent = Math.abs(drift) < 3
      ? "✓ In step with the room."
      : "You are " + fmtClock(Math.abs(drift)) +
        (drift > 0 ? " ahead: pause a moment." : " behind: skip ahead."); }
};
/* Both phones poll the room clock; a new seq means follow it. */
setInterval(async () => {
  if(document.hidden || !$("#panel-near") ||
     !$("#panel-near").classList.contains("active")) return;
  try{ const r = await api("/api/near", {action:"watch_state"});
    if(r.watch && r.watch.seq !== watchSeq) renderWatch(r.watch);
    else if(r.watch){ watchRoom = r.watch;
      const clock = $("#wClock");
      if(clock) clock.textContent = fmtClock(r.watch.room_position_seconds);
      const infoClock = document.querySelector(
        "#wCinemaInfo .watch-clock");
      if(infoClock) infoClock.textContent =
        fmtClock(r.watch.room_position_seconds);
      /* Play on one screen means play on both. If this player fell
         behind the room, bring it back in step. */
      if(ytPlayer && ytPlayer.getPlayerState && !watchApplying &&
         Date.now() > watchLocalIntentUntil){
        const state = ytPlayer.getPlayerState();
        const drift = Math.abs((ytPlayer.getCurrentTime ?
          ytPlayer.getCurrentTime() : 0) -
          r.watch.room_position_seconds);
        if((r.watch.status === "playing" && state === 2) ||
           (r.watch.status === "paused" && state === 1) ||
           (r.watch.status === "playing" && drift > 4))
          ytSeekPlay(r.watch);
      }
      if(r.watch.countdown_seconds_left > 0 &&
         r.watch.countdown_seconds_left <= 0.6)
        watchControl("play", r.watch.position_seconds);
    }
  }catch(e){}
}, 2000);

/* Floating partner camera. Video goes straight between the two
   phones. Aanvi only passes the setup notes. Camera starts only
   when a person taps it on. Nothing records. */
let camStream = null, camPc = null, camSeq = 0, camOfferSent = false,
    camIceQueue = [], camPartnerSeen = false;
const camPeer = (() => {
  let id = sessionStorage.getItem("aanviCamPeer");
  if(!id){ id = "p" + Math.random().toString(36).slice(2, 12);
    sessionStorage.setItem("aanviCamPeer", id); }
  return id;
})();
function camSay(text){ const el = $("#camStatus");
  if(el) el.textContent = text; }
async function camSignal(kind, payload){
  try{ await api("/api/near", {action:"cam_signal", peer:camPeer,
    kind, payload:payload || null}); }catch(e){}
}
function camMakePc(){
  if(camPc) return camPc;
  camPc = new RTCPeerConnection({iceServers:[
    {urls:"stun:stun.l.google.com:19302"}]});
  camStream.getTracks().forEach(t => camPc.addTrack(t, camStream));
  camPc.ontrack = e => {
    const v = $("#camPartner");
    if(v && e.streams[0]){ v.srcObject = e.streams[0];
      v.play().catch(() => {});
      $("#camWait").hidden = true; camPartnerSeen = true;
      camSay("You can see each other. Drag the small screen anywhere."); }
  };
  camPc.onicecandidate = e => {
    if(e.candidate) camSignal("ice", e.candidate.toJSON()); };
  camPc.onconnectionstatechange = () => {
    if(camPc && ["failed", "disconnected"].includes(
        camPc.connectionState))
      camSay("Camera link dropped. Tap End, then See each other again.");
  };
  return camPc;
}
async function camFlushIce(){
  while(camIceQueue.length && camPc && camPc.remoteDescription){
    try{ await camPc.addIceCandidate(camIceQueue.shift()); }
    catch(e){}
  }
}
async function camHandle(sig){
  if(!camStream){
    if(sig.kind === "ready")
      camSay("Your partner is waiting on camera. Tap See each other.");
    return;
  }
  if(sig.kind === "ready"){
    /* One side offers. The smaller id goes first, so no clash. */
    if(camPeer < sig.from && !camOfferSent){
      camOfferSent = true;
      const pc = camMakePc();
      const offer = await pc.createOffer();
      await pc.setLocalDescription(offer);
      camSignal("offer", pc.localDescription.toJSON());
    }
  } else if(sig.kind === "offer"){
    const pc = camMakePc();
    await pc.setRemoteDescription(sig.payload);
    await camFlushIce();
    const answer = await pc.createAnswer();
    await pc.setLocalDescription(answer);
    camSignal("answer", pc.localDescription.toJSON());
  } else if(sig.kind === "answer"){
    if(camPc){ await camPc.setRemoteDescription(sig.payload);
      await camFlushIce(); }
  } else if(sig.kind === "ice"){
    if(camPc && camPc.remoteDescription){
      try{ await camPc.addIceCandidate(sig.payload); }catch(e){}
    } else camIceQueue.push(sig.payload);
  } else if(sig.kind === "bye"){
    camPartnerSeen = false;
    const v = $("#camPartner"); if(v) v.srcObject = null;
    $("#camWait").hidden = false;
    camSay("Your partner turned the camera off.");
    if(camPc){ camPc.close(); camPc = null; }
    camOfferSent = false; camIceQueue = [];
  }
}
let camPollCount = 0;
setInterval(async () => {
  if(document.hidden || !$("#panel-near") ||
     !$("#panel-near").classList.contains("active")) return;
  camPollCount += 1;
  /* Keep saying ready until the partner joins, in case the first
     note arrived before they tapped the camera on. */
  if(camStream && !camPartnerSeen && camPollCount % 3 === 0)
    camSignal("ready");
  try{
    const r = await api("/api/near", {action:"cam_poll",
      peer:camPeer, since:camSeq});
    camSeq = r.seq;
    for(const sig of r.signals) await camHandle(sig);
  }catch(e){}
}, 1500);
async function camStart(){
  if(camStream){ camStop(true); return; }
  if(!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia){
    camSay("Camera needs the secure Aanvi link on this phone.");
    return;
  }
  try{
    camStream = await navigator.mediaDevices.getUserMedia({
      video:{facingMode:"user", width:{ideal:640},
             height:{ideal:480}},
      audio:{echoCancellation:true, noiseSuppression:true}});
  }catch(e){
    camSay("Camera stayed off. Allow camera access, then tap again.");
    return;
  }
  $("#camFloat").hidden = false;
  $("#camWait").hidden = false;
  $("#camSelf").srcObject = camStream;
  $("#wCam").textContent = "📷 Camera on";
  camSay("Camera on. Your partner taps See each other too.");
  camSignal("ready");
}
function camStop(tellPartner){
  if(tellPartner) camSignal("bye");
  if(camPc){ camPc.close(); camPc = null; }
  if(camStream){ camStream.getTracks().forEach(t => t.stop());
    camStream = null; }
  camOfferSent = false; camIceQueue = []; camPartnerSeen = false;
  $("#camFloat").hidden = true;
  $("#camSelf").srcObject = null;
  $("#camPartner").srcObject = null;
  const b = $("#wCam"); if(b) b.textContent = "📷 See each other";
  camSay("");
}
$("#wCam").onclick = camStart;
$("#wCamFs").onclick = camStart;
$("#camHangup").onclick = () => camStop(true);
$("#camMute").onclick = e => {
  if(!camStream) return;
  const track = camStream.getAudioTracks()[0]; if(!track) return;
  track.enabled = !track.enabled;
  e.target.textContent = track.enabled ? "Mute" : "Unmute";
};
$("#camToggle").onclick = e => {
  if(!camStream) return;
  const track = camStream.getVideoTracks()[0]; if(!track) return;
  track.enabled = !track.enabled;
  e.target.textContent = track.enabled ? "Camera off" : "Camera on";
};
/* Drag the floating screen where it feels right. */
(() => {
  const box = $("#camFloat"); let drag = null;
  box.addEventListener("pointerdown", e => {
    if(e.target.closest("button")) return;
    const r = box.getBoundingClientRect();
    drag = {x:e.clientX - r.left, y:e.clientY - r.top};
    box.setPointerCapture(e.pointerId);
  });
  box.addEventListener("pointermove", e => {
    if(!drag) return;
    const stage = $("#wStage").getBoundingClientRect();
    const x = Math.min(Math.max(0, e.clientX - stage.left - drag.x),
                       stage.width - box.offsetWidth);
    const y = Math.min(Math.max(0, e.clientY - stage.top - drag.y),
                       stage.height - box.offsetHeight);
    box.style.left = x + "px"; box.style.top = y + "px";
    box.style.right = "auto";
  });
  box.addEventListener("pointerup", () => { drag = null; });
})();

async function nearTimeline(){
  const r = await api("/api/near", {action:"state"});
  renderNear(r.near);
  if(typeof renderNearLinks === "function") renderNearLinks(r.links);
  if(typeof showNearJoin === "function") showNearJoin();
  if(r.wyr) $("#wyrOut").innerHTML = "Would you rather: <b>" + esc(r.wyr[0]) +
    "</b>: or <b>" + esc(r.wyr[1]) + "</b>?";
  if(r.idea && !$("#dIdeaOut").textContent) $("#dIdeaOut").textContent = r.idea;
}
async function nearDo(body, okHtml){
  try{
    const r = await api("/api/near", body);
    if(r.shared === false)
      nearMsg(`<span class="tag bad">not shared</span> ${esc(nPerson())} needs to say yes first: flip the consent switch together.`);
    else if(okHtml) nearMsg(okHtml);
    if(r.near) renderNear(r.near);
    return r;
  }catch(e){ nearMsg('<span class="err">' + esc(e.message) + "</span>"); }
}
$("#nConsent").onchange = async e => {
  await api("/api/near", {action:"consent", person:nPerson(), ok:e.target.checked});
  nearMsg(e.target.checked ? "Consent on. Everything below is yours together."
                           : "Consent off. Sharing is paused.");
  nearTimeline();
};
/* partner invite: create link, copy/share; partner joins explicitly */
let nearInviteUrl = "";
function renderNearLinks(links){
  if(!links) return;
  const bits = [];
  if(links.joined) bits.push(`💞 You joined <b>${esc(links.joined.owner)}</b>'s NEAR as ${esc(links.joined.partner_name)}. <button class="mini" id="nLeave">Leave</button>`);
  (links.members || []).forEach(m => bits.push(
    `💞 <b>${esc(m.partner_name)}</b> (${esc(m.member)}) shares this NEAR with you. <button class="mini" data-near-revoke="${esc(m.member)}">Remove</button>`));
  (links.pending || []).forEach(p => bits.push(
    `<span class="muted small">Invite for ${esc(p.partner_name)} is waiting: it works once, for 7 days.</span> <button class="mini" id="nInviteCancel">Cancel invite</button>`));
  $("#nLinks").innerHTML = bits.join("<br>");
  document.querySelectorAll("[data-near-revoke]").forEach(b => b.onclick = async () => {
    const r = await api("/api/near", {action:"invite_revoke", member:b.dataset.nearRevoke});
    renderNearLinks(r.links); renderNear(r.near);
    nearMsg("Removed. Sharing with them is off."); });
  const leave = $("#nLeave"), cancel = $("#nInviteCancel");
  if(leave) leave.onclick = async () => {
    const r = await api("/api/near", {action:"invite_revoke"});
    renderNearLinks(r.links); nearTimeline();
    nearMsg("You left that NEAR space."); };
  if(cancel) cancel.onclick = async () => {
    const r = await api("/api/near", {action:"invite_revoke"});
    renderNearLinks(r.links); nearMsg("Invite cancelled."); };
}
$("#nInvite").onclick = async () => {
  try{
    const r = await api("/api/near", {action:"invite_create", person:nPerson()});
    nearInviteUrl = location.origin + "/?near_invite=" +
      encodeURIComponent(r.invite.code) + "#near";
    const box = $("#nInviteLink");
    box.value = nearInviteUrl; box.hidden = false;
    $("#nInviteCopy").hidden = false;
    $("#nInviteShare").hidden = !navigator.share;
    renderNearLinks(r.links);
    nearMsg(`Send this link to ${esc(r.invite.partner_name)}: WhatsApp, anything. They make their profile, tap Join, and this NEAR is yours together. Works once, for 7 days.`);
  }catch(e){ nearMsg('<span class="err">' + esc(e.message) + "</span>"); }
};
$("#nInviteCopy").onclick = async () => {
  try{ await navigator.clipboard.writeText(nearInviteUrl);
    nearMsg("Link copied 💌"); }
  catch(e){ $("#nInviteLink").select(); nearMsg("Copy the link above."); }
};
$("#nInviteShare").onclick = () => navigator.share({
  title:"Join my NEAR on Aanvi",
  text:"I made us a NEAR space on Aanvi: dates, films, games, just us. Open this, make your profile, tap Join:",
  url:nearInviteUrl}).catch(() => {});
function nearInviteFromUrl(){
  const code = new URLSearchParams(location.search).get("near_invite") ||
    sessionStorage.getItem("aanvi-near-invite");
  if(code) sessionStorage.setItem("aanvi-near-invite", code);
  return code;
}
function showNearJoin(){
  const code = nearInviteFromUrl();
  const box = $("#nJoin");
  if(!code){ box.hidden = true; return; }
  box.hidden = false;
  box.innerHTML = `💌 <b>You were invited to a NEAR space.</b> ` +
    `Make your profile first if you haven't, then join: nothing is shared until you tap. ` +
    `<button class="primary" id="nJoinGo">Join our NEAR</button>`;
  $("#nJoinGo").onclick = async () => {
    try{
      const r = await api("/api/near", {action:"invite_accept", code});
      sessionStorage.removeItem("aanvi-near-invite");
      history.replaceState(null, "", location.pathname + "#near");
      box.hidden = true;
      $("#nPerson").value = r.joined.partner_name;
      renderNearLinks(r.links); renderNear(r.near);
      nearMsg(`💞 You're in: this NEAR is yours and ${esc(r.joined.owner)}'s together.`);
    }catch(e){ nearMsg('<span class="err">' + esc(e.message) + "</span>"); }
  };
}
showNearJoin();
$("#nShare").onclick = () => nearDo({action:"share", person:nPerson(),
  kind:$("#nKind").value, text:$("#nText").value}, "Shared 💞");
$("#dIdea").onclick = async () => {
  const r = await api("/api/near", {action:"date_idea",
    mood:$("#dMood").value, seed:++ideaSeed + Date.now() % 97});
  $("#dIdeaOut").textContent = r.idea;
  if(!$("#dTitle").value) $("#dTitle").value = r.idea.split(",")[0];
};
$("#dPlan").onclick = async () => {
  if(!$("#dWhen").value){ nearMsg("Pick a date and time first."); return; }
  const r = await nearDo({action:"plan_date", person:nPerson(),
    title:$("#dTitle").value || $("#dIdeaOut").textContent,
    when:$("#dWhen").value, idea:$("#dIdeaOut").textContent,
    city_a:$("#dCityA").value, city_b:$("#dCityB").value,
    offset_hours:Number($("#dOffset").value) || 0});
  if(r && r.date){
    nearMsg(`💞 Date planned: <b>${esc(r.date.title)}</b>: ${esc(r.date.when.replace("T"," "))}` +
      (r.date.city_b ? ` your time, ${esc(r.date.when_other.replace("T"," "))} in ${esc(r.date.city_b)}.` : "."));
    await api("/api/reminders", {action:"add",
      text:"Date with " + nPerson() + ": " + r.date.title,
      remind_at:r.date.when}).catch(() => {});
  }
};
$("#mAdd").onclick = async () => {
  const r = await nearDo({action:"movie_add", person:nPerson(),
    title:$("#mTitle").value, link:$("#mLink").value});
  if(r && r.movie){ $("#mTitle").value = ""; $("#mLink").value = "";
    nearMsg("🎬 Added to your queue. Vote for tonight's pick."); }
};
$("#mPick").onclick = async () => {
  const r = await api("/api/near", {action:"movie_pick"});
  show($("#mOut"), r.pick
    ? `🍿 Tonight: <b>${esc(r.pick.title)}</b>. Both open it, count down on call, press play on zero.` +
      (r.pick.link ? ` <button class="mini" id="mPickOpen">Open film</button>` : "")
    : "Queue is empty: add a film first.");
  const open = $("#mPickOpen");
  if(open) open.onclick = () => startWatch(r.pick.title, r.pick.link);
  renderNear(r.near);
};
$("#pSave").onclick = async () => {
  const r = await nearDo({action:"prompt_answer", person:nPerson(),
    answer:$("#pAnswer").value});
  if(r && r.entry){ $("#pAnswer").value = "";
    nearMsg("💬 Answer shared. Their turn: same question, their words."); }
};
$("#wyrNext").onclick = async () => {
  const r = await api("/api/near", {action:"state"});
  const deck = [["Beach sunrise","Mountain sunset"],["Cook together","Order the same food"],
    ["One long call weekly","Little calls every day"],["Travel somewhere new","Return to a favourite place"],
    ["Watch a film","Play a game"],["Handwritten letters","Voice notes"],
    ["City lights","Quiet village"],["Dance in the kitchen","Sing in the car"]];
  const pair = deck[(++wyrSeed + Date.now()) % deck.length];
  $("#wyrOut").innerHTML = "Would you rather: <b>" + esc(pair[0]) +
    "</b>: or <b>" + esc(pair[1]) + "</b>?";
};
const wordChain = {last:"", used:new Set(), score:0};
$("#wcGo").onclick = () => {
  const word = $("#wcWord").value.trim().toLowerCase();
  if(!/^[a-z]+$/.test(word)){ $("#wcOut").textContent = "One word, letters only."; return; }
  if(wordChain.used.has(word)){ $("#wcOut").textContent = "Already used: new word!"; return; }
  if(wordChain.last && word[0] !== wordChain.last.slice(-1)){
    $("#wcOut").innerHTML = `Needs to start with <b>${esc(wordChain.last.slice(-1).toUpperCase())}</b> (from ${esc(wordChain.last)}).`;
    return;
  }
  wordChain.used.add(word); wordChain.last = word; wordChain.score++;
  $("#wcWord").value = "";
  $("#wcOut").innerHTML = `✓ <b>${esc(word)}</b> · chain ${wordChain.score} · next starts with <b>${esc(word.slice(-1).toUpperCase())}</b>. Other person's turn.`;
};
$("#wcWord").addEventListener("keydown", e => { if(e.key === "Enter") $("#wcGo").click(); });
$("#gCreate").onclick = async () => {
  const questions = $("#gQuestions").value.split("\n").map(line => {
    const [question, answer] = line.split("=").map(x => (x || "").trim());
    return {question, answer};
  }).filter(q => q.question && q.answer);
  const r = await nearDo({action:"game_create", person:nPerson(),
    name:$("#gName").value, questions});
  if(r && r.game) nearMsg("🎮 Game created: <b>" + esc(r.game.name) + "</b>. Tap Play together.");
};
function playGame(game){
  if(!game) return;
  let index = 0, score = 0;
  const box = $("#gPlay");
  const ask = () => {
    if(index >= game.questions.length){
      box.innerHTML = `🏆 <b>${esc(game.name)}</b>: ${score}/${game.questions.length}. ` +
        (score === game.questions.length ? "Perfect: you really know each other." : "Rematch?");
      api("/api/near", {action:"game_score", id:game.id, score})
        .then(r => renderNear(r.near)).catch(() => {});
      return;
    }
    const q = game.questions[index];
    box.innerHTML = `<b>${esc(game.name)}</b> · ${index + 1}/${game.questions.length}<br>${esc(q.question)}
      <div class="row"><input id="gGuess" aria-label="Your guess" placeholder="Your guess">
      <button class="primary" id="gGuessGo">Answer</button></div><div id="gGuessOut"></div>`;
    $("#gGuessGo").onclick = () => {
      const guess = $("#gGuess").value.trim().toLowerCase();
      const right = guess === q.answer.trim().toLowerCase();
      if(right) score++;
      $("#gGuessOut").innerHTML = right ? "✓ Yes!" :
        "Not quite: it was <b>" + esc(q.answer) + "</b>.";
      index++; setTimeout(ask, 1100);
    };
    $("#gGuess").focus();
  };
  ask();
}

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
   <p class="muted small">Use your bank PDF. Scans cannot be read yet.</p></div>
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
    "<details><summary>Extra number check</summary>" +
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
    a.href = URL.createObjectURL(blob); a.download = "money check report.md"; a.click();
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
  <p class="muted small">Unknown words are skipped.</p>
  <h3 style="margin-top:16px">Add your own word</h3>
  <div class="row"><input id="wWord" aria-label="Your word" placeholder="Heimweh"><input id="wMeaning" aria-label="What it means" placeholder="homesickness">
  <button id="wAdd">Save word</button></div>
  <p class="muted small">Your words are saved.</p></div>
 <div class="card"><h3>Meanings</h3><div class="out" id="wOut"></div></div>
</div>`;
$("#wGo").onclick = async () => { try{
  const r = await api("/api/worldlens", {text:$("#wText").value});
  const entries = Object.entries(r.glossary);
  const yours = Object.entries(r.your_words || {});
  show($("#wOut"), (entries.length ? "<table>" + entries.map(([k,v]) => `<tr><td>${esc(k)}</td><td>${esc(v)}</td></tr>`).join("") + "</table>" : "Aanvi doesn't know those words yet: add your own on the left.")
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
<div class="card" style="margin-bottom:16px"><h3>What do you want to buy?</h3>
 <div class="row"><input id="bQuery" aria-label="What do you want to buy" placeholder="e.g. wireless earbuds" style="flex:1">
 <button class="primary" id="bSearch">Search shops</button></div>
 <p class="muted small">Ranked by delivered total. Check the shop before paying.</p>
 <div class="out" id="bSearchOut" role="status" aria-live="polite"></div></div>
<div class="grid">
 <div class="card"><h3>Offers you already have</h3>
  <table id="bTable"><tr><th>Shop</th><th>Price €</th><th>Delivery €</th><th>How many</th><th>Rating</th><th></th></tr>
  ${offerRow("CheapSticker", 39.99, 12.99, 4.1)}${offerRow("HonestPrice", 47.50, 0, 4.8)}${offerRow("MiddleMart", 44.00, 4.99, 4.5)}</table>
  <div class="row"><button class="primary" id="bGo">Show true prices</button><button id="bAdd">Add another shop</button></div></div>
 <div class="card"><h3>Best first</h3><div class="out" id="bOut"></div></div>
</div>`;
async function buywiseSearch(){
  const q = $("#bQuery").value.trim();
  if(!q){ show($("#bSearchOut"), "Type what you want to buy first."); return; }
  show($("#bSearchOut"), "Searching shops for <b>" + esc(q) + "</b>…");
  try{
    const r = await api("/api/buywise", {action:"search", query:q});
    const money = o => o.currency + " " + o.total.toFixed(2);
    let html = "";
    if(r.offers && r.offers.length){
      html += "<table><tr><th>#</th><th>Shop</th><th>Price</th><th>Delivery</th><th>You pay</th><th></th></tr>" +
        r.offers.map((o,i) => `<tr><td>${i+1}</td><td><a href="${esc(o.url)}" target="_blank" rel="noopener">${esc(o.name)}</a><div class="muted small">${esc(o.title)}</div></td><td>${o.currency} ${o.price.toFixed(2)}</td><td>${o.shipping_known ? (o.shipping === 0 ? "free" : o.currency + " " + o.shipping.toFixed(2)) : "not stated"}</td><td><b>${money(o)}</b>${o.shipping_known ? "" : ' <span class="muted small">+ delivery</span>'}</td><td>${i === 0 ? '<span class="tag ok">best</span>' + (o.saves_vs_worst > 0 ? ` <span class="muted small">saves ${o.currency} ${o.saves_vs_worst.toFixed(2)}</span>` : "") : ""}</td></tr>`).join("") + "</table>";
    } else {
      html += "<p>No priced offers found yet: try simpler words.</p>";
    }
    if(r.unpriced && r.unpriced.length){
      html += "<h3 style='margin-top:12px'>Shops without a price in search</h3>" +
        r.unpriced.map(o => `<p><a href="${esc(o.url)}" target="_blank" rel="noopener">${esc(o.name)}</a> <span class="muted small">${esc(o.title)}</span></p>`).join("");
    }
    html += `<p class="muted small">${esc(r.note || "")}</p>`;
    show($("#bSearchOut"), html);
  }catch(e){ fail($("#bSearchOut"), e); }
}
$("#bSearch").onclick = buywiseSearch;
$("#bQuery").addEventListener("keydown", e => { if(e.key === "Enter") buywiseSearch(); });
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
 <p class="muted small">Connect once. Read only. Disconnect deletes your key.</p>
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
    `<label>Redirect address to paste</label>
     <div class="row" style="margin-top:0"><input id="redir-${a.id}" readonly value="${esc(redirect)}">
     <button data-copy="redir-${a.id}">Copy</button></div>
     <label>First code it gives you</label>
     <input id="cid-${a.id}" autocomplete="off" placeholder="paste here">
     ${a.secret_required ? `<label>Second code it gives you</label>
     <input id="csec-${a.id}" type="password" autocomplete="off" placeholder="paste here">` : ""}
     <div class="row"><button class="primary" data-app-save="${a.id}">Save and sign in</button></div>
     <p class="muted small">One time setup. Codes stay here.</p>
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
      show($("#appsOut"), `<span class="tag ok">connected</span> ${esc(a.name)}${r.account ? " · " + esc(r.account) : ""}: welcome in.`);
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

/* ---------- LEARN: any language, basic to expert ---------- */
$("#body-learn").innerHTML = `
<div class="card" style="margin-bottom:16px"><h3>🗣 Learn by talking <span>she teaches, you speak</span></h3>
 <div class="row" style="margin-top:0">
  <select id="learnLang" aria-label="Language" style="max-width:200px"></select>
  <select id="learnLevel" aria-label="Level" style="max-width:220px">
   <option value="basic">Basic · A1</option><option value="elementary">Elementary · A2</option>
   <option value="intermediate">Intermediate · B1</option><option value="upper">Upper · B2</option>
   <option value="advanced">Advanced · C1</option><option value="expert">Expert · C2</option></select>
  <select id="learnGoal" aria-label="Goal" style="max-width:180px">
   <option>travel</option><option>work</option><option>exam</option>
   <option>partner/family</option><option>fun</option></select>
  <button class="primary" id="learnSetup">Start learning</button></div>
 <p class="muted small" id="learnProgress"></p>
 <div class="out" id="learnPath"></div></div>
<div class="grid">
 <div class="card"><h3>Today's lesson <span>listen · repeat · answer</span></h3>
  <div class="row" style="margin-top:0"><select id="learnUnit" aria-label="Unit" style="flex:1"></select>
  <button id="learnLessonGo">Open lesson</button></div>
  <div class="out" id="learnLesson" style="margin-top:10px"></div>
  <div class="row"><button class="primary" id="learnComplete">Lesson done ✓</button>
  <button id="learnVocab">Add phrases to flashcards</button>
  <button id="learnBrain">🧠 Rich lesson with my brain</button></div>
  <div class="out" id="learnBrainOut" style="margin-top:10px"></div></div>
 <div class="card"><h3>Talk practice <span>roleplay out loud</span></h3>
  <label>Scenario</label><select id="roleplayPick"></select>
  <div class="out" id="roleplayOut" style="margin-top:10px"></div>
  <div class="row"><button class="primary" id="roleplayGo">Start roleplay</button>
  <button id="learnTalk">🎙 Talk with Aanvi</button></div>
  <h3 style="margin-top:16px">Find my level</h3>
  <div class="out" id="placementOut"></div>
  <div class="row"><button id="placementGo">Set my level from answers</button></div>
  <p class="muted small">Placement is a guide, not an exam.</p></div>
</div>`;
let learnData = null, currentLesson = null;
function speakIn(text, lang){ unlockSpeech(); queueSpeech(text, null, lang); }
function renderLearn(data){
  if(!data) return; learnData = data;
  const state = data.learn;
  $("#learnLang").innerHTML = data.languages.map(l =>
    `<option value="${l.code}" ${l.code === state.language ? "selected" : ""}>${esc(l.name)}</option>`).join("");
  $("#learnLevel").value = state.level;
  $("#learnGoal").value = state.goal;
  $("#learnProgress").innerHTML =
    `🔥 ${state.streak || 0}-day streak · ⭐ ${state.xp || 0} XP · ` +
    `${state.lessons_done || 0} lesson(s) · ~${state.words || 0} words · ` +
    `goal: ${esc(state.goal)}`;
  $("#learnPath").innerHTML = "<b>" + esc(data.curriculum.language) +
    " · " + esc(data.curriculum.cefr) + "</b>: " + esc(data.curriculum.focus) +
    "<ul class='clean'>" + data.curriculum.units.map((unit,i) =>
      `<li>${i + 1}. <b>${esc(unit.title)}</b> <span class="muted small">${esc(unit.talk)}</span></li>`).join("") + "</ul>";
  $("#learnUnit").innerHTML = data.curriculum.units.map((unit,i) =>
    `<option value="${i}">${i + 1}. ${esc(unit.title)}</option>`).join("");
  $("#roleplayPick").innerHTML = Object.entries(data.roleplays).map(([key, text]) =>
    `<option value="${key}">${esc(key)}: ${esc(text.slice(0, 60))}…</option>`).join("");
  $("#placementOut").innerHTML = data.placement_questions.map((q,i) =>
    `<label class="switch" style="display:flex;margin:6px 0"><input type="checkbox" id="place-${i}"><span class="track"></span> ${esc(q)}</label>`).join("");
}
async function refreshLearn(){
  try{ renderLearn(await api("/api/learn", {action:"state"})); }
  catch(e){ fail($("#learnPath"), e); }
}
$("#learnSetup").onclick = async () => {
  await api("/api/learn", {action:"setup", language:$("#learnLang").value,
    level:$("#learnLevel").value, goal:$("#learnGoal").value});
  refreshLearn(); openLesson();
};
async function openLesson(){
  const r = await api("/api/learn", {action:"lesson",
    unit:Number($("#learnUnit").value || 0)});
  currentLesson = r.lesson;
  const lang = r.lesson.code;
  $("#learnLesson").innerHTML =
    `<b>${esc(r.lesson.unit)}</b> <span class="muted small">${esc(r.lesson.language)} · ${esc(r.lesson.cefr)}</span>` +
    (r.lesson.phrases.length ? "<ul class='clean'>" + r.lesson.phrases.map((p,i) =>
      `<li><b>${esc(p.phrase)}</b><br><span class="muted small">${esc(p.meaning)} · say: ${esc(p.say)}</span>
       <div class="row"><button class="mini" data-learn-say="${i}">🔊 Hear it</button>
       <button class="mini" data-learn-repeat="${i}">🎙 Repeat + check</button>
       <span class="muted small" id="learn-check-${i}"></span></div></li>`).join("") + "</ul>"
      : "<p>" + esc(r.lesson.honest) + "</p>") +
    `<p>${esc(r.lesson.talk_prompt)}</p>
     <p class="muted small">Grammar bite: ${esc(r.lesson.grammar_bite)}</p>
     <p class="muted small">${esc(r.lesson.honest)}</p>`;
  document.querySelectorAll("[data-learn-say]").forEach(b => b.onclick = () =>
    speakIn(currentLesson.phrases[Number(b.dataset.learnSay)].phrase, lang));
  document.querySelectorAll("[data-learn-repeat]").forEach(b => b.onclick = () => {
    const index = Number(b.dataset.learnRepeat);
    const expected = currentLesson.phrases[index].phrase;
    const out = $("#learn-check-" + index);
    const mic = requestMicrophone();
    out.textContent = "Listening…";
    listenOnce(mic, lang, {
      onTranscribing:() => { out.textContent = "Hearing you…"; }})
    .then(async said => {
      const r = await api("/api/learn", {action:"check", expected, said});
      out.textContent = "Heard: " + said + ": " + r.check.verdict;
    })
    .catch(e => { out.textContent = e.message; });
  });
}
$("#learnLessonGo").onclick = openLesson;
$("#learnComplete").onclick = async () => {
  const r = await api("/api/learn", {action:"complete", xp:20, words:5});
  show($("#learnBrainOut"), "⭐ Lesson done. Streak " + r.learn.streak +
    " day(s), " + r.learn.xp + " XP. Same time tomorrow?");
  refreshLearn();
};
$("#learnVocab").onclick = async () => {
  const r = await api("/api/learn", {action:"vocab_to_flashcards"});
  show($("#learnBrainOut"), "Added " + r.added + " phrase(s) to STUDY flashcards.");
};
$("#learnBrain").onclick = async () => {
  show($("#learnBrainOut"), "Asking your brain to teach…");
  try{
    const r = await api("/api/learn", {action:"brain_lesson",
      topic: currentLesson ? currentLesson.unit : "daily conversation"});
    show($("#learnBrainOut"), esc(r.brain_lesson.reply) +
      `<br><span class="muted small">${esc(r.brain_lesson.brain)} · est. $${r.brain_lesson.est_cost_usd}</span>`);
  }catch(e){ fail($("#learnBrainOut"), e); }
};
$("#roleplayGo").onclick = () => {
  const scenario = $("#roleplayPick").value;
  const text = learnData ? learnData.roleplays[scenario] : "";
  show($("#roleplayOut"), "<b>" + esc(scenario) + ":</b> " + esc(text) +
    "<br>Tap Talk with Aanvi and say: “Roleplay " + esc(scenario) +
    " in " + esc(learnData ? learnData.curriculum.language : "my language") +
    ", correct me gently.”");
};
$("#learnTalk").onclick = () => { const mic = requestMicrophone(); select("aanvi"); startLiveWithMic(mic); };
$("#placementGo").onclick = async () => {
  const answers = learnData.placement_questions.map((_,i) =>
    $("#place-" + i).checked);
  const r = await api("/api/learn", {action:"placement", answers});
  show($("#placementOut"), "Starting level: <b>" + esc(r.placement.level) +
    " (" + esc(r.placement.cefr) + ")</b>. " + esc(r.placement.note));
  refreshLearn();
};

/* ---------- STUDY: student / research / professor ---------- */
$("#body-study").innerHTML = `
<div class="card" style="margin-bottom:16px"><h3>🎓 Study mode</h3>
 <div class="row" style="margin-top:0" role="group" aria-label="Study mode">
  <button data-study-mode="student">🎒 Student</button>
  <button data-study-mode="research">🔬 Research</button>
  <button data-study-mode="professor">🧑‍🏫 Professor</button></div>
 <p class="muted small" id="studyIntegrity">She helps you learn. She never writes work to submit.</p>
 <details><summary>AI use disclosure helper</summary>
 <p class="muted small" id="studyDisclosure"></p>
 <div class="row"><button id="disclosureCopy">Copy disclosure</button></div></details></div>

<div class="grid" style="margin-bottom:16px">
 <div class="card"><h3>📤 Your study material <span>upload once, finish early</span></h3>
  <div class="drop" id="materialDrop" role="button" tabindex="0" aria-label="Upload study material">
    <b>Drop your notes here</b><br>PDF, DOCX, PPTX, TXT, Markdown or CSV · or click to choose
    <div class="file" id="materialFileName"></div></div>
  <input type="file" id="materialFile" accept=".pdf,.docx,.pptx,.txt,.md,.markdown,.csv" hidden>
  <div class="row"><label style="margin:0">Subject <input id="materialSubject" placeholder="Biology" style="width:130px;display:inline-block"></label>
  <label style="margin:0">Finish in days <input id="materialDays" type="number" value="7" min="1" max="90" style="width:75px;display:inline-block"></label>
  <label style="margin:0">Minutes/day <input id="materialMinutes" type="number" value="50" min="10" max="480" style="width:80px;display:inline-block"></label></div>
  <details><summary>Or paste your notes</summary>
   <label>Title</label><input id="materialTitle" placeholder="Cell biology notes">
   <textarea id="materialText" placeholder="Paste lecture notes, a chapter, or your own summary here"></textarea>
   <div class="row"><button class="primary" id="materialPasteGo">Use these notes</button></div></details>
  <p class="muted small">Built only from your material. Scans need OCR.</p>
  <div class="out" id="materialOut">No material yet: upload notes and she will make the plan.</div></div>
 <div class="card"><h3>🗣 Language progress <span>how your learning is going</span></h3>
  <div class="out" id="languageProgressOut">Loading your language progress…</div>
  <div class="row"><button id="languageProgressGo">Refresh progress</button>
  <button id="languageLearnGo">Open LEARN</button></div>
  <h3 style="margin-top:16px">Question me on this material</h3>
  <div class="row" style="margin-top:0"><select id="materialPick" aria-label="Study material" style="flex:1"></select></div>
  <div class="row"><button class="primary" id="materialDoneGo">I am done studying</button>
  <button id="materialRetestGo">Retest weak parts</button>
  <button id="materialQuizGo">Start material quiz</button>
  <button id="materialPaperGo">Make question paper</button>
  <button id="materialPlanGo">Rebuild finish early plan</button></div>
  <p class="muted small">Say it or tap it. Test uses your material only.</p>
  <div class="out" id="materialQuizOut" style="margin-top:10px"></div>
  <div class="out" id="materialPaperOut" style="margin-top:10px"></div>
  <h3 style="margin-top:16px">🌐 Latest on this topic</h3>
  <p class="muted small">Your material stays apart from web sources.</p>
  <label>Topic <span class="muted small">leave blank to use your material</span></label>
  <input id="latestTopic" placeholder="Photosynthesis research">
  <div class="row"><button class="primary" id="materialLatestGo">Bring me up to date</button>
  <button id="assignmentLatestGo">Latest for my assignment</button></div>
  <div class="out" id="latestOut" style="margin-top:10px" aria-live="polite">Tap once. She checks the web and shows dates and links.</div></div>
</div>
<div class="card" style="margin-bottom:16px"><h3>🗓 Study planner <span>your week, streamlined</span></h3>
 <div class="out" id="plannerOut"></div>
 <div class="row"><input id="sessionTitle" aria-label="Study session" placeholder="Group study / office hours" style="flex:1">
 <input type="datetime-local" id="sessionWhen" aria-label="Session time">
 <button class="primary" id="sessionAdd">Add session + reminder</button></div>
 <div class="row"><input id="meetLink" aria-label="Google Meet link" placeholder="https://meet.google.com/… your Meet link" style="flex:1">
 <button id="meetSave">Save Meet link</button>
 <a href="https://meet.google.com/new" target="_blank" rel="noopener"><button type="button">New Meet ↗</button></a>
 <button id="meetJoin">Join Meet</button></div>
 <div class="row"><a href="/api/study/download?format=ics"><button type="button">⬇ Export calendar (.ics)</button></a>
 <button id="syncReminders">Sync assignments → reminders</button>
 <span class="muted small" id="plannerMsg">Export or add sessions to your calendar.</span></div></div>
<div class="grid">
 <div class="card"><h3>📚 Assignments <span>broken into doable steps</span></h3>
  <label>Title</label><input id="asTitle" placeholder="History essay">
  <label>Subject or topic</label><input id="asSubject" placeholder="Modern history">
  <label class="row" style="align-items:center"><input type="checkbox" id="asLatest" checked style="width:auto"> Add latest web sources</label>
  <div class="row"><select id="asKind" aria-label="Kind">
   <option>essay</option><option>exam</option><option>presentation</option>
   <option>lab</option><option>project</option></select>
  <input type="date" id="asDue" aria-label="Due date">
  <button class="primary" id="asAdd">Plan it</button></div>
  <div class="out" id="asList" style="margin-top:10px"></div>
  <h3 style="margin-top:16px">Self prep plan</h3>
  <div class="row"><label style="margin:0">Days <input id="planDays" type="number" value="7" min="1" max="90" style="width:80px;display:inline-block"></label>
  <label style="margin:0">Minutes/day <input id="planMins" type="number" value="50" min="10" max="480" style="width:90px;display:inline-block"></label>
  <button id="planGo">Make my plan</button></div>
  <div class="out" id="planOut" style="margin-top:10px"></div></div>
 <div class="card"><h3>🃏 Flashcards <span>spaced repetition, honest recall</span></h3>
  <label>One card per line: Question = Answer</label>
  <textarea id="fcText" placeholder="Capital of Nepal? = Kathmandu&#10;The **mitochondria** makes energy in the cell"></textarea>
  <div class="row"><button class="primary" id="fcAdd">Make flashcards</button></div>
  <div class="out" id="fcOut" style="margin-top:10px"></div>
  <h3 style="margin-top:16px">Due today</h3><div class="out" id="fcDue"></div>
  <h3 style="margin-top:16px">⚡ Quiz me <span>from your flashcards</span></h3>
  <div class="row"><button class="primary" id="quizGo">Start quiz</button>
  <span class="muted small" id="quizScore"></span></div>
  <div class="out" id="quizOut" style="margin-top:10px"></div></div>
 <div class="card"><h3>📖 Citations <span>formatted, never invented</span></h3>
  <div class="row" style="margin-top:0"><select id="citeStyle" aria-label="Style">
   <option value="apa">APA</option><option value="mla">MLA</option>
   <option value="chicago">Chicago</option><option value="harvard">Harvard</option></select></div>
  <label>Author</label><input id="citeAuthor" placeholder="Jane Smith">
  <div class="row"><input id="citeYear" aria-label="Year" placeholder="2024" style="max-width:110px">
  <input id="citeTitle" aria-label="Title" placeholder="Title of the work"></div>
  <label>Journal / publisher / site</label><input id="citeSource">
  <label>Link (optional)</label><input id="citeUrl" placeholder="https://…">
  <label>Your notes (research log)</label>
  <textarea id="citeNotes" placeholder="What this source actually says, and how you will use it"></textarea>
  <div class="row"><button class="primary" id="citeGo">Format + log source</button></div>
  <div class="out" id="citeOut" style="margin-top:10px"></div>
  <h3 style="margin-top:16px">Source log</h3><div class="out" id="sourceList"></div></div>
 <div class="card"><h3>📊 Presentation / doc <span>prepared in the background</span></h3>
  <p class="muted small">Give a prompt. Download slides or a doc.</p>
  <label>Prompt</label><input id="deckPrompt" placeholder="Photosynthesis for first years">
  <div class="row"><label style="margin:0">Slides <input id="deckSlides" type="number" value="8" min="4" max="20" style="width:80px;display:inline-block"></label>
  <button class="primary" id="deckGo">Prepare in background</button></div>
  <div class="out" id="deckJobs" style="margin-top:10px"></div>
  <h3 style="margin-top:16px">Professor tools</h3>
  <label>Lesson topic</label><input id="lessonTopic" placeholder="Supply and demand">
  <div class="row"><button id="lessonGo">Lesson plan</button></div>
  <label>Rubric criteria: one per line</label>
  <textarea id="rubricText" placeholder="Argument&#10;Evidence&#10;Citations"></textarea>
  <div class="row"><button id="rubricGo">Build rubric</button></div>
  <div class="out" id="profOut" style="margin-top:10px"></div></div>
</div>`;
let studyState = null;
function renderStudy(data){
  if(!data || !data.study) return;
  studyState = data.study;
  $("#studyIntegrity").textContent = data.integrity || "";
  renderMaterials();
  if(data.language_progress) renderLanguageProgress(data.language_progress);
  $("#studyDisclosure").textContent = data.disclosure || "";
  
let materialQuizState = {items:[], index:0, answers:{}, materialId:null};
function currentMaterial(){
  const id = Number($("#materialPick").value || 0);
  const materials = (studyState && studyState.materials) || [];
  return materials.find(m => m.id === id) || materials[materials.length - 1] || null;
}
function renderLanguageProgress(progress){
  if(!progress) return;
  $("#languageProgressOut").innerHTML =
    `<b>${esc(progress.language)} · ${esc(progress.cefr)}</b>: ${esc(progress.focus)}<br>` +
    `🔥 ${progress.streak}-day streak · ⭐ ${progress.xp} XP · ${progress.lessons_done} lesson(s) · ~${progress.words} words<br>` +
    `🃏 ${progress.flashcards} language card(s) · ${progress.cards_due} due · ${progress.cards_mastered} mastered<br>` +
    `<b>${esc(progress.verdict)}</b><br>Next: ${esc(progress.next_step)}` +
    (progress.recent_quiz_percents && progress.recent_quiz_percents.length ?
      `<br><span class="muted small">Recent material quizzes: ${progress.recent_quiz_percents.map(x => x + "%").join(" · ")}</span>` : "") +
    `<br><span class="muted small">${esc(progress.honest)}</span>`;
}
function renderMaterials(){
  const materials = (studyState && studyState.materials) || [];
  const pick = $("#materialPick");
  const previous = pick.value;
  pick.innerHTML = materials.length ? materials.map(m =>
    `<option value="${m.id}">${esc(m.title)} · ${m.words} words</option>`).join("")
    : `<option value="">Upload material first</option>`;
  if(materials.some(m => String(m.id) === previous)) pick.value = previous;
  else if(materials.length) pick.value = String(materials[materials.length - 1].id);
  const material = currentMaterial();
  if(!material){
    $("#materialOut").textContent = "No material yet: upload notes and she will make the plan.";
    return;
  }
  const plan = material.plan || {};
  const loop = material.study_loop || {};
  const retestButton = $("#materialRetestGo");
  if(retestButton) retestButton.disabled = !(loop.weak_sections || []).length;
  $("#materialOut").innerHTML =
    `<b>${esc(material.title)}</b> <span class="muted small">${esc(material.filename)} · ${material.words} words · ${material.sections.length} section(s) · ~${material.reading_minutes} min read · ${material.flashcards_made || 0} flashcards made</span><br>` +
    `<span class="muted small">Sections: ${material.sections.map(x => esc(x.title)).join(" · ")}</span><br>` +
    `<span class="muted small">Key terms: ${esc((material.key_terms || []).slice(0, 12).join(", "))}</span>` +
    ((loop.weak_sections || []).length ?
      `<br><b>Study again:</b> ${esc(loop.weak_sections.join(", "))}` :
      loop.status === "strong" ? `<br><b>Strong.</b> Last test ${loop.last_percent}%.` : "") +
    (plan.sessions ? `<h4>Finish early plan</h4><p class="muted small">Finish learning by <b>${esc(plan.finish_learning_by)}</b>; exam ready by <b>${esc(plan.exam_ready_by)}</b>. ${esc(plan.note || "")}</p><ul class="clean">` +
      plan.sessions.map(session => `<li class="taskrow"><input type="checkbox" class="tick" data-material-session="${session.id}" ${session.done ? "checked" : ""} aria-label="Plan day done"><span class="grow ${session.done ? "done" : ""}"><b>Day ${session.day} · ${esc(session.date)}</b> · ${session.minutes}m · ${esc(session.kind)}<br>${esc(session.focus)}</span></li>`).join("") + "</ul>" : "");
  document.querySelectorAll("[data-material-session]").forEach(box => box.onchange = async () => {
    const r = await api("/api/study", {action:"material_plan_done", id:material.id,
      session:Number(box.dataset.materialSession), done:box.checked});
    renderStudy({study:r.study, integrity:$("#studyIntegrity").textContent,
                 disclosure:$("#studyDisclosure").textContent});
  });
}
async function materialUpload(file){
  if(!file) return;
  $("#materialFileName").textContent = file.name;
  show($("#materialOut"), "Reading " + esc(file.name) + " and making your finish early plan…");
  try{
    const q = new URLSearchParams({filename:file.name,
      subject:$("#materialSubject").value, days:$("#materialDays").value,
      minutes:$("#materialMinutes").value});
    const r = await fetch("/api/study/upload?" + q,
      {method:"POST", headers:{"Content-Type":file.type || "application/octet-stream"}, body:file});
    const data = await r.json().catch(() => ({}));
    if(!r.ok) throw new Error(data.error || ("HTTP " + r.status));
    renderStudy({study:data.study, language_progress:data.language_progress,
      integrity:$("#studyIntegrity").textContent,
      disclosure:$("#studyDisclosure").textContent});
    $("#materialPick").value = String(data.material.id); renderMaterials();
  }catch(e){ fail($("#materialOut"), e); }
}
const materialDrop = $("#materialDrop"), materialFile = $("#materialFile");
materialDrop.onclick = () => materialFile.click();
materialDrop.onkeydown = e => { if(e.key === "Enter" || e.key === " ") materialFile.click(); };
materialFile.onchange = () => materialUpload(materialFile.files[0]);
["dragenter","dragover"].forEach(ev => materialDrop.addEventListener(ev, e => { e.preventDefault(); materialDrop.classList.add("over"); }));
["dragleave","drop"].forEach(ev => materialDrop.addEventListener(ev, e => { e.preventDefault(); materialDrop.classList.remove("over"); }));
materialDrop.addEventListener("drop", e => materialUpload(e.dataTransfer.files[0]));
$("#materialPasteGo").onclick = async () => {
  try{
    const title = $("#materialTitle").value.trim() || "pasted notes";
    const r = await api("/api/study", {action:"material_text",
      filename:title + ".txt", text:$("#materialText").value,
      subject:$("#materialSubject").value,
      days:Number($("#materialDays").value), minutes:Number($("#materialMinutes").value)});
    renderStudy({study:r.study, integrity:$("#studyIntegrity").textContent,
                 disclosure:$("#studyDisclosure").textContent});
    $("#materialPick").value = String(r.material.id); renderMaterials();
  }catch(e){ fail($("#materialOut"), e); }
};
$("#materialPick").onchange = renderMaterials;
$("#materialPlanGo").onclick = async () => {
  const material = currentMaterial(); if(!material) return;
  const r = await api("/api/study", {action:"material_plan", id:material.id,
    days:Number($("#materialDays").value), minutes:Number($("#materialMinutes").value)});
  renderStudy({study:r.study, integrity:$("#studyIntegrity").textContent,
               disclosure:$("#studyDisclosure").textContent});
};
function askMaterialQuiz(){
  const {items, index} = materialQuizState;
  if(index >= items.length){
    api("/api/study", {action:"material_quiz_score",
      id:materialQuizState.materialId, answers:materialQuizState.answers})
      .then(r => {
        const plan = r.result.restudy_plan || [];
        $("#materialQuizOut").innerHTML =
          `🏆 Score: <b>${r.result.score}/${r.result.of} (${r.result.percent}%)</b><br>` +
          (r.result.strong ? "<b>Strong.</b> No weak parts.<br>" :
            "Study again: <b>" + esc(r.result.weak_sections.join(", ")) + "</b><br>") +
          esc(r.result.next_step) +
          (plan.length ? "<h4>Your study again plan</h4>" + plan.map(item =>
            `<div><b>${esc(item.section)}</b> · ${item.minutes} min<ul class="clean">` +
            item.steps.map(step => `<li>${esc(step)}</li>`).join("") +
            "</ul></div>").join("") +
            `<div class="row"><button class="primary" id="materialRetestNow">Retest weak parts</button></div>` : "") +
          "<ul class='clean'>" +
          r.result.rows.map(row => `<li>${row.right ? "✓" : "✕"} ${esc(row.section)}: answer: <b>${esc(row.answer)}</b><br><span class="muted small">${esc(row.explain)}</span></li>`).join("") + "</ul>";
        const retestNow = $("#materialRetestNow");
        if(retestNow) retestNow.onclick = () => startMaterialTest("material_retest");
        renderLanguageProgress(r.language_progress);
        renderStudy({study:r.study, integrity:$("#studyIntegrity").textContent,
                     disclosure:$("#studyDisclosure").textContent});
      }).catch(e => fail($("#materialQuizOut"), e));
    return;
  }
  const q = items[index];
  const modeLabel = materialQuizState.mode === "retest" ? "Retest weak parts" :
    materialQuizState.mode === "done" ? "Done studying test" : "Material quiz";
  $("#materialQuizOut").innerHTML =
    `<b>${esc(modeLabel)} · ${index + 1}/${items.length} · ${esc(q.section)}</b><br>${esc(q.front)}` +
    `<div class="row">${q.choices.map(choice =>
      `<button data-material-choice="${esc(choice)}">${esc(choice)}</button>`).join("")}</div>`;
  document.querySelectorAll("[data-material-choice]").forEach(b => b.onclick = () => {
    materialQuizState.answers[q.id] = b.dataset.materialChoice;
    materialQuizState.index++;
    askMaterialQuiz();
  });
}
async function startMaterialTest(action){
  const material = currentMaterial();
  if(!material){ $("#materialQuizOut").textContent = "Upload material first."; return; }
  try{
    const body = {action, id:material.id};
    if(action === "material_quiz") body.count = 8;
    const r = await api("/api/study", body);
    materialQuizState = {items:r.quiz, index:0, answers:{},
      materialId:material.id, mode:r.mode || action};
    askMaterialQuiz();
  }catch(e){ fail($("#materialQuizOut"), e); }
}
$("#materialDoneGo").onclick = () => startMaterialTest("material_done");
$("#materialRetestGo").onclick = () => startMaterialTest("material_retest");
$("#materialQuizGo").onclick = () => startMaterialTest("material_quiz");
$("#materialPaperGo").onclick = async () => {
  const material = currentMaterial();
  if(!material){ $("#materialPaperOut").textContent = "Upload material first."; return; }
  try{
    const r = await api("/api/study", {action:"material_paper", id:material.id, minutes:60});
    const paper = r.paper;
    $("#materialPaperOut").innerHTML =
      `<b>${esc(paper.title)}</b><br><span class="muted small">${paper.minutes} minutes · ${paper.total_marks} marks · closed book</span>` +
      `<h4>Section A · Choose one</h4><ol>` + paper.section_a.map(q =>
        `<li>${esc(q.front)}<br><span class="muted small">${q.choices.map(esc).join(" · ")}</span></li>`).join("") + "</ol>" +
      `<h4>Section B · Short answers</h4><ol>` + paper.section_b.map(q =>
        `<li>(${q.marks}) ${esc(q.question)}</li>`).join("") + "</ol>" +
      `<h4>Section C · Long answers</h4><ol>` + paper.section_c.map(q =>
        `<li>(${q.marks}) ${esc(q.question)}</li>`).join("") + "</ol>" +
      `<details><summary>Answer key</summary><ol>` +
      paper.section_a.map(q => `<li><b>${esc(q.answer)}</b>: ${esc(q.explain)}</li>`).join("") +
      "</ol></details>" +
      `<div class="row"><a href="/api/study/download?paper=${paper.id}&format=md"><button type="button">⬇ Question paper</button></a>` +
      `<a href="/api/study/download?paper=${paper.id}&answers=1&format=md"><button type="button">⬇ Paper + answer key</button></a></div>` +
      `<p class="muted small">${esc(paper.honest)}</p>`;
    renderStudy({study:r.study, integrity:$("#studyIntegrity").textContent,
                 disclosure:$("#studyDisclosure").textContent});
  }catch(e){ fail($("#materialPaperOut"), e); }
};
function latestSourceHtml(source){
  return `<li><a href="${esc(source.url)}" target="_blank" rel="noopener"><b>${esc(source.title)}</b></a><br>` +
    `<span class="muted small">${esc(source.site)} · ${esc(source.date_label)} · checked ${esc(source.checked_label)}</span>` +
    (source.snippet ? `<br>${esc(source.snippet)}` : "") + `</li>`;
}
window.renderLatest = function renderLatest(latest){
  if(!latest) return;
  const material = latest.from_material || {};
  const support = latest.assignment_support;
  $("#latestOut").innerHTML =
    `<b>${esc(latest.topic)}</b><br><span class="muted small">Checked ${esc(latest.checked_label)}. ${esc(latest.message)}</span>` +
    `<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:14px;margin-top:12px">` +
    `<section><h4>From your material</h4><b>${esc(material.title || "No material uploaded")}</b>` +
    ((material.sections || []).length ? `<br><span class="muted small">${material.sections.map(esc).join(" · ")}</span>` : "") +
    ((material.points || []).length ? "<ul class='clean'>" + material.points.map(point =>
      `<li><b>${esc(point.section)}</b><br>${esc(point.text)}</li>`).join("") + "</ul>"
      : `<p class="muted small">${esc(material.note || "")}</p>`) + `</section>` +
    `<section><h4>Latest from the web</h4>` +
    ((latest.latest_web || []).length ? "<ul class='clean'>" +
      latest.latest_web.map(latestSourceHtml).join("") + "</ul>"
      : `<p>${esc(latest.message)}</p>`) + `</section></div>` +
    ((latest.changed || []).length ? `<h4>What may be new</h4><ul class='clean'>` +
      latest.changed.map(item => `<li><a href="${esc(item.url)}" target="_blank" rel="noopener">${esc(item.title)}</a> ` +
        `<span class="muted small">${esc(item.date_label)}</span><br>${item.reasons.map(esc).join(". ")}. ${esc(item.note)}</li>`).join("") + "</ul>" : "") +
    ((latest.focus || []).length ? `<h4>Focus next</h4><ul class='clean'>` +
      latest.focus.map(item => `<li>${esc(item)}</li>`).join("") + "</ul>" : "") +
    (support ? `<h4>Assignment help</h4><p class="muted small">${esc(support.honesty)}</p>` +
      `<b>Outline</b><ol>` + support.outline.map(item => `<li>${esc(item)}</li>`).join("") + "</ol>" +
      ((support.flags || []).length ? `<b>Check before you finalise</b><ul class='clean'>` +
        support.flags.map(flag => `<li><a href="${esc(flag.url)}" target="_blank" rel="noopener">${esc(flag.title)}</a> ` +
          `<span class="muted small">${esc(flag.date_label)}</span><br>${esc(flag.note)}</li>`).join("") + "</ul>" : "") +
      ((support.citations || []).length ? `<b>Citations to check</b><ul class='clean'>` +
        support.citations.map(item => `<li>${esc(item)}</li>`).join("") + "</ul>" : "") : "") +
    ((latest.quiz || []).length ? `<details><summary>Quick quiz with source labels</summary><ol>` +
      latest.quiz.map(question => `<li><b>${esc(question.source_label)}</b><br>${esc(question.front)}<br>` +
        `<span class="muted small">${question.choices.map(esc).join(" · ")}</span>` +
        (question.url ? `<br><a href="${esc(question.url)}" target="_blank" rel="noopener">Open source</a> <span class="muted small">${esc(question.date_label || "")}</span>` : "") +
        `</li>`).join("") + "</ol></details>" : "") +
    `<p class="muted small">${esc(latest.comparison_note || "")} ${esc(latest.note || "")}</p>`;
};
$("#materialLatestGo").onclick = async () => {
  const material = currentMaterial();
  show($("#latestOut"), "Checking the web now.");
  try{
    const r = await api("/api/study", {action:"material_latest",
      id:material ? material.id : undefined,
      topic:$("#latestTopic").value.trim()});
    renderStudy({study:r.study, integrity:$("#studyIntegrity").textContent,
                 disclosure:$("#studyDisclosure").textContent});
    renderLatest(r.latest);
  }catch(e){ fail($("#latestOut"), e); }
};
$("#assignmentLatestGo").onclick = async () => {
  const assignments = (studyState && studyState.assignments) || [];
  const assignment = assignments[assignments.length - 1];
  show($("#latestOut"), "Checking latest assignment sources.");
  try{
    const r = await api("/api/study", {action:"assignment_latest",
      id:assignment ? assignment.id : undefined,
      topic:$("#latestTopic").value.trim() || $("#asTitle").value.trim(),
      subject:$("#asSubject").value.trim()});
    renderStudy({study:r.study, integrity:$("#studyIntegrity").textContent,
                 disclosure:$("#studyDisclosure").textContent});
    renderLatest(r.latest);
  }catch(e){ fail($("#latestOut"), e); }
};
$("#languageProgressGo").onclick = async () => {
  const r = await api("/api/study", {action:"language_progress"});
  renderLanguageProgress(r.language_progress);
};
$("#languageLearnGo").onclick = () => select("learn");
document.querySelectorAll("[data-study-mode]").forEach(b => {
    const on = b.dataset.studyMode === studyState.mode;
    b.classList.toggle("primary", on);
    b.setAttribute("aria-pressed", on ? "true" : "false");
  });
  $("#asList").innerHTML = studyState.assignments.length ?
    studyState.assignments.map(a => {
      const done = a.done_steps || [];
      return `<div style="margin-bottom:12px"><b>${esc(a.title)}</b>
       <span class="muted small">${esc(a.kind)}${a.due ? " · due " + esc(a.due) : ""} · ${done.length}/${(a.steps||[]).length} steps</span>
       <ul class="clean">${(a.steps||[]).map((step,i) =>
         `<li class="taskrow"><input type="checkbox" class="tick" data-as-step="${a.id}:${i}" ${done.includes(i) ? "checked" : ""} aria-label="Step done">
          <span class="grow ${done.includes(i) ? "done" : ""}">${esc(step)}</span></li>`).join("")}</ul>
       <div class="row"><button class="mini" data-as-latest="${a.id}">Latest sources</button>
       ${a.latest_web ? `<span class="muted small">${(a.latest_web.latest_web || []).length} web source(s) · checked ${esc(a.latest_web.checked_label)}</span>` : ""}</div></div>`;
    }).join("") : "No assignments yet: plan one above.";
  document.querySelectorAll("[data-as-step]").forEach(box => box.onchange = async () => {
    const [id, step] = box.dataset.asStep.split(":").map(Number);
    const r = await api("/api/study", {action:"assignment_step", id, step});
    renderStudy({study:r.study, integrity:$("#studyIntegrity").textContent,
                 disclosure:$("#studyDisclosure").textContent});
  });
  document.querySelectorAll("[data-as-latest]").forEach(button => button.onclick = async () => {
    show($("#latestOut"), "Checking latest assignment sources.");
    try{
      const r = await api("/api/study", {action:"assignment_latest",
        id:Number(button.dataset.asLatest)});
      renderStudy({study:r.study, integrity:$("#studyIntegrity").textContent,
                   disclosure:$("#studyDisclosure").textContent});
      renderLatest(r.latest);
      $("#latestOut").scrollIntoView({behavior:"smooth", block:"center"});
    }catch(e){ fail($("#latestOut"), e); }
  });
  const due = data.due_cards || [];
  $("#fcDue").innerHTML = due.length ? due.map(c =>
    `<div style="margin-bottom:10px"><b>${esc(c.front)}</b>
     <div class="row"><button class="mini" data-fc-show="${c.id}">Show answer</button>
     <span id="fc-back-${c.id}" class="muted"></span></div>
     <div class="row"><button class="mini" data-fc-known="${c.id}">I knew it ✓</button>
     <button class="mini" data-fc-unknown="${c.id}">Not yet</button>
     <span class="muted small">box ${c.box} · reviewed ${c.reviews || 0}</span></div></div>`).join("")
    : "Nothing due. Make cards above, or rest: spacing works.";
  document.querySelectorAll("[data-fc-show]").forEach(b => b.onclick = () => {
    const card = studyState.flashcards.find(c => c.id === Number(b.dataset.fcShow));
    $("#fc-back-" + card.id).textContent = card.back;
  });
  const review = async (id, known) => {
    await api("/api/study", {action:"review", id, known});
    refreshStudy();
  };
  document.querySelectorAll("[data-fc-known]").forEach(b =>
    b.onclick = () => review(Number(b.dataset.fcKnown), true));
  document.querySelectorAll("[data-fc-unknown]").forEach(b =>
    b.onclick = () => review(Number(b.dataset.fcUnknown), false));
  $("#sourceList").innerHTML = studyState.sources.length ?
    "<ul class='clean'>" + studyState.sources.slice().reverse().map(src =>
      `<li>${esc(src.reference || src.title)}
       ${src.url ? `<br><a href="${esc(src.url)}" target="_blank" rel="noopener">Open source</a>` : ""}
       ${src.date_label ? ` <span class="muted small">${esc(src.date_label)}</span>` : ""}
       <br><span class="muted small">credibility ${src.check ? src.check.score + "/" + src.check.of : "?"}: ${esc(src.check ? src.check.verdict : "")}</span></li>`).join("") + "</ul>"
    : "No sources logged yet.";
}
async function refreshPlanner(){
  try{
    const r = await api("/api/study", {action:"planner"});
    if(r.meet_link) $("#meetLink").value = r.meet_link;
    const p = r.planner;
    $("#plannerOut").innerHTML =
      (p.overdue.length ? "<p class='err'>Overdue: " + esc(p.overdue.join(", ")) + "</p>" : "") +
      "<ul class='clean'>" + p.agenda.map(day => {
        const bits = [];
        if(day.assignments.length) bits.push("📚 " + day.assignments.join(", "));
        if(day.cards_due) bits.push("🃏 " + day.cards_due + " card(s) due");
        day.sessions.forEach(sess => bits.push("🎥 " + sess.title + " " +
          String(sess.when).slice(11,16) + (sess.meet ? " · Meet saved" : "")));
        return `<li><b>${esc(day.date)}</b>: ${bits.length ? esc(bits.join(" · ")) : "<span class='muted'>clear</span>"}</li>`;
      }).join("") + "</ul>";
  }catch(e){ fail($("#plannerOut"), e); }
}
$("#sessionAdd").onclick = async () => {
  if(!$("#sessionTitle").value.trim() || !$("#sessionWhen").value){
    $("#plannerMsg").textContent = "Give the session a title and time."; return;
  }
  const r = await api("/api/study", {action:"session",
    title:$("#sessionTitle").value, when:$("#sessionWhen").value,
    meet:$("#meetLink").value});
  $("#plannerMsg").innerHTML = "Session added with a reminder. " +
    `<a href="${esc(r.google_link)}" target="_blank" rel="noopener">Add to Google Calendar ↗</a>`;
  refreshPlanner(); refreshToday().catch(() => {});
};
$("#meetSave").onclick = async () => {
  try{ await api("/api/study", {action:"meet", link:$("#meetLink").value});
       $("#plannerMsg").textContent = "Meet link saved for your sessions."; }
  catch(e){ $("#plannerMsg").textContent = e.message; }
};
$("#meetJoin").onclick = () => {
  const link = $("#meetLink").value.trim();
  if(link) window.open(link, "_blank", "noopener");
  else $("#plannerMsg").textContent = "Paste your Meet link first, or tap New Meet.";
};
$("#syncReminders").onclick = async () => {
  const r = await api("/api/study", {action:"sync_reminders"});
  $("#plannerMsg").textContent = "Synced " + r.synced + " assignment(s) into reminders.";
  refreshToday().catch(() => {});
};
let quizState = {items:[], index:0, score:0};
$("#quizGo").onclick = async () => {
  const r = await api("/api/study", {action:"quiz", count:5});
  quizState = {items:r.quiz, index:0, score:0};
  $("#quizScore").textContent = "";
  if(!r.quiz.length){
    $("#quizOut").textContent = "Make at least 2 flashcards first: the quiz builds itself from them.";
    return;
  }
  askQuiz();
};
function askQuiz(){
  const {items, index, score} = quizState;
  if(index >= items.length){
    $("#quizOut").innerHTML = `🏆 Quiz done: <b>${score}/${items.length}</b>. ` +
      (score === items.length ? "Perfect recall." : "The missed ones return sooner: that is the system working.");
    $("#quizScore").textContent = score + "/" + items.length;
    refreshStudy();
    return;
  }
  const q = items[index];
  $("#quizOut").innerHTML = `<b>${index + 1}/${items.length}.</b> ${esc(q.front)}
    <div class="row">${q.choices.map(choice =>
      `<button data-quiz-choice="${esc(choice)}">${esc(choice)}</button>`).join("")}</div>
    <div id="quizFeedback"></div>`;
  document.querySelectorAll("[data-quiz-choice]").forEach(b => b.onclick = async () => {
    const right = b.dataset.quizChoice === q.answer;
    if(right) quizState.score++;
    $("#quizFeedback").innerHTML = right ? "✓ Correct." :
      "Not quite: <b>" + esc(q.answer) + "</b>.";
    if(q.id) await api("/api/study", {action:"review", id:q.id, known:right}).catch(() => {});
    quizState.index++;
    setTimeout(askQuiz, 1000);
  });
}
async function refreshStudy(){
  try{ renderStudy(await api("/api/study", {action:"state"})); }
  catch(e){ fail($("#asList"), e); }
  refreshDeckJobs().catch(() => {});
  refreshPlanner().catch(() => {});
}
document.querySelectorAll("[data-study-mode]").forEach(b => b.onclick = async () => {
  const r = await api("/api/study", {action:"mode", mode:b.dataset.studyMode});
  renderStudy({study:r.study, integrity:$("#studyIntegrity").textContent,
               disclosure:$("#studyDisclosure").textContent});
});
$("#disclosureCopy").onclick = async () => {
  try{ await navigator.clipboard.writeText($("#studyDisclosure").textContent);
       $("#disclosureCopy").textContent = "Copied ✓"; }catch(e){}
};
$("#asAdd").onclick = async () => {
  if(!$("#asTitle").value.trim()) return;
  const r = await api("/api/study", {action:"assignment",
    title:$("#asTitle").value, subject:$("#asSubject").value,
    kind:$("#asKind").value, due:$("#asDue").value || undefined,
    latest_sources:$("#asLatest").checked});
  $("#asTitle").value = ""; $("#asSubject").value = "";
  await refreshStudy();
  if(r.latest) renderLatest(r.latest);
};
$("#planGo").onclick = async () => {
  const r = await api("/api/study", {action:"plan",
    days:Number($("#planDays").value), minutes:Number($("#planMins").value)});
  $("#planOut").innerHTML = "<ul class='clean'>" + r.plan.map(d =>
    `<li><b>Day ${d.day}</b> · ${d.minutes}m: ${esc(d.focus)}</li>`).join("") + "</ul>";
};
$("#fcAdd").onclick = async () => {
  const r = await api("/api/study", {action:"flashcards", text:$("#fcText").value});
  show($("#fcOut"), "Made <b>" + r.added + "</b> flashcard(s). They return on a spacing schedule.");
  $("#fcText").value = ""; refreshStudy();
};
$("#citeGo").onclick = async () => {
  const fields = {style:$("#citeStyle").value, author:$("#citeAuthor").value,
    year:$("#citeYear").value, title:$("#citeTitle").value,
    source:$("#citeSource").value, url:$("#citeUrl").value,
    notes:$("#citeNotes").value};
  try{
    const cited = await api("/api/study", {action:"cite", ...fields});
    if(fields.title) await api("/api/study", {action:"source", ...fields});
    show($("#citeOut"), esc(cited.citation.reference) +
      "<br><span class='muted small'>In text: " + esc(cited.citation.in_text) + "</span>" +
      (cited.citation.warning ? "<br><span class='err'>" + esc(cited.citation.warning) + "</span>" : ""));
    refreshStudy();
  }catch(e){ fail($("#citeOut"), e); }
};
async function refreshDeckJobs(){
  const r = await api("/api/study", {action:"jobs"});
  $("#deckJobs").innerHTML = r.jobs.length ? "<ul class='clean'>" +
    r.jobs.slice().reverse().map(job => `<li>
     <b>${esc(job.deck_title || job.prompt)}</b>
     <span class="tag ${job.status === "ready" ? "ok" : job.status === "failed" ? "bad" : "warn"}">${esc(job.status)}</span>
     <br><span class="muted small">${esc(job.mode)} · ${job.slide_count || job.slides} slides` +
     (job.deck_source ? " · prepared by " + esc(job.deck_source) : "") +
     (job.est_cost_usd !== null && job.est_cost_usd !== undefined ? " · est. $" + job.est_cost_usd : "") +
     (job.error ? "<br>" + esc(job.error) : "") + "</span>" +
     (job.status === "ready" ? `<div class="row">
       <a href="/api/study/download?id=${job.id}&format=pptx"><button type="button">⬇ PPTX</button></a>
       <a href="/api/study/download?id=${job.id}&format=docx"><button type="button">⬇ DOCX</button></a>
       <a href="/api/study/download?id=${job.id}&format=md"><button type="button">⬇ Markdown</button></a></div>` : "") +
     "</li>").join("") + "</ul>"
    : "Nothing prepared yet: give a prompt above.";
  if(r.jobs.some(job => job.status === "preparing"))
    setTimeout(() => refreshDeckJobs().catch(() => {}), 2500);
}
$("#deckGo").onclick = async () => {
  if(!$("#deckPrompt").value.trim()) return;
  await api("/api/study", {action:"deck", prompt:$("#deckPrompt").value,
    slides:Number($("#deckSlides").value),
    mode: studyState ? studyState.mode : "student"});
  show($("#deckJobs"), "Preparing in the background: keep talking, it will appear here.");
  setTimeout(() => refreshDeckJobs().catch(() => {}), 800);
};
$("#lessonGo").onclick = async () => {
  const r = await api("/api/study", {action:"lesson", topic:$("#lessonTopic").value});
  $("#profOut").innerHTML = "<b>" + esc(r.lesson.topic) + "</b> · " + r.lesson.minutes +
    "m<ul class='clean'>" + r.lesson.steps.map(step => "<li>" + esc(step) + "</li>").join("") + "</ul>";
};
$("#rubricGo").onclick = async () => {
  const criteria = $("#rubricText").value.split("\n").filter(x => x.trim());
  const r = await api("/api/study", {action:"rubric", criteria});
  $("#profOut").innerHTML = "<table><tr><th>Criterion</th>" +
    r.rubric.levels.map(level => "<th>" + esc(level) + "</th>").join("") + "</tr>" +
    r.rubric.rows.map(row => "<tr><td><b>" + esc(row.criterion) + "</b></td>" +
      r.rubric.levels.map(() => "<td class='muted'>describe…</td>").join("") + "</tr>").join("") + "</table>";
};

/* ---------- GROW: auto-expand with review + approval ---------- */
$("#body-grow").innerHTML = `
<div class="grid">
 <div class="card"><h3>🌱 Ask for a new feature</h3>
  <p class="muted small">Try: “I wish you could track water glasses”.</p>
  <div class="row" style="margin-top:0"><input id="growWish" aria-label="Feature wish"
   placeholder="track water glasses every day">
  <button class="primary" id="growAsk">Draft it</button></div>
  <div class="out" id="growOut" style="margin-top:10px"></div>
  <h3 style="margin-top:16px">Grow in your direction</h3>
  <p class="muted small">Ideas from what she knows. You choose.</p>
  <div class="out" id="growSuggest"></div>
  <details><summary>Honest limits</summary><p>Safe recipes only. She never runs her own code. Login, payment and sending stay blocked.</p></details></div>
 <div class="card"><h3>Review before anything installs</h3>
  <div class="out" id="growProposals"></div>
  <h3 style="margin-top:16px">Installed skills</h3>
  <div class="out" id="growSkills"></div></div>
</div>`;
function renderGrow(data){
  if(!data) return;
  const proposals = data.proposals || [];
  $("#growProposals").innerHTML = proposals.length ? "<ul class='clean'>" +
    proposals.slice().reverse().map(p => `<li>
     <b>${esc(p.title)}</b> <span class="tag ${p.status === "installed" ? "ok" : p.status === "rejected" ? "bad" : "warn"}">${esc(p.status.replace("_"," "))}</span>
     <br><span class="muted small">${esc(p.spec)}</span>
     <br><span class="muted small">Sandbox: “${esc(p.sandbox.input)}” → ${esc(p.sandbox.would)} · real data touched: no · ${p.sandbox.passed ? "passed ✓" : "failed"}</span>
     <br><span class="muted small">Permissions: ${esc(p.permissions.join(" · "))}</span>
     ${p.blocked ? `<br><span class="err">${esc(p.blocked_reason)}</span>` : ""}
     ${p.status === "awaiting_review" ? `<div class="row">
       <button class="primary mini" data-grow-install="${p.id}" ${p.blocked ? "disabled" : ""}>Approve + install</button>
       <button class="mini" data-grow-reject="${p.id}">Reject</button></div>` : ""}
     </li>`).join("") + "</ul>"
    : "No proposals yet: ask for a feature on the left.";
  const skills = data.skills || [];
  $("#growSkills").innerHTML = skills.length ? "<ul class='clean'>" + skills.map(k =>
    `<li class="taskrow"><span class="grow">🌱 <b>${esc(k.title)}</b>
     <span class="muted small">say “${esc(k.trigger)} …” · used ${k.uses || 0}</span></span>
     <button class="mini" data-grow-uninstall="${k.id}">Uninstall</button></li>`).join("") + "</ul>"
    : "Nothing installed yet. Approved proposals land here.";
  const suggestions = data.suggestions || [];
  $("#growSuggest").innerHTML = suggestions.length ? "<ul class='clean'>" +
    suggestions.map(x => `<li class="taskrow"><span class="grow"><b>${esc(x.title)}</b>
     <br><span class="muted small">${esc(x.why)}</span></span>
     <button class="mini" data-grow-wish="${esc(x.wish)}">Draft this</button></li>`).join("") + "</ul>"
    : "Talk with Aanvi a little: suggestions grow from that.";
  document.querySelectorAll("[data-grow-install]").forEach(b => b.onclick = async () => {
    try{ const r = await api("/api/grow", {action:"install", id:Number(b.dataset.growInstall)});
      show($("#growOut"), "🌱 Installed: <b>" + esc(r.skill.title) + "</b>: say “" + esc(r.skill.trigger) + " …” anytime.");
      renderState(r.state); refreshGrow();
    }catch(e){ fail($("#growOut"), e); } });
  document.querySelectorAll("[data-grow-reject]").forEach(b => b.onclick = async () => {
    await api("/api/grow", {action:"reject", id:Number(b.dataset.growReject)}); refreshGrow(); });
  document.querySelectorAll("[data-grow-uninstall]").forEach(b => b.onclick = async () => {
    if(!confirm("Uninstall this skill? Your data stays.")) return;
    const r = await api("/api/grow", {action:"uninstall", id:Number(b.dataset.growUninstall)});
    renderState(r.state); refreshGrow(); });
  document.querySelectorAll("[data-grow-wish]").forEach(b => b.onclick = () => {
    $("#growWish").value = b.dataset.growWish; $("#growAsk").click(); });
}
async function refreshGrow(){
  try{ const data = await api("/api/grow", {action:"list"});
       window.__growSuggestions = data.suggestions || [];
       renderGrow(data); }
  catch(e){ fail($("#growProposals"), e); }
}
$("#growAsk").onclick = async () => {
  if(!$("#growWish").value.trim()) return;
  try{
    const r = await api("/api/grow", {action:"request", text:$("#growWish").value});
    $("#growWish").value = "";
    show($("#growOut"), "Drafted and sandbox tested. Review it on the right: nothing installs without your approval." +
      (r.proposal.blocked ? "<br><span class='err'>" + esc(r.proposal.blocked_reason) + "</span>" : ""));
    renderState(r.state); refreshGrow();
  }catch(e){ fail($("#growOut"), e); }
};
$("#growWish").addEventListener("keydown", e => { if(e.key === "Enter") $("#growAsk").click(); });

/* ---------- PROFILE: account, smarter answers, your data ---------- */
$("#body-profile").innerHTML = `
<div class="grid">
 <div class="card"><h3>Your profile <span>private, only on this device</span></h3>
  <label>Username</label><input id="pUser" autocomplete="username" autocapitalize="none" autocorrect="off" spellcheck="false" placeholder="username">
  <label class="switch"><input type="checkbox" id="pRemember" checked><span class="track"></span> Remember my username on this device</label>
  <label>Password (8+ characters)</label><input id="pPass" type="password" autocomplete="current-password">
  <label>Display name</label><input id="pName" placeholder="Your name">
  <label>Your language</label>
  <select id="pLang"><option value="en">English</option><option value="te">Telugu</option>
  <option value="hi">Hindi</option><option value="ne">Nepali</option><option value="de">German</option></select>
  <div class="row"><button class="primary" id="pLogin">Log in</button>
  <button id="pRegister">Create profile</button><button id="pSave">Save changes</button><button id="pLogout">Log out</button></div>
  <label>Status</label><div class="out" id="pOut"></div></div>
 <div class="card"><h3>Smarter answers <span>optional and free</span></h3>
  <div class="out" id="llmOut"></div>
  <p class="muted small">Optional. Without it, she answers from memory.</p>
  <details><summary>How to turn it on</summary>
  <p>Install Ollama from ollama.com, run <span class="mono">ollama pull llama3.2</span>,
  then use <b>Ask smarter</b> in AANVI. LM Studio works too:
  <span class="mono">AANVI_LLM_KIND=openai AANVI_LLM_URL=http://127.0.0.1:1234 python3 server.py</span>.</p></details>
  <h3 style="margin-top:16px">Take your data with you</h3>
  <div class="row"><button class="primary" id="sExport">Download my data</button>
  <label class="switch" style="cursor:pointer"><input type="file" id="sFile" accept=".json,application/json" style="display:none">
  <span class="track"></span> bring my data in</label></div>
  <p class="muted small">One file moves your Aanvi. Nothing is erased.</p>
  <div class="out" id="sOut"></div>
  <h3 style="margin-top:16px">Automatic backup</h3>
  <label class="switch"><input type="checkbox" id="pAutoBackup" checked><span class="track"></span> Automatic backup selected</label>
  <div class="out" id="backupOut">Checking…</div>
  <p class="muted small">Saves itself on create, login and changes.</p>
  <p class="muted small">Encrypted before it leaves. Download weekly too.</p></div>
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
  <p class="muted small">She learns only what you tell her.</p></div>
 <div class="card" style="grid-column:1/-1"><h3>🧠 Her brain <span>behind Aanvi</span></h3>
  <p class="muted small">Use your own API key. subscriptions do not include it. A daily cap stops surprises.</p>
  <div class="row"><label class="switch"><input type="checkbox" id="brainShare" checked><span class="track"></span>
   share what she remembers with the brain</label>
  <label style="margin:0">Daily cap <input id="brainCap" type="number" min="1" max="10000" value="100" style="width:90px;display:inline-block"></label>
  <button id="brainSettings">Save brain settings</button>
  <span class="muted small" id="brainUsage"></span></div>
  <div class="out" id="brainOut" style="margin-top:10px"></div>
  <div class="grid" id="brainGrid" style="margin-top:12px"></div></div>
 <div class="card"><h3>📲 Get Aanvi on your phone <span>no terminal, no code</span></h3>
  <p class="muted small"><b>Have an address?</b> Open it, then install or add to home screen.</p>
  <p class="muted small"><b>Starting fresh?</b> SnapDeploy link comes after live checks.</p>
  <div class="row"><button id="shareAanvi">Share this page</button></div>
  <ol class="install-steps muted small">
   <li>Open the verified link on your phone.</li>
   <li>Create your profile. That is the first screen.</li>
   <li>Install or add to home screen.</li>
  </ol>
  <p class="muted small">Free hosting can sleep and lose files.</p></div>
 <div class="card"><h3>Every device, even offline</h3>
  <p class="muted small">Install on phone or computer. Offline words sync later.</p></div>
 <div class="card"><h3>Siri and Google</h3>
  <p class="muted small">Say one phrase. Aanvi opens on your profile.</p>
  <label>Talk link</label>
  <div class="row"><input id="vaTalk" readonly style="flex:1">
  <button data-copy="vaTalk">Copy</button></div>
  <label>Ask link</label>
  <div class="row"><input id="vaAsk" readonly style="flex:1">
  <button data-copy="vaAsk">Copy</button></div>
  <label>Brief link</label>
  <div class="row"><input id="vaBrief" readonly style="flex:1">
  <button data-copy="vaBrief">Copy</button></div>
  <p class="muted small"><b>Siri.</b> Add the Talk link in Shortcuts.</p>
  <p class="muted small"><b>Ask by voice.</b> Add Dictate Text before the Ask link.</p>
  <p class="muted small"><b>Google.</b> Install Aanvi, then say open Aanvi.</p>
  <div class="out" id="vaOut"></div></div>
</div>`;
/* Siri and Google links for this exact address. */
(function(){
  const base = location.origin;
  const set = (id, value) => { const el = document.getElementById(id);
    if(el) el.value = value; };
  set("vaTalk", base + "/?talk=1");
  set("vaAsk", base + "/?speak=1&ask=");
  set("vaBrief", base + "/?brief=1");
  document.querySelectorAll("[data-copy]").forEach(btn => {
    btn.onclick = async () => {
      const el = document.getElementById(btn.dataset.copy);
      try{ await navigator.clipboard.writeText(el.value); }
      catch(e){ el.select(); document.execCommand("copy"); }
      const out = document.getElementById("vaOut");
      if(out) out.textContent = "Copied. Paste it in your shortcut.";
    };
  });
})();
/* ---------- first open onboarding: profile before homepage ---------- */
let onboardMode = "register";
function onboardChoice(){ try{ return localStorage.getItem("aanvi-onboarding"); }
  catch(e){ return null; } }
function setOnboardChoice(v){ try{
  if(v) localStorage.setItem("aanvi-onboarding", v);
  else localStorage.removeItem("aanvi-onboarding"); }catch(e){} }
function rememberedUsername(){
  try{ const saved = localStorage.getItem("aanvi-username"); if(saved) return saved; }catch(e){}
  const hit = document.cookie.split(";").map(x => x.trim())
    .find(x => x.startsWith("aanvi_username="));
  return hit ? decodeURIComponent(hit.slice("aanvi_username=".length)) : "";
}
function rememberUsername(username, keep){
  /* Username only, on this device only. Password is never stored. */
  try{
    if(keep && username){ localStorage.setItem("aanvi-username", username);
      document.cookie = "aanvi_username=" + encodeURIComponent(username) +
        "; SameSite=Lax; Path=/; Max-Age=7776000"; }
    else if(!keep){ localStorage.removeItem("aanvi-username");
      document.cookie = "aanvi_username=; SameSite=Lax; Path=/; Max-Age=0"; }
  }catch(e){}
}
function autoBackupSelected(){
  try{ return localStorage.getItem("aanvi-auto-backup") !== "0"; }
  catch(e){ return true; }
}
function setAutoBackupSelected(on){
  try{ localStorage.setItem("aanvi-auto-backup", on ? "1" : "0"); }catch(e){}
  const a = $("#oAutoBackup"), b = $("#pAutoBackup");
  if(a) a.checked = on; if(b) b.checked = on;
}
function prefillUsername(){
  const saved = rememberedUsername();
  if(saved){ if(!$("#oUser").value) $("#oUser").value = saved;
             if(!$("#pUser").value) $("#pUser").value = saved; }
}
function showOnboarding(){
  const el = $("#onboarding"); if(!el) return;
  el.hidden = false;
  const first = onboardMode === "register" ? $("#oName") : $("#oUser");
  /* preventScroll: on a phone the scene + title are the first thing
     seen, not a form the page jumped down to. */
  if(first) setTimeout(() => first.focus({preventScroll:true}), 60);
}
function hideOnboarding(){ const el = $("#onboarding"); if(el) el.hidden = true; }
function onboardGate(profile){
  /* Demo previews skip; a logged in profile always skips. A saved
     "profile" choice with no live session is stale (host redeployed
     or session ended): show log in again, never a fake guest home.
     On a hosted address guest is not allowed at all. */
  if(new URLSearchParams(location.search).has("demo")){ hideOnboarding(); return; }
  if(profile){ setOnboardChoice("profile"); hideOnboarding(); return; }
  prefillUsername();
  if(window.__requireAuth){ setOnboardMode("login"); showOnboarding(); return; }
  if(onboardChoice() === "guest"){ hideOnboarding(); return; }
  if(onboardChoice() === "profile") setOnboardMode("login");
  showOnboarding();
}
function setOnboardMode(mode){
  onboardMode = mode;
  const creating = mode === "register";
  $("#onboardCreateFields").hidden = !creating;
  $("#onboardPrefs").hidden = !creating;
  $("#oPass").autocomplete = creating ? "new-password" : "current-password";
  $("#onboardTitle").textContent = creating ? "Hi, I'm Aanvi." : "Welcome back.";
  $("#onboardLede").textContent = creating
    ? "Before we start, make this space yours. It stays private."
    : "Log in and your own space is right where you left it.";
  $("#oSubmit").textContent = creating ? "Create my profile" : "Log in";
  $("#oToggle").textContent = creating
    ? "I already have a profile. Log in" : "New here. Create my profile";
}
$("#oToggle").onclick = () =>
  setOnboardMode(onboardMode === "register" ? "login" : "register");
$("#oGuest").onclick = async () => {
  setOnboardChoice("guest"); hideOnboarding(); select("today");
  const s = await api("/api/state", {}).catch(() => null);
  if(s) renderState(s.state);
};
async function onboardSubmit(){
  const username = $("#oUser").value.trim().toLowerCase();
  const password = $("#oPass").value;
  if(!/^[A-Za-z0-9_.-]{3,32}$/.test(username)){
    show($("#oOut"), '<span class="err">Use 3 to 32 letters, numbers, dots or underscores.</span>');
    $("#oUser").focus(); return;
  }
  if(password.length < 8){
    show($("#oOut"), '<span class="err">Your password needs at least 8 characters.</span>');
    $("#oPass").focus(); return;
  }
  const creating = onboardMode === "register";
  const display = $("#oName").value.trim() || username;
  $("#oSubmit").disabled = true;
  show($("#oOut"), creating ? "Creating your space…" : "Logging you in…");
  try{
    const r = await api("/api/auth", {action:onboardMode, username, password,
      display_name:display, language:$("#oLang").value});
    $("#oPass").value = "";
    rememberUsername(r.profile.username, $("#oRemember").checked);
    setAutoBackupSelected($("#oAutoBackup").checked);
    $("#pUser").value = r.profile.username;
    setOnboardChoice("profile"); hideOnboarding();
    if(creating){
      /* She knows your name and tone from day one: editable in PROFILE. */
      await api("/api/persona", {action:"set", name:display,
        tone:$("#oTone").value}).catch(() => {});
    }
    await refreshProfile(); refreshPersona();
    const s = await api("/api/state", {}).catch(() => null);
    if(s) renderState(s.state);
    nearTimeline().catch(() => {}); loadBrief(false).catch(() => {});
    select("today");
    show($("#pOut"), `Welcome${creating ? "" : " back"}, <b>${esc(r.profile.display_name || r.profile.username)}</b>. This space is yours alone.` +
      (r.backup && !r.backup.on ? `<br><span class="err">${esc(r.backup.warning || "Automatic backup is off on this host.")}</span>` : ""));
  }catch(e){ fail($("#oOut"), e); }
  finally{ $("#oSubmit").disabled = false; }
}
$("#oSubmit").onclick = onboardSubmit;
["oName", "oUser", "oPass"].forEach(id =>
  $("#" + id).addEventListener("keydown", e => {
    if(e.key === "Enter") onboardSubmit(); }));
async function refreshProfile(){
  try{
    const r = await api("/api/auth", {action:"me"});
    window.__profile = r.profile;
    window.__requireAuth = !!r.require_auth;
    window.__backup = r.backup || null;
    onboardGate(r.profile);
    document.documentElement.lang = (r.profile && r.profile.language) || "en";
    if(r.profile){ $("#pUser").value = r.profile.username;
      $("#oUser").value = r.profile.username;
      $("#pName").value = r.profile.display_name || "";
      $("#pLang").value = r.profile.language || "en"; }
    else prefillUsername();
    $("#profilePill").textContent = r.profile
      ? "👤 " + (r.profile.display_name || r.profile.username) : "guest";
    $("#llmPill").innerHTML = r.llm.available
      ? "<b>●</b> smart answers: on"
      : "smart answers: off (optional)";
    show($("#pOut"), r.profile
      ? `Welcome back, <b>${esc(r.profile.display_name || r.profile.username)}</b>. This is your private space.`
      : "You're visiting as a guest. Create a profile to keep your own private space.");
    show($("#llmOut"), r.llm.available
      ? `<span class="tag ok">on</span> Smarter answers are ready${r.llm.model_ready ? "" : ": one small download still needed (see below)"}.`
      : `<span class="tag warn">off</span> Aanvi still works: answers come from what she remembers.`);
    /* Session state reaches every PROFILE card, every time. This is
       what clears a stale "Please log in first" in Her brain after
       logging in, and clears connected brains after logging out. */
    if(typeof refreshBrains === "function") refreshBrains().catch(() => {});
    if(typeof refreshBackup === "function") refreshBackup().catch(() => {});
    if(typeof refreshPersona === "function") refreshPersona().catch(() => {});
    return r;
  }catch(e){ fail($("#pOut"), e); }
}
async function auth(action){
  try{
    const r = await api("/api/auth", {action,
      username:$("#pUser").value.trim().toLowerCase(),
      password:$("#pPass").value, display_name:$("#pName").value,
      language:$("#pLang").value});
    $("#pPass").value = "";
    rememberUsername(r.profile.username, $("#pRemember").checked);
    setAutoBackupSelected(autoBackupSelected());
    $("#oUser").value = r.profile.username;
    setOnboardChoice("profile"); hideOnboarding();
    await refreshProfile();
    const s = await api("/api/state", {}); renderState(s.state);
    nearTimeline().catch(() => {});
    show($("#pOut"), `Welcome, <b>${esc(r.profile.display_name || r.profile.username)}</b>. This space is yours alone.` +
      (r.backup && !r.backup.on ? `<br><span class="err">${esc(r.backup.warning || "Automatic backup is off on this host.")}</span>` : ""));
  }catch(e){ fail($("#pOut"), e); }
}
$("#pLogin").onclick = () => auth("login");
["pUser", "pPass"].forEach(id => $("#" + id).addEventListener("keydown",
  e => { if(e.key === "Enter") auth("login"); }));
prefillUsername();
$("#pRegister").onclick = () => auth("register");
$("#pSave").onclick = async () => { try{
  const r = await api("/api/auth", {action:"update",
    display_name:$("#pName").value, language:$("#pLang").value});
  await refreshProfile();
  show($("#pOut"), "Saved. This page now speaks your language where it can.");
}catch(e){ fail($("#pOut"), e); } };
$("#pLogout").onclick = async () => { await api("/api/auth", {action:"logout"});
  window.__profile = null; $("#brainGrid").innerHTML = "";
  show($("#brainOut"), "Log in to connect Her brain.");
  setOnboardChoice(null); setOnboardMode("login"); prefillUsername();
  await refreshProfile(); const s = await api("/api/state", {}); renderState(s.state); };
$("#sExport").onclick = async () => { try{
  const r = await api("/api/sync", {action:"export"});
  const blob = new Blob([JSON.stringify(r.bundle, null, 2)], {type:"application/json"});
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = "aanvi-sync-" + (r.bundle.profile.username || "guest") + ".json";
  a.click(); URL.revokeObjectURL(a.href);
  try{ localStorage.setItem("aanviLastDownload", String(Date.now())); }catch(e){}
  show($("#sOut"), `Downloaded: ${r.bundle.memories.length} memories and ${r.bundle.tasks.length} tasks. Open this file on any device to continue there.`);
}catch(e){ fail($("#sOut"), e); } };
$("#sFile").onchange = async e => { const f = e.target.files[0]; if(!f) return; try{
  const bundle = JSON.parse(await f.text());
  const r = await api("/api/sync", {action:"import", bundle});
  const added = Object.values(r.imported).reduce((a, b) => a + b, 0);
  show($("#sOut"), `<span class="tag ok">done</span> Added ${added} new ${added === 1 ? "item" : "items"}. Anything already here was left as it was.`);
  const s = await api("/api/state", {}); renderState(s.state);
}catch(err){ fail($("#sOut"), err); } };

async function refreshBackup(){
  const out = $("#backupOut"); if(!out) return;
  let last = 0;
  try{ last = Number(localStorage.getItem("aanviLastDownload") || 0); }catch(e){}
  const stale = !last || Date.now() - last > 7 * 24 * 3600 * 1000;
  try{
    const r = await api("/api/backup", {action:"status"});
    const b = r.backup || {};
    if(b.on && autoBackupSelected() && !b.last_backup_at && !b.pending && window.__profile){
      /* Selected at profile creation: first save happens by itself. */
      api("/api/backup", {action:"now"}).then(() => refreshBackup()).catch(() => {});
    }
    out.innerHTML = (b.on
      ? `<span class="tag ok">on</span> <b>Automatic backup is on.</b> Selected for your profile.` +
        (b.pending ? " Saving now." : b.last_backup_at ? ` Last saved ${esc(new Date(b.last_backup_at * 1000).toLocaleString())}.` : " First save runs by itself.") +
        (b.redeploy_safe ? " Safe across redeploys." : " This host copy is not redeploy safe yet.")
      : `<span class="tag warn">off</span> <b>Automatic backup is selected, host storage is not connected yet.</b> On this free host, a redeploy or restart can erase profiles and everything in them. One operator setup below, then it saves itself forever.` +
        `<details><summary>Operator setup, about 5 minutes</summary><p class="muted small">Create a free Turso database: aanvi-backup.</p><p class="muted small">In SnapDeploy environment set <span class="mono">AANVI_BACKUP_KEY</span>,</p><p class="muted small"><span class="mono">TURSO_DATABASE_URL</span> and <span class="mono">TURSO_AUTH_TOKEN</span>.</p><p class="muted small">Never paste those values in this app or in chat.</p><p class="muted small">Redeploy same container. Log in. It saves itself.</p><p class="muted small">Full guide: docs/BACKUP.md in the repo.</p></details>`)
      + (stale ? `<br><b>Please download your data.</b> Keep that file somewhere safe.` : "");
  }catch(e){
    out.innerHTML = window.__profile
      ? (stale ? "<b>Please download your data.</b> Keep that file somewhere safe." : "Backup status needs your profile.")
      : "Log in first. Backup status shows here after login.";
  }
}
setAutoBackupSelected(autoBackupSelected());
["oAutoBackup", "pAutoBackup"].forEach(id => {
  const el = document.getElementById(id);
  if(el) el.onchange = () => { setAutoBackupSelected(el.checked); refreshBackup(); };
});
refreshBackup();
$("#shareAanvi").onclick = async () => {
  const data = {title:"Aanvi", text:"My personal assistant: tap and talk.",
                url: location.href};
  try{ if(navigator.share) await navigator.share(data);
       else { await navigator.clipboard.writeText(location.href);
              $("#shareAanvi").textContent = "Link copied ✓"; } }
  catch(e){}
};

/* ---------- brains: Claude / ChatGPT / Gemini behind Aanvi ---------- */
async function refreshBrains(){
  try{
    const r = await api("/api/brain", {action:"status"});
    const b = r.brain;
    $("#brainShare").checked = b.share_memories;
    $("#brainCap").value = b.daily_cap;
    $("#brainUsage").textContent = b.asks_today + " smarter ask(s) today · cap " + b.daily_cap +
      (b.active ? " · brain: " + b.active : " · no brain yet (local/memory answers)");
    $("#brainGrid").innerHTML = b.providers.map(p => `<div class="card appcard">
      <div class="apphead"><span class="appicon" aria-hidden="true">${p.icon}</span>
       <h3>${esc(p.name)}</h3>
       ${p.connected ? `<span class="tag ok">connected${b.active === p.id ? " · active brain" : ""}</span>`
                     : `<span class="tag">not connected</span>`}</div>
      <p class="muted small" style="margin:0">${esc(p.cost)}</p>
      ${p.connected ? `<p class="muted small" style="margin:0">Model: ${esc(p.model || p.default_model)}</p>
       <div class="row">${b.active === p.id ? "" : `<button class="primary" data-brain-use="${p.id}">Use this brain</button>`}
       <button data-brain-test="${p.id}">Test</button>
       <button data-brain-disconnect="${p.id}">Disconnect</button></div>`
      : `<label>Your API key <span class="muted">(from <a href="${esc(p.console)}" target="_blank" rel="noopener">their console ↗</a>)</span></label>
       <input id="brain-key-${p.id}" type="password" autocomplete="off" placeholder="paste key: stays on this device">
       <label>Model</label><input id="brain-model-${p.id}" value="${esc(p.default_model)}">
       <div class="row"><button class="primary" data-brain-connect="${p.id}">Connect ${esc(p.name)}</button></div>`}
     </div>`).join("");
    document.querySelectorAll("[data-brain-connect]").forEach(btn => btn.onclick = async () => {
      const id = btn.dataset.brainConnect;
      try{
        await api("/api/brain", {action:"connect", provider:id,
          key:$("#brain-key-" + id).value, model:$("#brain-model-" + id).value});
        show($("#brainOut"), "🧠 Connected and tested. She can listen and answer smarter now.");
        refreshBrains(); refreshProfile();
      }catch(e){ fail($("#brainOut"), e); }
    });
    document.querySelectorAll("[data-brain-use]").forEach(btn => btn.onclick = async () => {
      await api("/api/brain", {action:"select", provider:btn.dataset.brainUse});
      refreshBrains(); refreshProfile();
    });
    document.querySelectorAll("[data-brain-disconnect]").forEach(btn => btn.onclick = async () => {
      if(!confirm("Disconnect this brain? The key is deleted from this device.")) return;
      await api("/api/brain", {action:"disconnect", provider:btn.dataset.brainDisconnect});
      refreshBrains(); refreshProfile();
    });
    document.querySelectorAll("[data-brain-test]").forEach(btn => btn.onclick = async () => {
      show($("#brainOut"), "Asking the brain…");
      try{
        await api("/api/brain", {action:"select", provider:btn.dataset.brainTest});
        const r = await api("/api/brain", {action:"test"});
        show($("#brainOut"), "🧠 " + esc(r.test.brain) + " (" + esc(r.test.model) + "): " +
          esc(r.test.reply) + `<br><span class="muted small">${r.test.tokens_in}+${r.test.tokens_out} tokens · est. $${r.test.est_cost_usd}</span>`);
        refreshBrains();
      }catch(e){ fail($("#brainOut"), e); }
    });
  }catch(e){
    $("#brainGrid").innerHTML = "";
    if(window.__profile) fail($("#brainOut"), e);
    else show($("#brainOut"), "Log in above first. Then Her brain opens here, no refresh needed.");
  }
}
$("#brainSettings").onclick = async () => {
  try{
    await api("/api/brain", {action:"settings",
      share_memories:$("#brainShare").checked,
      daily_cap:Number($("#brainCap").value)});
    show($("#brainOut"), "Brain settings saved.");
    refreshBrains();
  }catch(e){ fail($("#brainOut"), e); }
};

/* ---------- persona: how Aanvi knows you ---------- */
async function refreshPersona(){
  try{
    const r = await api("/api/persona", {action:"get"});
    const p = r.persona;
    $("#perName").value = p.name || ""; $("#perTone").value = p.tone;
    $("#perLength").value = p.length; $("#perMix").value = p.language_mix || "";
    show($("#personaOut"),
      (p.name ? "She calls you <b>" + esc(p.name) + "</b>. " : "She doesn't know your name yet: tell her “call me …”. ") +
      "Tone: <b>" + esc(p.tone) + "</b> · answers: <b>" + esc(p.length) + "</b>" +
      (p.language_mix ? " · mixes in " + esc(p.language_mix) : "") + "<br>" +
      (p.interests.length ? "You often talk about: " + esc(p.interests.join(", ")) + ".<br>" : "") +
      "You've talked " + p.interactions + " time" + (p.interactions === 1 ? "" : "s") +
      (p.first_seen ? " since " + esc(p.first_seen) : "") + "." +
      (p.learned.length ? "<br>Learned: " + esc(p.learned.join("; ")) + "." : ""));
  }catch(e){
    if(window.__profile) fail($("#personaOut"), e);
    else show($("#personaOut"), "Log in first. Then she learns how you like things.");
  }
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
  const buyQ = new URLSearchParams((location.hash.split("?")[1] || "")).get("q");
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
  loadBrief(false).catch(() => {});
  refreshGrow().then(() => {}).catch(() => {});
  refreshBrains().catch(() => {});
  refreshStudy().catch(() => {});
  refreshLearn().catch(() => {});
  loadCaps();
  const bootParams = new URLSearchParams(location.search);
  if(bootParams.has("talk")){
    select("aanvi");
    $("#liveState").textContent = "Tap Start talking: browsers need your tap before the microphone, nobody can skip that.";
    $("#liveStart").focus();
  }
  if(bootParams.has("brief")){ select("today"); loadBrief(true); }
  if(bootParams.has("near_invite")) select("near");
  /* Siri and Google deep links: ?open=study opens one module,
     ?speak=1&ask=words asks and speaks the answer back. */
  const openModule = bootParams.get("open");
  if(openModule && MODULES.some(m => m.id === openModule))
    select(openModule);
  if(start === "buywise" && buyQ){ $("#bQuery").value = buyQ; buywiseSearch(); }
  const askParam = bootParams.get("ask") || bootParams.get("say");
  if(askParam){
    select("aanvi"); $("#aCmd").value = askParam;
    if(bootParams.has("speak")) $("#aSpeak").checked = true;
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
  "name": "Aanvi: your personal assistant",
  "short_name": "Aanvi",
  "description": "Your assistant, your memory, and a second pair of eyes on your money. Free and private.",
  "start_url": "/",
  "scope": "/",
  "display": "standalone",
  "background_color": "#0b0e14",
  "theme_color": "#121724",
  "icons": [
    {"src": "/icon-192.png", "sizes": "192x192", "type": "image/png",
     "purpose": "any"},
    {"src": "/icon-512.png", "sizes": "512x512", "type": "image/png",
     "purpose": "any maskable"},
    {"src": "/icon.svg", "sizes": "any", "type": "image/svg+xml",
     "purpose": "any"}],
  "shortcuts": [
    {"name": "Talk to Aanvi", "url": "/?talk=1",
     "icons": [{"src": "/icon-192.png", "sizes": "192x192"}]},
    {"name": "Daily brief", "url": "/?brief=1",
     "icons": [{"src": "/icon-192.png", "sizes": "192x192"}]},
    {"name": "Ask Aanvi", "url": "/?speak=1&ask=what%20can%20you%20do%3F",
     "icons": [{"src": "/icon-192.png", "sizes": "192x192"}]},
    {"name": "Browser", "url": "/#browser",
     "icons": [{"src": "/icon-192.png", "sizes": "192x192"}]}]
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
const CACHE = "aanvi-shell-v2";
self.addEventListener("install", e => {
  e.waitUntil(caches.open(CACHE).then(c =>
    c.addAll(["/", "/manifest.webmanifest", "/icon.svg",
      "/icon-192.png", "/icon-512.png"])));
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


def icon_png(size=192):
    """Install icon as real PNG bytes, generated (no binary in repo).

    Chrome/Android one tap install requires 192px and 512px PNGs;
    generating them keeps the repo text only and dependency free.
    """
    import struct
    import zlib

    size = 512 if size > 256 else 192
    # Letter A drawn from a tiny bitmap, scaled to the icon.
    glyph = ["01110", "10001", "10001", "11111",
             "10001", "10001", "10001"]
    cell = size // 9
    ox, oy = (size - cell * 5) // 2, (size - cell * 7) // 2
    rows = []
    for y in range(size):
        row = bytearray(b"\x00")
        gy = (y - oy) // cell if oy <= y < oy + cell * 7 else -1
        for x in range(size):
            t = (x + y) / (2 * size)
            r = int(110 + (157 - 110) * t)
            g = int(168 + (123 - 168) * t)
            b = int(254 + (255 - 254) * t)
            gx = (x - ox) // cell if ox <= x < ox + cell * 5 else -1
            if 0 <= gy < 7 and 0 <= gx < 5 and glyph[gy][gx] == "1":
                r = g = b = 255
            row += bytes((r, g, b, 255))
        rows.append(bytes(row))
    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data)
                              & 0xFFFFFFFF))
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size,
                                         8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(b"".join(rows), 6))
            + chunk(b"IEND", b""))
