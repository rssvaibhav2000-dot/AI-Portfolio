# Aanvi Master

Your own Aanvi. 14 ways to help you.

Talk or type in every module. She learns your name, tone and interests.
Your profile keeps your day separate from everyone else.

## Open on your phone

**Open Aanvi Master:** https://aanvi-master-ac7b6.containers.snapdeploy.app/

Live and checked. Health ok. Profile first. All 14 modules.

1. Open the link on your phone.
2. Create your profile. That is the first screen.
3. iPhone: Share, then Add to Home Screen.
4. Android: Install Aanvi, or Add to Home Screen.
5. Tap her icon. Tap Talk. Speak or type.

Free hosting can sleep. Your profile data needs the host to keep its files.
Read [Free cloud](docs/FREE-CLOUD.md) before you rely on a free host.

## Open on your computer

Mac, Windows or Linux. Same link. Same profile first screen.

### Mac

1. Open https://aanvi-master-ac7b6.containers.snapdeploy.app/ in Safari or Chrome.
2. Create your profile. That is the first screen.
3. Safari: File, then Add to Dock, if offered.
4. Chrome: Install Aanvi, if offered.
5. Open her from the Dock. Tap Talk. Speak or type.

### Windows

1. Open https://aanvi-master-ac7b6.containers.snapdeploy.app/ in Chrome or Edge.
2. Create your profile. That is the first screen.
3. Click Install Aanvi in the address bar, if offered.
4. Pin her to the taskbar or Start menu.
5. Open her from there. Tap Talk. Speak or type.

### Linux

1. Open https://aanvi-master-ac7b6.containers.snapdeploy.app/ in Chrome or Chromium.
2. Create your profile. That is the first screen.
3. Click Install Aanvi in the address bar, if offered.
4. Pin her to your dock or app menu.
5. Open her from there. Tap Talk. Speak or type.

### Run her fully on your computer

Mac and Linux:

```bash
git clone https://github.com/rssvaibhav2000-dot/AI-Portfolio.git
cd AI-Portfolio
python3 server.py
```

Windows:

1. Install Python from python.org.
2. Tick Add Python to PATH while installing.
3. Clone this repo, or download the ZIP and unzip it.
4. Open the folder in PowerShell or Command Prompt.
5. Run:

```powershell
py server.py
```

Then open http://127.0.0.1:8765 and create your profile.
Keep that window open while you use her.

## Public repo, who can change what

Anyone can view this repo, download it and fork their own copy.
Only Vaibhav and people he invites can change this original repo.
Only Vaibhav can change the deployed app.
Your profile, tasks and memories change your data only. They do not
change the code for anyone else.

## Licence

PolyForm Noncommercial License 1.0.0. See [LICENSE](LICENSE).

In plain words: use it for yourself. Install it, change it and
share it for personal and other noncommercial use.

Do not sell it. Do not use it for business or make money from it.
That needs written permission from Sai Sri Vaibhav first.

## See her first

Real screens from the running app. Login first. Then all 14 modules.

| Login | TODAY | AANVI |
|---|---|---|
| ![Login](docs/preview/00-login.svg) | ![TODAY](docs/preview/01-today.svg) | ![AANVI](docs/preview/02-aanvi.svg) |
| **BROWSER** | **GLANCE** | **NEAR** |
| ![BROWSER](docs/preview/03-browser.svg) | ![GLANCE](docs/preview/04-glance.svg) | ![NEAR](docs/preview/05-near.svg) |
| **FINTRACE** | **WORLDLENS** | **BUYWISE** |
| ![FINTRACE](docs/preview/06-fintrace.svg) | ![WORLDLENS](docs/preview/07-worldlens.svg) | ![BUYWISE](docs/preview/08-buywise.svg) |
| **OVERLAY** | **APPS** | **LEARN** |
| ![OVERLAY](docs/preview/09-overlay.svg) | ![APPS](docs/preview/10-apps.svg) | ![LEARN](docs/preview/11-learn.svg) |
| **STUDY** | **GROW** | **PROFILE** |
| ![STUDY](docs/preview/12-study.svg) | ![GROW](docs/preview/13-grow.svg) | ![PROFILE](docs/preview/14-profile.svg) |

## Try the demo (2 minutes)

1. **No code:** open https://aanvi-master-ac7b6.containers.snapdeploy.app/ then install on your phone.
2. **Local:** `python3 server.py`, open http://127.0.0.1:8765,
   click **Try with sample data** (or open `/?demo`).
