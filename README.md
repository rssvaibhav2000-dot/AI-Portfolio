# AI Portfolio — AANVI · GLANCE · FINTRACE

Free-route, local-first, Python standard library only. No paid APIs, no keys,
no cloud calls. Requires Python 3.9+.

Merged architecture: **AANVI** is the agent, **GLANCE** is its memory layer,
**FINTRACE** is the specialist forensic-accounting niche. NEAR, WORLDLENS,
BUYWISE and OVERLAY live as features inside AANVI instead of separate shells.

## Run
```bash
git clone https://github.com/rssvaibhav2000-dot/AI-Portfolio.git
cd AI-Portfolio
python3 server.py   # then open http://127.0.0.1:8765
```

The browser UI opens on **TODAY** — tasks due, approvals waiting for
your OK, pinned memories, quick add and search-everything — with a
toggle for each module: **AANVI, GLANCE, NEAR, FINTRACE, WORLDLENS,
BUYWISE, OVERLAY, APPS, PROFILE**. Every panel is wired to the real local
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
**Talk with Aanvi** is a live voice conversation: tap Start
talking, speak naturally, she listens (with live transcript),
answers in an emotional voice, does the action — task, memory,
list, today — and keeps listening until you say stop. Premium
glass UI, animated presence orb, chat bubbles; typing still works
everywhere she talks.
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
python3 -m aanvi.cli "recall train platform"
python3 -m aanvi.cli "add Oat Milk to Groceries"
python3 -m aanvi.cli "request pay rent 500"   # ledger: approval_required
python3 -m glance.cli summarize "Long text here. More text. Even more."
python3 -m fintrace.cli sample_ledger.csv 23000
python3 -m unittest discover -s tests -v   # 135 tests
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
- **Features** (`aanvi/features.py`) — NEAR consent-gated sharing
  (removable items), WORLDLENS glossary lookup plus your own saved
  words, BUYWISE delivered-total and per-unit offer ranking with
  savings vs the worst offer, OVERLAY cards you can copy.
- **Integrations** (`integrations.py`, PROFILE tab) — truly-useful layer,
  all free and local:
  - *Local LLM (optional)*: **Ask local LLM** in AANVI talks to Ollama
    (`ollama pull llama3.2`) or an OpenAI-compatible local server
    (LM Studio: `AANVI_LLM_KIND=openai AANVI_LLM_URL=http://127.0.0.1:1234`),
    grounded in your GLANCE memories. Localhost URLs only, no key, no
    cloud; without a model it falls back to memory recall and says so.
  - *Login/profile*: create a local profile (password PBKDF2-hashed,
    session cookie HttpOnly); each profile gets its own memory, tasks,
    lists and NEAR, persisted under `./data/` (`AANVI_DATA_DIR`).
    Guest mode still works with no login.
  - *Sync*: export one JSON file (memories, tasks, lists, ledger, NEAR)
    and import it on any other device — merge, duplicates skipped,
    nothing wiped. File-based by design; there is no cloud account.
  - *Voice*: 🎙 Speak uses the browser's speech recognition, and
    "read replies aloud" uses browser speech synthesis, in your profile
    language. Note some browsers (Chrome) process recognition on the
    vendor's servers — it is a toggle, never always-on.

## Honest status
| Part | Status |
|---|---|
| GLANCE capture/recall/provenance/permissions/dedupe/summarize | real, local SQLite + TF-IDF |
| FINTRACE PDF/CSV upload, anomalies/duplicates/Benford/entities/evidence | real, local; text-layer PDFs only, no OCR |
| AANVI router/tasks/lists/approval ledger/negotiation flags/language | real, local, rule-based |
| NEAR consent sharing, BUYWISE ranking, WORLDLENS glossary, OVERLAY cards | real local features, small scope |
| Personal warm learning (name/tone/length/interests, greeting, chat) | real, local, transparent + erasable |
| Emotional voice | real, browser voices + feeling-based pace/pitch/pauses |
| Offline PWA + queued sync, multi-device guides | real; installable, shell cached, API never cached |
| Free cloud always-on | documented + Docker; Oracle/Tailscale route, Render demo wipes data on sleep |
| Voice in/out | real, browser-native; recognition may use the browser vendor's service |
| Local LLM | optional connector to your own Ollama/LM Studio; no model bundled |
| Login/profile + sync | real, local profiles; sync is a file you move, no cloud |
| App connectors (APPS tab) | real, read-only; your own keys/sign-in, stored locally |
| Glasses, calls, device control | mock/roadmap, not claimed |

Nothing sends, pays, locates or records. Voice recognition is the one
browser-vendor exception above, and only when you press Speak.
Connected apps are the other exception you choose: Aanvi reads from
them only when you tap, with your own key, and never writes.
