# AI Portfolio — AANVI · GLANCE · FINTRACE

Free-route, local-first, Python standard library only. No paid APIs, no keys,
no network calls. Requires Python 3.9+.

Merged architecture: **AANVI** is the agent, **GLANCE** is its memory layer,
**FINTRACE** is the specialist forensic-accounting niche. NEAR, WORLDLENS,
BUYWISE and OVERLAY live as features inside AANVI instead of separate shells.

## Run
```bash
git clone https://github.com/rssvaibhav2000-dot/AI-Portfolio.git
cd AI-Portfolio
python3 server.py   # then open http://127.0.0.1:8765
```

The browser UI has a toggle for each module — **AANVI, GLANCE, NEAR,
FINTRACE, WORLDLENS, BUYWISE, OVERLAY** — and every panel is wired to
the real local code below. Click **Load demo data** to see it populated.
No install step: Python 3.9+ standard library only.

```bash
python3 -m aanvi.cli "remember Berlin train platform nine"
python3 -m aanvi.cli "recall train platform"
python3 -m aanvi.cli "add Oat Milk to Groceries"
python3 -m aanvi.cli "request pay rent 500"   # ledger: approval_required
python3 -m glance.cli summarize "Long text here. More text. Even more."
python3 -m fintrace.cli sample_ledger.csv 23000
python3 -m unittest discover -s tests -v   # 81 tests
```

CLI memory persists in `./aanvi.db` / `./glance.db`
(override with `AANVI_DB` / `GLANCE_DB`).

## What each part does
- **GLANCE** (`glance/store.py`) — SQLite memory capture with provenance,
  per-source permissions (revoked sources vanish from recall, contradiction
  checks and export), hash dedupe, TF-IDF recall, extractive summarize,
  contradiction flags, JSON import/export.
- **FINTRACE** (`fintrace/engine.py`, `fintrace/pdf.py`) — upload a PDF
  bank statement or CSV ledger in the UI (drag-and-drop, max 10 MB, file
  never leaves the machine), paste CSV, or use the CLI. Duplicate,
  round-amount, large-amount, weekend and bad-date anomalies with
  source-line citations, Benford first-digit analysis, entity totals,
  reconciliation, markdown evidence report. PDF reading uses the text
  layer (standard library only); a scanned statement has none and is
  refused honestly — OCR is not bundled. Amount parsing accepts
  US/European formats, currency symbols and accounting negatives, and
  rejects garbage loudly.
- **AANVI** (`aanvi/agent.py`) — rule-based command router over GLANCE:
  remember/recall, tasks, lists, negotiation red-flag detection, keyword
  language detection (English/Telugu/Hindi/Nepali/German roman text) and an
  approval ledger that records consequential actions as
  `approval_required` instead of executing them.
- **Features** (`aanvi/features.py`) — NEAR consent-gated sharing,
  WORLDLENS glossary lookup, BUYWISE delivered-total offer ranking,
  OVERLAY fixed-width text cards.

## Honest status
| Part | Status |
|---|---|
| GLANCE capture/recall/provenance/permissions/dedupe/summarize | real, local SQLite + TF-IDF |
| FINTRACE PDF/CSV upload, anomalies/duplicates/Benford/entities/evidence | real, local; text-layer PDFs only, no OCR |
| AANVI router/tasks/lists/approval ledger/negotiation flags/language | real, local, rule-based |
| NEAR consent sharing, BUYWISE ranking, WORLDLENS glossary, OVERLAY cards | real local features, small scope |
| Voice identity, glasses, calls, device control, live integrations | mock/roadmap, not claimed |
| LLM reasoning | not included; bring your own model/API later |

Sample data only. Nothing sends, pays, locates or records.