3. Talk: tap **Talk to Aanvi** and say *"remind me to call mum
   tomorrow at 5pm"*, *"daily brief"*, *"open youtube.com"*,
   *"watch example.com every 60 minutes for tickets"*,
   *"teach me German"*, *"I wish you could track water glasses"*.

## Docs

- [Home screen, browser, background checks, NEAR](docs/HOME-SCREEN-AND-BROWSER.md)
- [Siri and Google Assistant](docs/SIRI-AND-GOOGLE-ASSISTANT.md)
- [What Aanvi can do](docs/WHAT-AANVI-CAN-DO.md)
- [Connect your apps](docs/CONNECT-YOUR-APPS.md)
- [Due payments: Gmail bills + bank handoff](docs/DUE-PAYMENTS.md)
- [Offline and every device](docs/OFFLINE-AND-DEVICES.md)
- [Free cloud, honestly](docs/FREE-CLOUD.md)
- [CV bullets](docs/CV-BULLETS.md) · [Job search expansion](docs/JOB-SEARCH-EXPANSION.md)

## Run (for developers)
```bash
git clone https://github.com/rssvaibhav2000-dot/AI-Portfolio.git
cd AI-Portfolio
python3 server.py   # then open http://127.0.0.1:8765
```

The browser UI opens on **TODAY**, talk-first: one big **Talk to
Aanvi** button, the **daily brief**, **reminders** with times and
snooze, install button, tasks, approvals and search-everything —
with a toggle for each module: **AANVI, BROWSER, GLANCE, NEAR,
FINTRACE, WORLDLENS, BUYWISE, OVERLAY, APPS, PROFILE**. Every panel is wired to the real local
code below. Click **Try with sample data** to see it populated.
She is personal from day one, not generic: say `call me …`,
`keep answers short`, `be playful`, `mix in Telugu` and she learns
your name, tone, answer length, language mix and interests, greets
you by name, and answers warmly when you are tired, sad or stressed
(emotion also shapes her speaking voice: pace, pitch and pauses,
with a voice picker in PROFILE). PROFILE → **How Aanvi knows you**
shows everything learned — change it or erase it anytime; it travels
inside your data file. Install her like an app on every device
(PWA), offline words queue and sync when you return — see
[docs/OFFLINE-AND-DEVICES.md](docs/OFFLINE-AND-DEVICES.md), and
[docs/FREE-CLOUD.md](docs/FREE-CLOUD.md) for the free always-on
route (Oracle Always Free + Tailscale) with honest limits of
sleeping free tiers. No premium anything, ever.
**She knows what she can do.** Ask *"what can you do?"* — typed, tapped on TODAY, or out loud — and Aanvi spells out every module with examples and honest limits, from one capability registry (`aanvi/capabilities.py`) that also feeds the capability cards in the AANVI tab, a connected brain's prompt and [docs/WHAT-AANVI-CAN-DO.md](docs/WHAT-AANVI-CAN-DO.md), so she never invents a feature. Ask about one part too: *"what can STUDY do?"*
**Every module through Aanvi, one history per module.** You never switch screens to use a capability: *"teach me Spanish"* (LEARN), *"compare prices: Shop A 100 + 5 shipping, Shop B 90 + 20"* (BUYWISE), *"check amounts 10, 10, 5000"* (FINTRACE), *"share with Partner: …"*, *"plan date: …"*, *"add movie …"* (NEAR), *"quiz me"*, *"make a ppt about …"* (STUDY), *"show my mail"* (APPS), *"show overlay"*, *"my profile"* — she does it in that module and answers right there. Whichever door you used, asking her or the module's own screen, the action is recorded in that module's history (newest first, marked *via Aanvi* or *direct*), shown at the bottom of its screen, by asking *"history in near"* (any module), and carried in your sync file. Screens stay for detail; Aanvi is the front door.
**Due payments** live on TODAY: scan Gmail (read-only) for bills, paste one, or tell her *"I owe City Power €84.20 due tomorrow"* — totals, overdue flags and the daily brief keep them in sight. **Approve** prepares a bank handoff sheet to check and type into your own bank app; Aanvi never links your bank, stores credentials or a full IBAN, or moves money. See [docs/DUE-PAYMENTS.md](docs/DUE-PAYMENTS.md).
**Talk with Aanvi** is a live voice conversation: tap Start
talking, speak naturally, she listens (with live transcript),
answers in an emotional voice, does the action — task, memory,
list, today — and keeps listening until you say stop. Premium
glass UI, animated presence orb, chat bubbles; typing still works
everywhere she talks.
**BROWSER** is the web inside Aanvi (address/search, back/forward,
saved pages, remember-page) plus **background checks**: say
`watch example.com every 60 minutes for tickets` and she re-reads
that public page alone on schedule, remembers what she finds and
puts it in your brief — read-only rails, no login/forms/CAPTCHA/
buying, anything consequential waits for your OK. Checks run
where her server runs; a sleeping Mac or closed phone app means
they sleep too. See
[docs/HOME-SCREEN-AND-BROWSER.md](docs/HOME-SCREEN-AND-BROWSER.md).
**GROW** is auto-expand with a seatbelt: ask for a missing
feature ("I wish you could track water glasses"), Aanvi drafts a
proposal, sandbox-tests it without touching your data, and
installs nothing until you review and approve. Installed skills
are declarative recipes (trigger + one safe action), never code
she wrote and runs alone; login/payment/sending wishes are marked
blocked and explained. Suggestions grow from what she has learned
about you. Without a local LLM the drafting is honest
pattern-matching; with one, answers get richer but the rule stays.
**Her brain** (PROFILE) connects Claude, ChatGPT, Gemini, Groq or
OpenRouter behind Aanvi with your own API key: **Ask smarter**
answers through it in her voice, knowing you (memory-sharing is a
toggle), with token count, estimated cost and a daily cap. Honest
cost: API billing is separate from ChatGPT Plus / Claude Pro /
Gemini Advanced; small models are fractions of a cent per ask
(Dec 2026 rates in the UI), Gemini/Groq/OpenRouter have free
routes, and local Ollama stays free and private.
**STUDY** is student / research / professor mode: upload
PDF/DOCX/PPTX/TXT/Markdown material for a dated finish early plan.
Study it, then say or tap **I am done studying**. Aanvi tests you
from that material only, scores each part, names the weak parts,
gives a short study again plan for those parts only, then retests
them until they are strong. Timed question papers and language
progress sit beside it. Tap **Bring me up to date** or say it:
Aanvi checks free public web sources for the material topic or a
typed topic, shows **From your material** apart from **Latest from
the web**, with source dates, links, likely changes, focus points
and a quiz that labels each source. Assignment help does the same
for the assignment topic and adds an outline, newer point flags
and dated citations to check. Search snippets are leads, never
proof or copied student work. Offline or empty search says so and
your material flow still works. Scanned PDFs need OCR, which is not bundled. Assignments broken into steps,
self-prep plans, spaced-repetition flashcards,
citation formatting (APA/MLA/Chicago/Harvard) with a source log
that never invents details, lesson plans and rubrics, and
a streamlined planner (week agenda, quiz mode from flashcards,
calendar .ics export + Google Calendar links, Meet join, sync to
reminders and the daily brief), presentations/docs prepared in
the background from a prompt —
brain-enhanced when a brain is connected, template otherwise,
downloadable as PPTX/DOCX/Markdown. Integrity line built in: she
helps you learn, she will not write work to submit as your own.
**LEARN** teaches any language basic to expert (A1-C2) by
talking: listen, repeat with mic check and gentle correction,
roleplays (cafe, work, doctor, debate), placement, streak/XP,
vocab into flashcards. Built-in phrase packs for major languages
offline; a connected brain makes any language rich.
**APPS** connects your other apps — Gmail, Calendar, Drive, Docs,
Outlook, Notion, GitHub, Canva, Zoom, Instagram, Facebook,
Tailscale, DeepL, Gumroad, ChatGPT, or any app with a key. Tap
Connect, sign in or paste one key, done; read-only, keys stay on
this device, Disconnect deletes them. One honest catch: sign-in
apps need a one-time ~3-minute free app setup in that service
(there is no Aanvi server to register for you) — the tab walks
you through it in plain words. See
[docs/CONNECT-YOUR-APPS.md](docs/CONNECT-YOUR-APPS.md).
Accessibility is built in, not bolted on: keyboard section navigation
(arrow keys, `/` for search), screen-reader live regions and labels,
visible focus, 44px touch targets, reduced-motion support, and
**Larger text** / **High contrast** toggles that remember your choice.
Every feature is reachable from the page — add/remove shops in
BUYWISE, import memories in GLANCE, save profile changes, pick a due
date without typing, and a plain-words list of everything you can ask.
No install step: Python 3.9+ standard library only.

```bash
python3 -m aanvi.cli "remember Berlin train platform nine"
python3 -m aanvi.cli "what can you do?"
python3 -m aanvi.cli "recall train platform"
python3 -m aanvi.cli "add Oat Milk to Groceries"
python3 -m aanvi.cli "request pay rent 500"   # ledger: approval_required
python3 -m glance.cli summarize "Long text here. More text. Even more."
python3 -m fintrace.cli sample_ledger.csv 23000
python3 -m unittest discover -s tests -v   # 305 tests
```

Everything persists: memory in `./aanvi.db` / `./glance.db`
(override with `AANVI_DB` / `GLANCE_DB`), and tasks, lists, approvals,
NEAR and your own glossary words in a state file next to the database.
Closing the app no longer wipes your day — guests included.

## What each part does
- **GLANCE** (`glance/store.py`) — SQLite memory capture with provenance,
  per-source permissions (revoked sources vanish from recall, contradiction
  checks and export), hash dedupe, TF-IDF recall, browse/pin/delete your
  memories, extractive summarize, contradiction flags, JSON import/export.
- **FINTRACE** (`fintrace/engine.py`, `fintrace/pdf.py`) — upload a PDF
  bank statement or CSV ledger in the UI (drag-and-drop, max 10 MB, file
  never leaves the machine), paste CSV, or use the CLI. Duplicate,
  round-amount, large-amount, weekend and bad-date anomalies with
  source-line citations, Benford first-digit analysis, entity and
  category totals (where the money went), reconciliation, and a
  downloadable markdown evidence report (**Save report** in the UI). PDF reading uses the text
  layer (standard library only); a scanned statement has none and is
  refused honestly — OCR is not bundled. Amount parsing accepts
  US/European formats, currency symbols and accounting negatives, and
  rejects garbage loudly.
- **AANVI** (`aanvi/agent.py`) — rule-based command router over GLANCE:
  remember/recall, tasks with due dates (`add task dentist tomorrow`,
  `remind me to call mum friday`, `done 3`), check-off lists,
  negotiation red-flag detection, keyword language detection
  (English/Telugu/Hindi/Nepali/German roman text), a **today** view,
  search across memories/tasks/lists/shared notes, and an approval
  ledger: consequential actions wait as `approval_required` until you
  approve or reject them (`approve 1`) — recorded, never executed.
- **NEAR** (`aanvi/features.py`) — long-distance together, consent-
  gated: plan dates with both cities' times + countdown (and a
  reminder), watch together in full screen, only the screen showing
  (YouTube plays inside NEAR, play on one screen plays on both; Netflix/Prime/Hotstar
  and other OTT block embedding, so Aanvi syncs those by shared
  countdown + room clock while each person uses their own app —
  never a shared password), film queue with votes and tonight's
  pick, daily prompt both answer, would-you-rather, word chain,
  and create-your-own quiz games with scores. Invite your partner
  with a link (single-use, 7 days): they make their own profile,
  tap Join, and both share this NEAR on this Aanvi address; no
  location or surveillance. WORLDLENS glossary lookup plus your own saved
  words, BUYWISE live product search (text what you want to buy;
  she searches shops, returns their links and prices, and ranks by
  delivered total — price plus stated delivery — with savings vs
  the worst; prices are from search snippets, check before paying,
  she never buys) plus manual delivered-total/per-unit ranking,
  OVERLAY cards you can copy.
- **Integrations** (`integrations.py`, PROFILE tab) — truly-useful layer,
  all free and local:
  - *Local LLM (optional)*: **Ask local LLM** in AANVI talks to Ollama
    (`ollama pull llama3.2`) or an OpenAI-compatible local server
    (LM Studio: `AANVI_LLM_KIND=openai AANVI_LLM_URL=http://127.0.0.1:1234`),
    grounded in your GLANCE memories. Localhost URLs only, no key, no
    cloud; without a model it falls back to memory recall and says so.
  - *Login/profile*: first open asks you to create your profile (or log
    in) before the homepage — name, username, password (PBKDF2-hashed,
    session cookie HttpOnly), language and tone, so she knows you from
    day one. Each profile gets its own memory, tasks, lists and NEAR,
    persisted under `./data/` (`AANVI_DATA_DIR`). Continuing as guest is
    an explicit choice on that screen; the guest space is shared on that
    Aanvi, so a profile is the private route. Returning profiles and
    chosen guests go straight in; logging out brings the screen back.
    On a hosted link guest use is off at the server, not only on screen:
    a profile is required for every API, with login try limits, secure
    cookie on HTTPS, cross site post block and safety headers.
    Usernames are not case sensitive, only the username can be
    remembered on your device (never the password), and you stay
    signed in for 90 days, renewed while you use Aanvi. Login says
    plainly whether the profile was not found or the password was
    wrong.
  - *Sync*: export one JSON file (memories, tasks, lists, ledger, NEAR)
    and import it on any other device — merge, duplicates skipped,
    nothing wiped. File-based by design; there is no cloud account.
  - *Automatic backup*: on a host with no persistent disk, set three
    environment values and Aanvi saves one encrypted snapshot to free
    Turso after changes, then restores it on startup if the disk came
    back empty. Automatic backup is selected by default at profile
    creation. It saves itself on creation, login, data changes and
    startup, with no manual button. Without this setup a free
    host redeploy can erase profiles, and Aanvi warns about that in
    PROFILE instead of pretending otherwise. Ciphertext only leaves
    the server. Setup and honest
    limits: [docs/BACKUP.md](docs/BACKUP.md).
  - *Voice*: 🎙 Talk asks for microphone permission on your tap.
    iPhone records and transcribes with your connected Groq, OpenAI
    or Gemini brain. Other browsers use speech recognition, and
    "read replies aloud" uses browser speech synthesis, in your profile
    language. Note some browsers (Chrome) process recognition on the
    vendor's servers — it is a toggle, never always-on.

## Honest status
| Part | Status |
|---|---|
| GLANCE capture/recall/provenance/permissions/dedupe/summarize | real, local SQLite + TF-IDF |
| FINTRACE PDF/CSV upload, anomalies/duplicates/Benford/entities/evidence | real, local; text-layer PDFs only, no OCR |
| Due payments (Gmail scan + user-told) | real dashboard; approve prepares bank handoff only — no bank linking, no money moved, no full IBAN stored |
| AANVI router/tasks/lists/approval ledger/negotiation flags/language | real, local, rule-based |
| NEAR consent sharing, BUYWISE live shop search + ranking, WORLDLENS glossary, OVERLAY cards | real; BUYWISE prices from search snippets, delivery only when stated, never buys |
| Personal warm learning (name/tone/length/interests, greeting, chat) | real, local, transparent + erasable |
| Emotional voice | real, browser voices + feeling-based pace/pitch/pauses |
| Offline PWA + queued sync, multi-device guides | real; installable, shell cached, API never cached |
| Free cloud | Live on SnapDeploy free, checked |
| Voice in/out | real, browser-native; recognition may use the browser vendor's service |
| Local LLM | optional connector to your own Ollama/LM Studio; no model bundled |
| Login/profile + sync | real, local profiles; sync is a file you move; optional encrypted Turso backup restores a wiped host |
| App connectors (APPS tab) | real, read-only; your own keys/sign-in, stored locally |
| Talk-first home, daily brief, timed reminders + snooze | real; nudges while app open, no push bundled |
| Browser panel | real iframe browser; some sites refuse framing (use Open outside) |
| NEAR long-distance (dates/films/games/prompt) | real, consent-gated; partner invite link joins two profiles to one NEAR; YouTube watch-together embedded + synced, OTT synced by countdown/room clock only (embedding blocked by those services) |
| Auto-expand GROW | real proposals + sandbox dry-run + approval install; declarative skills only, no self-run code |
| Brain connectors (Claude/ChatGPT/Gemini/Groq/OpenRouter) | real, your own key stored locally; API cost separate from subscriptions |
| STUDY mode + background PPT/DOC prep | real; material plans, tests, latest dated web sources for study and assignments, template offline, brain enhanced with a key; snippets checked at source, no invented citations |
| LEARN languages A1-C2 talk-teach | real phrase packs + curriculum; brain for rich any-language lessons |
| Background scheduled checks | real, read-only public pages; no JS/login; server must be awake |
| Phone install | PWA install from the live SnapDeploy link |
| Glasses, calls, device control | mock/roadmap, not claimed |

Nothing sends, pays, locates or records. Voice recognition is the one
browser-vendor exception above, and only when you press Speak.
Connected apps are the other exception you choose: Aanvi reads from
them only when you tap, with your own key, and never writes.
