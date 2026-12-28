"""Local demo server + browser UI for the AI Portfolio.

    python3 server.py            # http://127.0.0.1:8765

Open the page and toggle between AANVI, GLANCE, NEAR, FINTRACE,
WORLDLENS, BUYWISE and OVERLAY. Binds 127.0.0.1 only, no auth, no TLS,
no network calls out. JSON API:

    POST /command          {"text": "remember train platform nine"}
    POST /api/aanvi        {"text": "..."}            -> result + state
    POST /api/glance       {"action": "capture"|"recall"|"summarize"|
                            "export"|"contradictions"|"permission", ...}
    POST /api/near         {"action": "consent"|"share"|"timeline", ...}
    POST /api/fintrace     {"csv": "...", "threshold": n, "expected": n}
    POST /api/fintrace/upload?filename=stmt.pdf&threshold=n&expected=n
                           raw .pdf/.csv file bytes (max 10 MB)
    POST /api/worldlens    {"text": "Bahnhof Ausgang"}
    POST /api/buywise      {"offers": [...]} or {"action":"search","query":"..."}
    POST /api/overlay      {"title": "...", "lines": ["...", ...]}
    POST /api/state        {}                          -> tasks/lists/ledger
    POST /api/demo         {}                          -> seed sample data
    POST /api/auth         {"action": "register"|"login"|"logout"|"me"|"update"}
    POST /api/llm          {"action": "status"|"ask", "text": "..."}
    POST /api/persona      {"action": "get"|"set", ...}  learned profile
    POST /api/capabilities {"module": "study"}        what she can do
    POST /api/history      {"module": "near"}         per-module history
                           (via Aanvi or direct use, newest first)
    GET  /manifest.webmanifest, /sw.js, /icon.svg, /health  (PWA)
    POST /api/sync         {"action": "export"|"import", "bundle": {...}}
    POST /api/backup       {"action": "status"|"now"} encrypted backup
    POST /api/today        {}  -> overdue/due/approvals/pinned at a glance
    POST /api/search       {"query": "..."}  -> everything that matches
    POST /api/tasks        {"action": "add"|"done"|"delete", ...}
    POST /api/lists        {"action": "toggle"|"remove", "list", "item"}
    POST /api/ledger       {"action": "approve"|"reject", "id": n}
    POST /api/payments     {"action": "list"|"add"|"import_text"|
                            "gmail_scan"|"approve"|"mark_paid"|
                            "dismiss"|"reopen"|"delete", ...}
                            due payments; approve = bank handoff,
                            never a payment
    POST /api/brief        {}  -> daily brief lines + today
    POST /api/reminders    {"action": "list"|"add"|"snooze"|"done", ...}
    POST /api/checks       {"action": "list"|"add"|"run"|"pause"|
                            "resume"|"delete", ...}  background checks
    POST /api/learn        {"action": "state"|"setup"|"lesson"|
                            "check"|"complete"|"placement"|
                            "brain_lesson", ...}
    POST /api/study        {"action": "state"|"mode"|"assignment"|
                            "material_text"|"material_plan"|
                            "material_quiz"|"material_paper"|
                            "material_latest"|"assignment_latest"|
                            "language_progress"|"flashcards"|...}
    POST /api/study/upload?filename=notes.pdf&days=7&minutes=50
                           raw PDF/DOCX/PPTX/TXT/MD/CSV (max 10 MB)
    GET  /api/study/download?id=N&format=pptx|docx|md
    GET  /api/study/download?paper=N&answers=1&format=md
    POST /api/brain        {"action": "status"|"connect"|"disconnect"|
                            "select"|"settings", "provider": "claude"...}
    POST /api/connectors   {"action": "status"|"save_app"|"connect_key"|
                            "disconnect"|"try", "service": "gmail", ...}
    GET  /api/connectors/oauth/start?service=gmail   -> sign-in redirect
    GET  /api/connectors/oauth/callback?code&state   -> back to /#apps

Login is optional and local: guests share one workspace, each profile
gets its own agent/memory. The LLM is optional and local-only (Ollama
or LM Studio on this machine); without it the rule router answers.
"""

import json
import os
import threading
import time
import urllib.parse
from urllib.parse import parse_qs, urlsplit
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from aanvi.agent import Aanvi
from aanvi.features import buywise, overlay_card, worldlens
from fintrace.engine import FinTrace
from fintrace.pdf import from_upload
from integrations import (LocalLLM, ProfileStore, export_bundle,
                          import_bundle)
from aanvi import persona as persona_mod
from aanvi import capabilities as capabilities_mod
from connectors import ConnectorManager, ConnectorStore
from brains import BrainStore
from backup import BackupManager
from ui import (INDEX_HTML, MANIFEST_JSON, SERVICE_WORKER_JS,
                ICON_SVG, icon_png)

MAX_BODY_BYTES = 65536
MAX_SYNC_BYTES = 524288  # sync bundles carry memories
MAX_UPLOAD_BYTES = 10 * 1024 * 1024
MAX_AUDIO_BYTES = 5 * 1024 * 1024
_INDEX = INDEX_HTML.encode("utf-8")


def _state(agent):
    return {
        "tasks": [dict(t) for t in agent.tasks],
        "lists": agent.lists_view(),
        "ledger": [dict(entry) for entry in agent.ledger],
        "payments": agent.payments_summary(),
        "glossary": dict(agent.glossary),
        "persona": persona_mod.public_profile(agent.persona),
        "today": agent.today(),
        "reminders": agent.reminders(),
        "checks": [dict(c) for c in agent.checks],
        "proposals": [dict(x) for x in agent.proposals],
        "skills": [dict(x) for x in agent.skills],
        "history": agent.history_by_module(),
    }


def seed_demo(agent):
    """Sample data so every panel has something real to show."""
    agent.command("remember Berlin train platform nine")
    pinned = agent.command(
        "remember Passport renewal appointment on Friday")
    if pinned.get("id"):
        agent.memory.set_pinned(pinned["id"], True)
    agent.command("add task book dentist today")
    agent.command("remind me to water the plants tomorrow")
    agent.command("add Oat Milk to Groceries")
    agent.command("add Coffee to Groceries")
    agent.command("request pay rent 500")
    if not agent.payments:
        import datetime as _dt2
        agent.add_payment(
            {"payee": "City Power (sample)", "amount": 84.20,
             "currency": "EUR",
             "due": (_dt2.date.today()
                     + _dt2.timedelta(days=2)).isoformat(),
             "reference": "INV-1042",
             "source_detail": "Sample bill — approve to see the "
                              "bank handoff"}, source="manual")
        agent.add_payment(
            {"payee": "Broadband Co (sample)", "amount": 39.99,
             "currency": "EUR",
             "due": (_dt2.date.today()
                     + _dt2.timedelta(days=6)).isoformat(),
             "reference": "BB-778",
             "source_detail": "Sample, as if spotted in Gmail"},
            source="gmail")
    agent.command("remind me to call mum today at 6pm")
    if not agent.checks:
        try:
            agent.add_check("https://example.com", 60, "Example")
        except ValueError:
            pass  # offline DNS: demo still works without the check
    agent.near.set_consent("Partner", True)
    agent.near.share("Partner", "plan",
                     "Sunset at Tempelhofer Feld, Saturday 19:40")
    if not agent.near.dates:
        import datetime as _dt
        saturday = _dt.datetime.now() + _dt.timedelta(days=3)
        agent.near.plan_date(
            "Partner", "Cook the same recipe together",
            saturday.strftime("%Y-%m-%dT19:00"),
            idea="Same pasta, video call, eat together",
            city_a="Berlin", city_b="Kathmandu", offset_hours=3.75)
        agent.near.add_movie("Partner", "Your favourite film",
                             "https://example.com")
        if not agent.near.watch.state:
            agent.near.start_watch(
                "Partner", "Our song",
                "https://www.youtube.com/watch?v=aqz-KE-bpKQ")
        agent.near.create_game("Partner", "How well do you know me?", [
            {"question": "My comfort food?", "answer": "Momos"},
            {"question": "City I want us to visit?", "answer": "Pokhara"}])
        agent.save()
    if not agent.study["assignments"]:
        import datetime as _dt
        agent.study["assignments"].append({
            "id": agent._id(), "title": "History essay",
            "subject": "History", "kind": "essay",
            "due": (_dt.date.today()
                    + _dt.timedelta(days=5)).isoformat(),
            "steps": __import__("study").assignment_steps("essay"),
            "done_steps": [0, 1]})
        agent.study["flashcards"].append({
            "id": agent._id(),
            "front": "Capital of Nepal?", "back": "Kathmandu",
            "box": 1, "due": _dt.date.today().isoformat(),
            "reviews": 0})
        agent.save()
    if not agent.study.get("materials"):
        _add_material(
            agent, "biology-notes.txt",
            "Photosynthesis Basics\n"
            "Photosynthesis is how plants convert sunlight water and "
            "carbon dioxide into glucose and oxygen inside chloroplasts. "
            "Chlorophyll absorbs light energy and drives the production "
            "of chemical energy for growth.\n"
            "Light Reactions\n"
            "The light reactions split water molecules and release oxygen "
            "while producing ATP and NADPH for later stages. Electron "
            "transport moves protons across the thylakoid membrane and "
            "creates a gradient.\n"
            "Calvin Cycle\n"
            "The Calvin cycle uses ATP and NADPH to fix carbon dioxide "
            "into organic molecules that become sugars. Rubisco is the "
            "enzyme that begins carbon fixation in the stroma of "
            "chloroplasts.",
            "text", "Biology", 7, 45)
    return _state(agent)


def _require(data, field, kind):
    value = data.get(field)
    if not isinstance(value, kind) or (kind is str and not value.strip()):
        raise ValueError(f"expected {field!r} as {kind.__name__}")
    return value


def _number(data, field, default):
    value = data.get(field, default)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"expected {field!r} as a number")
    return value


# Direct use of a module screen records history under that module,
# exactly like asking Aanvi does -- one history, two doors. Only
# meaningful actions are recorded; pure reads (state/list/status)
# are not, so history stays a record of use, not of page loads.
_DIRECT_HISTORY = {
    "/api/persona": ("profile", {"set"}),
    "/api/reminders": ("today", {"add", "snooze", "done"}),
    "/api/checks": ("browser", {"add", "run", "pause", "resume",
                                "delete"}),
    "/api/grow": ("grow", {"request", "install", "reject",
                           "uninstall"}),
    "/api/tasks": ("today", {"add", "done", "undone", "delete"}),
    "/api/lists": ("today", {"toggle", "remove"}),
    "/api/ledger": ("today", {"approve", "reject"}),
    "/api/payments": ("fintrace", {"add", "import_text", "gmail_scan",
                                   "approve", "mark_paid", "dismiss",
                                   "reopen", "delete"}),
    "/api/glance": ("glance", {"capture", "recall", "summarize",
                               "import", "contradictions", "pin",
                               "delete", "permission"}),
    "/api/near": ("near", {"consent", "share", "delete", "plan_date",
                           "movie_add", "movie_vote", "movie_pick",
                           "movie_watched", "prompt_answer",
                           "game_create", "game_score", "date_idea",
                           "invite_create", "invite_accept",
                           "invite_revoke", "watch_start",
                           "watch_control"}),
    "/api/learn": ("learn", {"setup", "lesson", "check", "complete",
                             "placement", "vocab_to_flashcards",
                             "brain_lesson"}),
    "/api/study": ("study", {"mode", "assignment",
                             "assignment_step", "flashcards",
                             "review", "source", "cite", "lesson",
                             "deck", "session", "meet", "quiz",
                             "sync_reminders", "plan", "material_text",
                             "material_plan", "material_plan_done",
                             "material_quiz", "material_done",
                             "material_retest", "material_quiz_score",
                             "material_paper", "material_delete",
                             "material_latest", "assignment_latest"}),
    "/api/brain": ("profile", {"connect", "disconnect", "select",
                               "settings", "test"}),
    "/api/connectors": ("apps", {"save_app", "connect_key",
                                 "disconnect", "try"}),
    "/api/auth": ("profile", {"register", "login", "logout",
                              "update"}),
    "/api/sync": ("profile", {"export", "import"}),
    "/api/llm": ("aanvi", {"ask"}),
    "/api/search": ("today", {None}),
    "/api/brief": ("today", {None}),
    "/api/fintrace": ("fintrace", {None}),
    "/api/worldlens": ("worldlens", {None, "add_word"}),
    "/api/buywise": ("buywise", {None, "search"}),
    "/api/overlay": ("overlay", {None}),
    "/api/demo": ("today", {None}),
}


def _direct_summary(path, action, data, result):
    bits = [str(data.get(k)) for k in
            ("text", "query", "title", "name", "service", "person", "payee",
             "url", "prompt", "word", "item", "list")
            if isinstance(data.get(k), str) and data.get(k).strip()]
    label = (action or path.rsplit("/", 1)[-1]).replace("_", " ")
    return (label + (": " + bits[0][:120] if bits else "")).strip()


def handle_api(agent, path, data, ctx=None):
    """Route one JSON API call; raises ValueError on bad input.

    Asking Aanvi already records history inside the agent. Direct
    module-screen use is recorded here, under the same module, so
    each module's history shows both doors.
    """
    result = _handle_api(agent, path, data, ctx)
    if path == "/api/aanvi" and isinstance(result, dict):
        _aanvi_finish(agent, result.get("result") or {}, ctx)
        if isinstance(result.get("state"), dict):
            result["state"]["history"] = agent.history_by_module()
        return result
    spec = _DIRECT_HISTORY.get(path)
    if spec and isinstance(result, dict):
        module, actions = spec
        action = data.get("action")
        if action in actions:
            summary = _direct_summary(path, action, data, result)
            if path == "/api/fintrace":
                summary = (f"Checked {result.get('rows', 0)} entries, "
                           f"{len(result.get('anomalies') or [])} "
                           "flag(s)")
                agent.last_money = {
                    "rows": result.get("rows"),
                    "anomalies": result.get("anomalies"),
                    "categories": result.get("categories"),
                    "entities": result.get("entities")}
            entry = agent.record_history(
                module, action or "use", summary, via="direct")
            result = dict(result)
            result["history_entry"] = entry
            if isinstance(result.get("state"), dict):
                result["state"]["history"] = \
                    agent.history_by_module()
    return result


def _aanvi_finish(agent, result, ctx):
    """Complete Aanvi requests that need server-side managers.

    APPS reads and STUDY deck preparation live here (connectors /
    brains / background thread); Aanvi routes the ask, this does
    the work, and the module history already recorded by the agent
    stands. Nothing is sent/posted/deleted through connectors.
    """
    ctx = ctx or {}
    if result.get("deck_request"):
        request = result["deck_request"]
        try:
            job = _study_api(agent, {
                "action": "deck", "prompt": request["prompt"],
                "slides": 8}, ctx)
            result["deck_job"] = job.get("job")
        except Exception as exc:
            result["reply"] = (result.get("reply", "")
                               + f" (Deck could not start: {exc})")
    if result.get("apps_request"):
        manager = ctx.get("connectors")
        low = result["apps_request"].lower()
        service = None
        for word, sid in (("mail", "gmail"), ("email", "gmail"),
                          ("gmail", "gmail"),
                          ("calendar", "calendar"),
                          ("files", "drive"), ("drive", "drive"),
                          ("docs", "docs"),
                          ("designs", "canva"), ("canva", "canva")):
            if word in low:
                service = sid
                break
        if manager is None:
            return
        try:
            if service and ("show" in low or "read" in low):
                read = manager.try_read(service, "")
                result["apps"] = read
                lines = read.get("lines") or []
                result["reply"] = (
                    f"{read['name']}: "
                    + ("; ".join(str(x) for x in lines[:5])
                       if lines else "nothing new to show.")
                    + " Read-only, as always.")
            else:
                status = manager.status()
                connected = [a["name"] for a in status["apps"]
                             if a.get("connected")]
                result["apps"] = status
                result["reply"] = (
                    "Connected: " + ", ".join(connected) + ". "
                    "Ask me to show your mail or calendar, or "
                    "connect more in APPS (one tap, sign in, done)."
                    if connected else
                    "No apps connected yet. APPS connects them in "
                    "one tap — Gmail, Calendar, Drive, Notion, "
                    "GitHub and more — then I can read them here.")
        except ValueError as exc:
            result["reply"] = (str(exc)
                               + " — connect it once in APPS, then "
                                 "ask me again here.")


def _handle_api(agent, path, data, ctx=None):
    if path == "/api/aanvi":
        return {"result": agent.command(_require(data, "text", str)),
                "state": _state(agent)}
    if path == "/api/persona":
        action = _require(data, "action", str)
        if action == "get":
            return {"persona": persona_mod.public_profile(agent.persona),
                    "greeting": persona_mod.greeting(
                        agent.persona, agent.today())}
        if action == "set":
            return {"persona": agent.set_persona(
                name=data.get("name"), tone=data.get("tone"),
                length=data.get("length"),
                language_mix=data.get("language_mix"),
                forget=bool(data.get("forget")))}
        raise ValueError(f"unknown persona action {action!r}")
    if path == "/api/capabilities":
        return {"capabilities": capabilities_mod.answer(
            data.get("module") or None,
            name=agent.persona.get("name") or "",
            skills=agent.skills)}
    if path == "/api/history":
        action = data.get("action") or "list"
        module = data.get("module") or None
        if module and module not in agent.MODULE_IDS:
            raise ValueError("unknown module %r" % (module,))
        if action == "clear":
            return agent.clear_history(module)
        if action != "list":
            raise ValueError(f"unknown history action {action!r}")
        return {"history": agent.history_for(
                    module, int(data.get("limit") or 30)),
                "by_module": agent.history_by_module(),
                "module": module}
    if path == "/api/state":
        return {"state": _state(agent)}
    if path == "/api/demo":
        return {"state": seed_demo(agent)}
    if path == "/api/today":
        return {"today": agent.today(), "state": _state(agent)}
    if path == "/api/search":
        return agent.search(_require(data, "query", str))
    if path == "/api/brief":
        return {"brief": agent.daily_brief(), "state": _state(agent)}
    if path == "/api/reminders":
        action = data.get("action") or "list"
        if action == "list":
            return {"reminders": agent.reminders()}
        if action == "add":
            text = _require(data, "text", str)
            when = data.get("remind_at") or None
            due = when[:10] if when else data.get("due")
            task = agent.add_task(text, due=due, remind_at=when,
                                  priority=data.get("priority")
                                  or "normal")
            return {"task": task, "state": _state(agent)}
        if action == "snooze":
            task = agent.snooze_task(int(data["id"]),
                                     int(data.get("minutes") or 10))
            return {"task": task, "state": _state(agent)}
        if action == "done":
            task = agent.set_task_done(int(data["id"]), True)
            return {"task": task, "state": _state(agent)}
        raise ValueError(f"unknown reminders action {action!r}")
    if path == "/api/checks":
        action = data.get("action") or "list"
        if action == "list":
            return {"checks": [dict(c) for c in agent.checks]}
        if action == "add":
            check = agent.add_check(
                _require(data, "url", str),
                int(data.get("interval_minutes") or 60),
                (data.get("keyword") or "").strip() or None)
            return {"check": check, "state": _state(agent)}
        if action == "run":
            check = agent.run_check(int(data["id"]))
            return {"check": check, "state": _state(agent)}
        if action in ("pause", "resume"):
            check = agent.set_check_active(int(data["id"]),
                                           action == "resume")
            return {"check": check, "state": _state(agent)}
        if action == "delete":
            return {**agent.delete_check(int(data["id"])),
                    "state": _state(agent)}
        raise ValueError(f"unknown checks action {action!r}")
    if path == "/api/grow":
        action = data.get("action") or "list"
        if action == "list":
            return {"proposals": [dict(x) for x in agent.proposals],
                    "skills": [dict(x) for x in agent.skills],
                    "suggestions": agent.growth_suggestions()}
        if action == "request":
            proposal = agent.request_feature(
                _require(data, "text", str))
            return {"proposal": proposal, "state": _state(agent)}
        if action == "install":
            skill = agent.install_proposal(int(data["id"]))
            return {"skill": skill, "state": _state(agent)}
        if action == "reject":
            proposal = agent.reject_proposal(int(data["id"]))
            return {"proposal": proposal, "state": _state(agent)}
        if action == "uninstall":
            return {**agent.uninstall_skill(int(data["id"])),
                    "state": _state(agent)}
        raise ValueError(f"unknown grow action {action!r}")
    if path == "/api/tasks":
        action = _require(data, "action", str)
        if action == "add":
            from aanvi.agent import parse_due, _parse_priority
            body, due = parse_due(_require(data, "text", str))
            body, priority = _parse_priority(body)
            agent.add_task(body, due=data.get("due") or due,
                           priority=data.get("priority") or priority)
        elif action in ("done", "undone"):
            agent.set_task_done(int(data["id"]), action == "done")
        elif action == "delete":
            agent.delete_task(int(data["id"]))
        else:
            raise ValueError(f"unknown tasks action {action!r}")
        return {"state": _state(agent)}
    if path == "/api/lists":
        action = _require(data, "action", str)
        name = _require(data, "list", str)
        item = _require(data, "item", str)
        if action == "toggle":
            agent.set_list_item_done(name, item, bool(data.get("done")))
        elif action == "remove":
            agent.remove_list_item(name, item)
        else:
            raise ValueError(f"unknown lists action {action!r}")
        return {"state": _state(agent)}
    if path == "/api/ledger":
        action = _require(data, "action", str)
        if action not in ("approve", "reject"):
            raise ValueError(f"unknown ledger action {action!r}")
        entry = agent.decide_ledger(int(data["id"]), action == "approve")
        return {"entry": entry, "state": _state(agent)}
    if path == "/api/payments":
        action = data.get("action") or "list"
        if action == "list":
            return {"payments": agent.payments_summary(),
                    "state": _state(agent)}
        if action == "add":
            entry = agent.add_payment({
                "payee": _require(data, "payee", str),
                "amount": _number(data, "amount", 0),
                "currency": data.get("currency") or "EUR",
                "due": data.get("due") or None,
                "reference": data.get("reference") or "",
            }, source="manual")
            return {"payment": entry,
                    "payments": agent.payments_summary(),
                    "state": _state(agent)}
        if action == "import_text":
            entry = agent.add_payment_text(
                _require(data, "text", str), source="told")
            return {"payment": entry,
                    "payments": agent.payments_summary(),
                    "state": _state(agent)}
        if action == "gmail_scan":
            manager = (ctx or {}).get("connectors")
            if manager is None:
                raise ValueError(
                    "Connect Gmail in APPS first — then I can "
                    "scan it for bills.")
            found = manager.gmail_bills(
                int(data.get("limit") or 10))
            imported = agent.import_payment_candidates(
                found["candidates"], source="gmail")
            return {**imported, "scanned": found["scanned"],
                    "payments": agent.payments_summary(),
                    "state": _state(agent)}
        if action in ("approve", "mark_paid", "dismiss",
                      "reopen", "delete"):
            result = agent.decide_payment(int(data["id"]), action)
            return {**result,
                    "payments": agent.payments_summary(),
                    "state": _state(agent)}
        raise ValueError(f"unknown payments action {action!r}")
    if path == "/api/glance":
        action = _require(data, "action", str)
        store = agent.memory
        if action == "capture":
            return store.capture(_require(data, "text", str),
                                 data.get("source") or "chat",
                                 data.get("tags") or "")
        if action == "recall":
            return {"results": store.recall(_require(data, "query", str))}
        if action == "summarize":
            return {"summary": store.summarize(_require(data, "text", str))}
        if action == "export":
            return {"json": store.export_json()}
        if action == "import":
            results = store.import_json(_require(data, "json", str))
            return {"imported": sum(bool(r.get("stored"))
                                    for r in results)}
        if action == "contradictions":
            return {"contradictions": store.contradictions()}
        if action == "list":
            return {"memories": store.list_memories(
                limit=int(data.get("limit") or 50))}
        if action == "pin":
            return store.set_pinned(int(data["id"]),
                                    bool(data.get("pinned", True)))
        if action == "delete":
            return store.delete(int(data["id"]))
        if action == "permission":
            source = _require(data, "source", str)
            store.set_permission(source, bool(data.get("allowed")))
            return {"source": source, "allowed": bool(data.get("allowed"))}
        raise ValueError(f"unknown glance action {action!r}")
    if path == "/api/near":
        action = _require(data, "action", str)
        ctx = ctx or {}
        profiles = ctx.get("profiles")
        profile = ctx.get("profile")

        def _links():
            if profiles is None or not profile:
                return {"members": [], "pending": [], "joined": None}
            return profiles.near_links(profile["username"])

        if action in ("invite_create", "invite_accept",
                      "invite_revoke"):
            if profiles is None or not profile:
                raise ValueError(
                    "create your profile first, then invite your "
                    "partner — guests share one space already")
            username = profile["username"]
            if action == "invite_create":
                invite = profiles.create_near_invite(
                    username, data.get("person") or "")
                return {"invite": invite, "links": _links(),
                        "near": agent.near.state()}
            if action == "invite_accept":
                joined = profiles.accept_near_invite(
                    data.get("code") or "", username)
                owner_agent = ctx["agent_for_username"](joined["owner"])
                owner_agent.near.set_consent(
                    joined["partner_name"], True)
                owner_agent.save()
                return {"joined": joined, "links": _links(),
                        "near": owner_agent.near.state()}
            member = data.get("member") or None
            before = _links()
            partner_name = None
            if member:
                partner_name = next(
                    (m["partner_name"] for m in before["members"]
                     if m["member"] == member), None)
            elif before["joined"]:
                partner_name = before["joined"]["partner_name"]
            result = profiles.revoke_near(username, member)
            # Consent follows the link: off when sharing ends.
            if partner_name:
                agent.near.set_consent(partner_name, False)
                agent.save()
            return {**result, "links": _links(),
                    "near": agent.near.state()}
        if action == "consent":
            person = _require(data, "person", str)
            agent.near.set_consent(person, bool(data.get("ok")))
            agent.save()
            return {"person": person, "consent": bool(data.get("ok"))}
        if action == "share":
            result = agent.near.share(_require(data, "person", str),
                                      data.get("kind") or "note",
                                      _require(data, "text", str))
            agent.save()
            return result
        if action == "delete":
            result = agent.near.delete(int(data["id"]))
            agent.save()
            return result
        if action == "timeline":
            return {"items": agent.near.timeline(),
                    "consent": dict(agent.near.consent),
                    "near": agent.near.state()}
        if action == "state":
            from aanvi.features import (date_idea, daily_prompt,
                                        would_you_rather)
            import datetime as _dt
            seed = _dt.date.today().toordinal()
            return {"near": agent.near.state(), "links": _links(),
                    "idea": date_idea(data.get("mood") or "cozy", seed),
                    "prompt": daily_prompt(),
                    "wyr": would_you_rather(seed)}
        if action == "date_idea":
            from aanvi.features import date_idea
            import datetime as _dt
            return {"idea": date_idea(
                data.get("mood") or "cozy",
                int(data.get("seed")
                    or _dt.date.today().toordinal()))}
        if action == "plan_date":
            result = agent.near.plan_date(
                _require(data, "person", str),
                _require(data, "title", str),
                _require(data, "when", str),
                idea=data.get("idea") or "",
                city_a=data.get("city_a") or "",
                city_b=data.get("city_b") or "",
                offset_hours=data.get("offset_hours") or 0)
            agent.save()
            return {**result, "near": agent.near.state()}
        if action == "movie_add":
            result = agent.near.add_movie(
                _require(data, "person", str),
                _require(data, "title", str),
                data.get("link") or "")
            agent.save()
            return {**result, "near": agent.near.state()}
        if action == "watch_start":
            result = agent.near.start_watch(
                _require(data, "person", str),
                data.get("title") or "",
                _require(data, "link", str))
            agent.save()
            return {**result, "near": agent.near.state()}
        if action == "watch_control":
            pos = data.get("position_seconds")
            result = agent.near.control_watch(
                _require(data, "person", str),
                _require(data, "control", str),
                float(pos) if pos is not None else None)
            agent.save()
            return {**result, "near": agent.near.state()}
        if action == "watch_state":
            # Polled by both phones; read-only, no history entry.
            return {"watch": agent.near.watch_state()}
        if action == "cam_signal":
            # WebRTC setup messages only. Video is peer to peer and
            # never reaches this server. Ephemeral: not saved.
            return agent.near.cam_signal(
                _require(data, "peer", str),
                _require(data, "kind", str), data.get("payload"))
        if action == "cam_poll":
            return agent.near.cam_poll(
                _require(data, "peer", str), data.get("since") or 0)
        if action == "movie_vote":
            agent.near.vote_movie(int(data["id"])); agent.save()
            return {"near": agent.near.state()}
        if action == "movie_pick":
            import datetime as _dt
            return {"pick": agent.near.pick_movie(
                _dt.date.today().toordinal()),
                "near": agent.near.state()}
        if action == "movie_watched":
            agent.near.mark_watched(int(data["id"])); agent.save()
            return {"near": agent.near.state()}
        if action == "prompt_answer":
            result = agent.near.answer_prompt(
                _require(data, "person", str),
                _require(data, "answer", str))
            agent.save()
            return {**result, "near": agent.near.state()}
        if action == "game_create":
            result = agent.near.create_game(
                _require(data, "person", str),
                _require(data, "name", str),
                data.get("questions") or [])
            agent.save()
            return {**result, "near": agent.near.state()}
        if action == "game_score":
            agent.near.score_game(int(data["id"]),
                                  int(data.get("score") or 0))
            agent.save()
            return {"near": agent.near.state()}
        raise ValueError(f"unknown near action {action!r}")
    if path == "/api/fintrace":
        trace = FinTrace.from_csv(_require(data, "csv", str))
        threshold = _number(data, "threshold", 10000)
        expected = _number(data, "expected", 0)
        return _fintrace_result(trace, threshold, expected)
    if path == "/api/worldlens":
        if data.get("action") == "add_word":
            word = _require(data, "word", str).strip().lower()
            agent.glossary[word] = _require(data, "meaning", str).strip()
            agent.save()
            return {"glossary": dict(agent.glossary), "added": word}
        return {"glossary": worldlens(_require(data, "text", str),
                                      agent.glossary),
                "your_words": dict(agent.glossary)}
    if path == "/api/buywise":
        if data.get("action") == "search":
            from aanvi.buywise_search import search_product
            return search_product(_require(data, "query", str))
        offers = data.get("offers")
        if not isinstance(offers, list) or not offers:
            raise ValueError("expected 'offers' as a non-empty list")
        return {"ranked": buywise(offers)}
    if path == "/api/overlay":
        title = _require(data, "title", str)
        lines = data.get("lines")
        if (not isinstance(lines, list)
                or not all(isinstance(line, str) for line in lines)):
            raise ValueError("expected 'lines' as a list of strings")
        return {"title": title, "lines": lines,
                "card": overlay_card(title, lines)}
    ctx = ctx or {}
    if path == "/api/auth":
        profiles = ctx["profiles"]
        action = _require(data, "action", str)
        if action == "register":
            result = profiles.register(
                _require(data, "username", str),
                _require(data, "password", str),
                data.get("display_name") or "", data.get("language") or "en")
            return {**result, "_set_cookie": result["token"]}
        if action == "login":
            result = profiles.login(_require(data, "username", str),
                                    _require(data, "password", str))
            return {**result, "_set_cookie": result["token"]}
        if action == "logout":
            profiles.logout(ctx.get("token"))
            return {"logged_out": True, "_clear_cookie": True}
        if action == "me":
            llm_status = ctx["llm"].status()
            brains = ctx.get("brains")
            if brains:
                provider, brain = brains.active_brain()
                llm_status["brain"] = (
                    {"provider": provider, "model": brain["model"]}
                    if provider else None)
                if provider:
                    llm_status["available"] = True
            backup = ctx.get("backup")
            return {"profile": ctx.get("profile"),
                    "require_auth": bool(ctx.get("require_auth")),
                    "backup": (backup.status() if backup
                               else {"on": False}),
                    "llm": llm_status}
        if action == "update":
            if not ctx.get("profile"):
                raise ValueError("log in first")
            return {"profile": profiles.update_profile(
                ctx["profile"]["username"], data.get("display_name"),
                data.get("language"))}
        raise ValueError(f"unknown auth action {action!r}")
    if path == "/api/llm":
        llm = ctx["llm"]
        action = _require(data, "action", str)
        if action == "status":
            return {"llm": llm.status()}
        if action == "ask":
            text = _require(data, "text", str)
            asked = capabilities_mod.is_capability_question(text)
            if asked is not None:
                found = capabilities_mod.answer(
                    asked or None,
                    name=agent.persona.get("name") or "",
                    skills=agent.skills)
                return {"available": True, "source": "capabilities",
                        "reply": found["reply"],
                        "spoken": found["spoken"],
                        "capabilities": found,
                        "emotion": persona_mod.detect_emotion(text),
                        "voice": persona_mod.voice_for(
                            persona_mod.detect_emotion(text)),
                        "learned": [], "memories_used": 0}
            memories = agent.memory.recall(text, limit=5)
            context = "\n".join("- " + m["text"] for m in memories)
            learned = persona_mod.learn(agent.persona, text)
            agent.save()
            emotion = persona_mod.detect_emotion(text)
            system = persona_mod.persona_prompt(agent.persona, context)
            brains = ctx.get("brains")
            if brains and brains.active_brain()[0]:
                try:
                    share = brains.data.get("share_memories", True)
                    brain_system = system if share else (
                        "You are Aanvi, a warm personal assistant. "
                        "Answer helpfully and briefly.")
                    result = brains.chat(brain_system, text)
                    result["reply"] = persona_mod.warm_wrap(
                        agent.persona, result["reply"], emotion)
                    return {**result, "available": True,
                            "source": "brain", "emotion": emotion,
                            "voice": persona_mod.voice_for(emotion),
                            "learned": learned,
                            "memories_used": len(memories)
                            if share else 0}
                except ValueError as exc:
                    brain_error = str(exc)
                # fall through to local/memory, honestly labelled
            else:
                brain_error = None
            try:
                result = llm.chat(text, context, system=system)
                result["reply"] = persona_mod.warm_wrap(
                    agent.persona, result["reply"], emotion)
                return {**result, "available": True,
                        "emotion": emotion,
                        "voice": persona_mod.voice_for(emotion),
                        "learned": learned,
                        "memories_used": len(memories)}
            except RuntimeError as exc:
                chat = persona_mod.chat_reply(agent.persona, text)
                if chat:
                    fallback = persona_mod.warm_wrap(
                        agent.persona, chat, emotion)
                elif context:
                    fallback = ("From what I remember about you:\n"
                                + context)
                else:
                    fallback = persona_mod.greeting(
                        agent.persona, agent.today())
                return {"available": False, "reply": fallback,
                        "source": "memory-fallback",
                        "detail": brain_error or str(exc),
                        "emotion": emotion,
                        "voice": persona_mod.voice_for(emotion),
                        "learned": learned,
                        "memories_used": len(memories)}
        raise ValueError(f"unknown llm action {action!r}")
    if path == "/api/learn":
        return _learn_api(agent, data, ctx)
    if path == "/api/study":
        return _study_api(agent, data, ctx)
    if path == "/api/brain":
        brains = ctx["brains"]
        action = data.get("action") or "status"
        if action == "status":
            return {"brain": brains.status()}
        if action == "connect":
            status = brains.connect(
                _require(data, "provider", str),
                _require(data, "key", str),
                data.get("model") or None, validate=True,
                transport=ctx.get("brain_transport"))
            return {"brain": status}
        if action == "disconnect":
            return {"brain": brains.disconnect(
                _require(data, "provider", str))}
        if action == "select":
            return {"brain": brains.select(data.get("provider"))}
        if action == "settings":
            return {"brain": brains.settings(
                share_memories=data.get("share_memories"),
                daily_cap=data.get("daily_cap"))}
        if action == "test":
            result = brains.chat(
                "You are Aanvi. Reply in one short warm sentence.",
                "Say hello and that you are connected.")
            return {"test": result, "brain": brains.status()}
        raise ValueError(f"unknown brain action {action!r}")
    if path == "/api/connectors":
        manager = ctx["connectors"]
        action = _require(data, "action", str)
        if action == "status":
            return manager.status()
        service = _require(data, "service", str)
        if action == "save_app":
            return manager.save_app(service, data.get("client_id"),
                                    data.get("client_secret"))
        if action == "connect_key":
            return manager.connect_key(service, data.get("fields"))
        if action == "disconnect":
            return manager.disconnect(service)
        if action == "try":
            return manager.try_read(service, data.get("text") or "")
        raise ValueError(f"unknown connectors action {action!r}")
    if path == "/api/backup":
        action = _require(data, "action", str)
        manager = ctx.get("backup")
        if manager is None:
            return {"backup": {"on": False, "automatic": True,
                    "selected": True, "setup_needed": True,
                    "redeploy_safe": False,
                    "warning": ("Automatic backup is off. On a free "
                                "host a redeploy or restart can erase "
                                "profiles. The operator should set "
                                "Turso backup in the host environment "
                                "before redeploying."),
                    "operator_env": ["AANVI_BACKUP_KEY",
                                     "TURSO_DATABASE_URL",
                                     "TURSO_AUTH_TOKEN"]}}
        if action == "status":
            return {"backup": manager.status()}
        if action == "now":
            return {"backup": manager.status(),
                    "result": manager.backup_now()}
        raise ValueError(f"unknown backup action {action!r}")
    if path == "/api/sync":
        action = _require(data, "action", str)
        if action == "export":
            return {"bundle": export_bundle(agent, ctx.get("profile"))}
        if action == "import":
            return import_bundle(agent, data.get("bundle"))
        raise ValueError(f"unknown sync action {action!r}")
    raise KeyError(path)


def _fintrace_result(trace, threshold, expected):
    return {
        "rows": len(trace.rows),
        "anomalies": trace.anomalies(threshold),
        "entities": trace.entities(),
        "categories": trace.categories(),
        "flag_counts": trace.flag_counts(threshold),
        "benford": trace.benford(),
        "reconcile": trace.reconcile(expected),
        "report": trace.report_md(),
    }


def handle_upload(filename, data, threshold=10000, expected=0,
                  agent=None):
    """Analyse an uploaded .pdf/.csv ledger; raises ValueError."""
    if not data:
        raise ValueError("uploaded file is empty")
    trace, kind = from_upload(os.path.basename(str(filename or "")), data)
    result = _fintrace_result(trace, threshold, expected)
    result.update({"kind": kind,
                   "filename": os.path.basename(str(filename or ""))})
    if agent is not None:
        agent.last_money = {"rows": result["rows"],
                            "anomalies": result["anomalies"],
                            "categories": result["categories"],
                            "entities": result["entities"]}
        result["history_entry"] = agent.record_history(
            "fintrace", "upload",
            f"Checked {result['filename']}: {result['rows']} "
            f"entries, {len(result['anomalies'])} flag(s)",
            via="direct")
    return result


def _learn_api(agent, data, ctx):
    import datetime as _dt
    import learn as learn_mod
    action = data.get("action") or "state"
    state = agent.learn
    if action == "state":
        return {"learn": state,
                "languages": [{"code": c, "name": n}
                              for c, n in learn_mod.LANGUAGES],
                "levels": {k: {"cefr": v[0], "focus": v[1]}
                           for k, v in learn_mod.LEVELS.items()},
                "curriculum": learn_mod.curriculum(
                    state["language"], state["level"]),
                "placement_questions":
                    learn_mod.PLACEMENT_QUESTIONS,
                "roleplays": learn_mod.ROLEPLAYS}
    if action == "setup":
        code = _require(data, "language", str)
        level = data.get("level") or state["level"]
        if level not in learn_mod.LEVELS:
            raise ValueError("unknown level")
        state.update(language=code, level=level,
                     goal=data.get("goal") or state["goal"])
        agent.save()
        return {"learn": state,
                "curriculum": learn_mod.curriculum(code, level)}
    if action == "lesson":
        return {"lesson": learn_mod.lesson(
            data.get("language") or state["language"],
            data.get("level") or state["level"],
            int(data.get("unit") or 0))}
    if action == "check":
        return {"check": learn_mod.check_answer(
            _require(data, "expected", str),
            data.get("said") or "")}
    if action == "complete":
        today = _dt.date.today()
        last = state.get("last_day")
        if last != today.isoformat():
            yesterday = (today - _dt.timedelta(days=1)).isoformat()
            state["streak"] = (state.get("streak", 0) + 1
                               if last == yesterday else 1)
            state["last_day"] = today.isoformat()
        state["lessons_done"] = state.get("lessons_done", 0) + 1
        state["xp"] = state.get("xp", 0) + int(data.get("xp") or 20)
        state["words"] = state.get("words", 0) + int(
            data.get("words") or 5)
        agent.save()
        return {"learn": state}
    if action == "placement":
        result = learn_mod.placement(data.get("answers") or [])
        state["level"] = result["level"]
        agent.save()
        return {"placement": result, "learn": state}
    if action == "vocab_to_flashcards":
        lesson = learn_mod.lesson(state["language"], state["level"])
        made = 0
        for phrase in lesson["phrases"]:
            agent.study["flashcards"].append({
                "id": agent._id(),
                "front": phrase["meaning"] + " — in "
                         + lesson["language"] + "?",
                "back": phrase["phrase"], "box": 1,
                "due": _dt.date.today().isoformat(), "reviews": 0})
            made += 1
        agent.save()
        return {"added": made}
    if action == "brain_lesson":
        brains = (ctx or {}).get("brains")
        if not brains or not brains.active_brain()[0]:
            raise ValueError(
                "no brain connected — built-in lessons still work; "
                "connect Claude/ChatGPT/Gemini in PROFILE for "
                "rich lessons in any language")
        name = learn_mod.language_name(state["language"])
        result = brains.chat(
            "You are Aanvi, a warm language teacher. Teach by "
            "talking: short dialogue, gentle correction, one "
            "grammar bite. Never invent exam answers.",
            f"Teach me {name} at {state['level']} level "
            f"({learn_mod.LEVELS[state['level']][0]}), goal: "
            f"{state['goal']}. Topic: "
            f"{data.get('topic') or 'daily conversation'}. "
            "Give: 5 phrases with meanings, a 6-line dialogue I "
            "can shadow, 3 questions to answer out loud, and one "
            "grammar bite.")
        return {"brain_lesson": result}
    raise ValueError(f"unknown learn action {action!r}")


def _material_summary(material):
    return {k: v for k, v in material.items()
            if k not in ("sections", "last_quiz")} | {
        "sections": [{k: v for k, v in section.items()
                      if k not in ("text", "sentences")}
                     for section in material.get("sections", [])]}


def _public_study(study):
    public = dict(study)
    public["materials"] = [_material_summary(m)
                           for m in study.get("materials", [])]
    return public


def _add_material(agent, filename, text, kind="text", subject="",
                  days=7, minutes=50):
    import study_materials
    material = study_materials.analyse_material(
        filename, text, kind=kind, subject=subject)
    material["id"] = agent._id()
    material["uploaded"] = __import__("datetime").date.today().isoformat()
    material["plan"] = study_materials.finish_plan(
        material, int(days or 7), int(minutes or 50))
    # Material becomes flashcards too, so recall joins the spacing queue.
    made = 0
    for question in study_materials.material_quiz(material, 8):
        agent.study["flashcards"].append({
            "id": agent._id(), "front": question["front"],
            "back": question["answer"], "box": 1,
            "due": material["uploaded"], "reviews": 0,
            "material_id": material["id"]})
        made += 1
    material["flashcards_made"] = made
    agent.study.setdefault("materials", []).append(material)
    agent.save()
    return material


def handle_study_upload(agent, filename, data, subject="", days=7,
                        minutes=50):
    """Analyse an uploaded study file; raises ValueError honestly."""
    import study_materials
    text, kind = study_materials.extract_upload(filename, data)
    material = _add_material(agent, filename, text, kind, subject,
                             days, minutes)
    result = {"material": _material_summary(material),
              "study": _public_study(agent.study),
              "language_progress": study_materials.language_progress(
                  agent.learn, agent.study.get("flashcards", []),
                  agent.study.get("attempts", []))}
    result["history_entry"] = agent.record_history(
        "study", "material_upload",
        f"Uploaded {material['filename']}: {material['words']} words, "
        f"{len(material['sections'])} section(s), finish-early plan ready",
        via="direct")
    return result


def _record_latest_sources(agent, result):
    """Put checked web leads in the citation source log, once each."""
    import study as study_mod
    import study_latest

    known = {item.get("url") for item in agent.study.get("sources", [])}
    for source in result.get("latest_web") or []:
        if source.get("url") in known:
            continue
        entry = {
            "id": agent._id(),
            "author": "",
            "year": str(source.get("date") or "")[:4],
            "title": source.get("title") or "Web source",
            "source": source.get("site") or "",
            "url": source.get("url") or "",
            "date": source.get("date"),
            "date_label": source.get("date_label"),
            "checked_on": result.get("checked_on"),
            "notes": "Latest web source. Open and check it yourself.",
            "reference": study_latest.citation_line(
                source, result.get("checked_on")),
        }
        entry["check"] = study_mod.source_check(entry)
        agent.study.setdefault("sources", []).append(entry)
        known.add(source.get("url"))


def _study_api(agent, data, ctx):
    import datetime as _dt
    import study as study_mod
    import study_deck
    action = data.get("action") or "state"
    study = agent.study
    if action == "state":
        today = _dt.date.today().isoformat()
        import study_materials
        return {"study": _public_study(study),
                "due_cards": [c for c in study["flashcards"]
                              if c.get("due", today) <= today],
                "language_progress": study_materials.language_progress(
                    agent.learn, study.get("flashcards", []),
                    study.get("attempts", [])),
                "integrity": study_mod.INTEGRITY_NOTE,
                "disclosure": study_mod.DISCLOSURE}
    if action == "mode":
        mode = _require(data, "mode", str)
        if mode not in study_mod.MODES:
            raise ValueError(f"mode must be one of {study_mod.MODES}")
        study["mode"] = mode
        agent.save()
        return {"study": _public_study(study)}
    if action == "assignment":
        kind = data.get("kind") or "project"
        entry = {"id": agent._id(),
                 "title": _require(data, "title", str),
                 "subject": data.get("subject") or "",
                 "kind": kind, "due": data.get("due") or None,
                 "steps": study_mod.assignment_steps(kind),
                 "done_steps": []}
        study["assignments"].append(entry)
        latest = None
        if data.get("latest_sources"):
            import study_latest
            materials = study.get("materials") or []
            latest = study_latest.bring_up_to_date(
                data.get("topic") or "",
                material=materials[-1] if materials else None,
                assignment=entry)
            entry["latest_web"] = latest
            _record_latest_sources(agent, latest)
        agent.save()
        return {"assignment": entry, "latest": latest,
                "study": _public_study(study)}
    if action == "assignment_latest":
        import study_latest
        assignments = study.get("assignments") or []
        wanted = data.get("id")
        entry = next((item for item in assignments
                      if wanted is None or item.get("id") == int(wanted)),
                     None)
        if assignments and wanted is None:
            entry = assignments[-1]
        if not entry and not (data.get("topic") or "").strip():
            raise ValueError("add an assignment or type a topic first")
        if not entry:
            entry = {"title": data.get("topic"),
                     "subject": data.get("subject") or "",
                     "kind": data.get("kind") or "project",
                     "steps": study_mod.assignment_steps(
                         data.get("kind") or "project"),
                     "done_steps": []}
        materials = study.get("materials") or []
        material = None
        if data.get("material_id"):
            material = next((item for item in materials
                             if item.get("id") ==
                             int(data["material_id"])), None)
        elif materials:
            material = materials[-1]
        latest = study_latest.bring_up_to_date(
            data.get("topic") or "", material=material,
            assignment=entry)
        if entry.get("id"):
            entry["latest_web"] = latest
        _record_latest_sources(agent, latest)
        agent.save()
        return {"assignment": entry, "latest": latest,
                "study": _public_study(study)}
    if action == "assignment_step":
        for entry in study["assignments"]:
            if entry["id"] == int(data["id"]):
                step = int(data["step"])
                done = set(entry.get("done_steps") or [])
                done.symmetric_difference_update({step})
                entry["done_steps"] = sorted(done)
                agent.save()
                return {"assignment": entry, "study": _public_study(study)}
        raise ValueError("no such assignment")
    if action == "plan":
        return {"plan": study_mod.study_plan(
            int(data.get("days") or 7),
            int(data.get("minutes") or 50))}
    if action == "flashcards":
        cards = study_mod.flashcards_from_notes(
            _require(data, "text", str))
        for card in cards:
            card.update(id=agent._id(), box=1,
                        due=_dt.date.today().isoformat(), reviews=0)
            study["flashcards"].append(card)
        agent.save()
        return {"added": len(cards), "study": _public_study(study)}
    if action == "review":
        for card in study["flashcards"]:
            if card["id"] == int(data["id"]):
                card.update(study_mod.review_card(
                    card, bool(data.get("known"))))
                agent.save()
                return {"card": card, "study": _public_study(study)}
        raise ValueError("no such flashcard")
    if action == "source":
        entry = {"id": agent._id(),
                 "author": data.get("author") or "",
                 "year": data.get("year") or "",
                 "title": _require(data, "title", str),
                 "source": data.get("source") or "",
                 "url": data.get("url") or "",
                 "notes": data.get("notes") or ""}
        entry["check"] = study_mod.source_check(entry)
        entry["reference"] = study_mod.citation(
            data.get("style") or "apa", entry["author"],
            entry["year"], entry["title"], entry["source"],
            entry["url"])["reference"]
        study["sources"].append(entry)
        agent.save()
        return {"source": entry, "study": _public_study(study)}
    if action == "cite":
        result = study_mod.citation(
            data.get("style") or "apa", data.get("author") or "",
            data.get("year") or "", data.get("title") or "",
            data.get("source") or "", data.get("url") or "",
            data.get("accessed") or "")
        study["citations"].append(result)
        agent.save()
        return {"citation": result, "study": _public_study(study)}
    if action == "lesson":
        return {"lesson": study_mod.lesson_plan(
            _require(data, "topic", str),
            int(data.get("minutes") or 60),
            data.get("level") or "")}
    if action == "rubric":
        return {"rubric": study_mod.rubric(data.get("criteria") or [])}
    if action == "deck":
        # Prepared in the background: brain-enhanced when a brain
        # is connected, template otherwise. Poll action=jobs.
        job = {"id": agent._id(), "status": "preparing",
               "prompt": _require(data, "prompt", str),
               "mode": data.get("mode") or study["mode"],
               "slides": int(data.get("slides") or 8),
               "created": _dt.datetime.now().isoformat(
                   timespec="minutes"),
               "deck": None, "error": ""}
        study["jobs"].append(job)
        agent.save()
        brains = (ctx or {}).get("brains")
        sources = list(study["sources"])

        def prepare():
            try:
                brain_text, cost = None, None
                if brains and brains.active_brain()[0]:
                    result = brains.chat(
                        "You prepare honest study outlines.",
                        study_deck.brain_prompt(
                            job["prompt"], job["mode"],
                            job["slides"]))
                    brain_text = result["reply"]
                    cost = result.get("est_cost_usd")
                job["deck"] = study_deck.build_deck(
                    job["prompt"], job["mode"], job["slides"],
                    sources=sources, brain_text=brain_text)
                job["est_cost_usd"] = cost
                job["status"] = "ready"
            except Exception as exc:  # template fallback, labelled
                try:
                    job["deck"] = study_deck.build_deck(
                        job["prompt"], job["mode"], job["slides"],
                        sources=sources)
                    job["status"] = "ready"
                    job["error"] = f"brain unavailable ({exc}); " \
                                   "template used"
                except Exception as exc2:
                    job["status"] = "failed"
                    job["error"] = str(exc2)
            agent.save()

        threading.Thread(target=prepare, daemon=True,
                         name="aanvi-study-deck").start()
        return {"job": {k: v for k, v in job.items()
                        if k != "deck"}}
    if action == "planner":
        return {"planner": study_mod.planner(study),
                "meet_link": study.get("meet_link", ""),
                "study": _public_study(study)}
    if action == "session":
        entry = {"id": agent._id(),
                 "title": _require(data, "title", str),
                 "when": _require(data, "when", str),
                 "meet": data.get("meet") or study.get(
                     "meet_link", "")}
        study.setdefault("sessions", []).append(entry)
        agent.add_task(f"Study: {entry['title']}",
                       due=entry["when"][:10],
                       remind_at=entry["when"])
        agent.save()
        return {"session": entry,
                "planner": study_mod.planner(study),
                "google_link": study_mod.google_calendar_link(
                    entry["title"], entry["when"],
                    ("Join: " + entry["meet"]) if entry["meet"]
                    else "")}
    if action == "meet":
        link = _require(data, "link", str).strip()
        if not link.lower().startswith("https://"):
            raise ValueError("Meet link must start with https://")
        study["meet_link"] = link
        agent.save()
        return {"meet_link": link}
    if action == "quiz":
        import datetime as _dt
        return {"quiz": study_mod.make_quiz(
            study["flashcards"], int(data.get("count") or 5),
            seed=_dt.date.today().toordinal())}
    if action == "sync_reminders":
        made = 0
        for entry in study["assignments"]:
            if entry.get("due"):
                agent.add_task(f"Assignment: {entry['title']}",
                               due=entry["due"],
                               remind_at=entry["due"] + "T09:00")
                made += 1
        agent.save()
        return {"synced": made}
    if action == "language_progress":
        import study_materials
        return {"language_progress": study_materials.language_progress(
            agent.learn, study.get("flashcards", []),
            study.get("attempts", [])),
                "study": _public_study(study)}
    if action == "material_latest":
        import study_latest
        materials = study.get("materials") or []
        material = None
        if data.get("id"):
            material = next((item for item in materials
                             if item.get("id") == int(data["id"])), None)
            if not material:
                raise ValueError("upload study material first")
        elif materials:
            material = materials[-1]
        latest = study_latest.bring_up_to_date(
            data.get("topic") or "", material=material)
        if material:
            material["latest_web"] = latest
        _record_latest_sources(agent, latest)
        agent.save()
        return {"latest": latest,
                "material": (_material_summary(material)
                             if material else None),
                "study": _public_study(study)}
    if action in ("material_text", "material_plan",
                  "material_plan_done", "material_quiz",
                  "material_done", "material_retest",
                  "material_quiz_score", "material_paper",
                  "material_delete"):
        import study_materials
        if action == "material_text":
            material = _add_material(
                agent, data.get("filename") or "pasted-notes.txt",
                _require(data, "text", str), "text",
                data.get("subject") or "", data.get("days") or 7,
                data.get("minutes") or 50)
            return {"material": _material_summary(material),
                    "study": _public_study(study)}
        materials = study.setdefault("materials", [])
        material = next((m for m in materials
                         if m.get("id") == int(data.get("id") or
                                               (materials[-1]["id"]
                                                if materials else 0))),
                        None)
        if not material:
            raise ValueError("upload study material first")
        if action == "material_delete":
            materials.remove(material)
            agent.save()
            return {"deleted": material["id"],
                    "study": _public_study(study)}
        if action == "material_plan":
            material["plan"] = study_materials.finish_plan(
                material, int(data.get("days") or 7),
                int(data.get("minutes") or 50))
            agent.save()
            return {"material": _material_summary(material),
                    "plan": material["plan"],
                    "study": _public_study(study)}
        if action == "material_plan_done":
            session = next((x for x in material.get("plan", {})
                            .get("sessions", [])
                            if x["id"] == int(data.get("session") or 0)),
                           None)
            if not session:
                raise ValueError("no such plan session")
            session["done"] = bool(data.get("done", True))
            agent.save()
            return {"material": _material_summary(material),
                    "study": _public_study(study)}
        if action in ("material_quiz", "material_done",
                      "material_retest"):
            seed = int(data.get("seed") or
                       _dt.date.today().toordinal())
            loop = material.setdefault("study_loop", {})
            if action == "material_done":
                quiz = study_materials.done_studying_quiz(
                    material, seed=seed)
                mode = "done"
                loop.update({"status": "testing", "mode": mode,
                             "round": int(loop.get("round") or 0) + 1})
            elif action == "material_retest":
                weak_ids = data.get("weak_section_ids") or \
                    loop.get("weak_section_ids") or []
                weak = data.get("weak_sections") or \
                    loop.get("weak_sections") or []
                if not weak_ids and not weak:
                    raise ValueError(
                        "No weak parts saved. Tap I am done studying first.")
                quiz = study_materials.retest_quiz(
                    material, weak_section_ids=weak_ids,
                    weak_sections=weak, seed=seed)
                mode = "retest"
                loop.update({"status": "retesting", "mode": mode,
                             "round": int(loop.get("round") or 0) + 1})
            else:
                quiz = study_materials.material_quiz(
                    material, int(data.get("count") or 8), seed=seed)
                mode = "quiz"
                loop.update({"status": "testing", "mode": mode})
            material["last_quiz"] = quiz
            material["last_quiz_mode"] = mode
            agent.save()
            return {"quiz": quiz, "mode": mode,
                    "study_loop": dict(loop),
                    "material_id": material["id"],
                    "material": _material_summary(material)}
        if action == "material_quiz_score":
            quiz = material.get("last_quiz") or []
            if not quiz:
                raise ValueError("start a material quiz first")
            result = study_materials.score_attempt(
                quiz, data.get("answers") or {}, material=material)
            loop = material.setdefault("study_loop", {})
            loop.update({
                "status": "strong" if result["strong"] else "restudy",
                "mode": material.get("last_quiz_mode") or "quiz",
                "last_percent": result["percent"],
                "weak_sections": result["weak_sections"],
                "weak_section_ids": result["weak_section_ids"],
                "strong_sections": result["strong_sections"],
                "restudy_plan": result["restudy_plan"],
            })
            attempt = {"id": agent._id(),
                       "material_id": material["id"],
                       "date": _dt.date.today().isoformat(),
                       "mode": loop["mode"],
                       "round": loop.get("round"),
                       **{k: result[k] for k in
                          ("score", "of", "percent", "weak_sections",
                           "weak_section_ids", "strong")}}
            study.setdefault("attempts", []).append(attempt)
            agent.save()
            return {"result": result, "attempt": attempt,
                    "study_loop": dict(loop),
                    "language_progress":
                        study_materials.language_progress(
                            agent.learn, study.get("flashcards", []),
                            study.get("attempts", [])),
                    "study": _public_study(study)}
        if action == "material_paper":
            paper = study_materials.question_paper(
                material, int(data.get("minutes") or 60),
                seed=int(data.get("seed") or
                         _dt.date.today().toordinal()))
            paper["id"] = agent._id()
            paper["created"] = _dt.date.today().isoformat()
            study.setdefault("papers", []).append(paper)
            agent.save()
            return {"paper": paper, "material_id": material["id"],
                    "study": _public_study(study)}
    if action == "jobs":
        return {"jobs": [{**{k: v for k, v in job.items()
                             if k != "deck"},
                          "deck_title": (job.get("deck") or {})
                                        .get("title"),
                          "deck_source": (job.get("deck") or {})
                                         .get("source"),
                          "slide_count": len(
                              (job.get("deck") or {})
                              .get("slides") or [])}
                         for job in study["jobs"]]}
    raise ValueError(f"unknown study action {action!r}")


def make_server(host="127.0.0.1", port=8765, agent=None, profiles=None,
                llm=None, data_dir=None, background_checks=False,
                require_auth=None, backup=None):
    # Hosted beyond this device (Docker / SnapDeploy bind 0.0.0.0):
    # guest workspace is off, a profile is required for every API.
    # Local loopback keeps the easy guest try-out.
    if require_auth is None:
        require_auth = (
            os.environ.get("AANVI_REQUIRE_AUTH", "").lower()
            in ("1", "true", "yes")
            or host not in ("127.0.0.1", "localhost", "::1"))
    """Build (but do not start) the demo server; port 0 picks a free one.

    Guests share one agent; each logged-in profile gets its own agent
    (own GLANCE memory, tasks, lists, NEAR), so profiles never mix.
    """
    if backup is None and data_dir:
        backup = BackupManager.from_env(data_dir)
    if backup is not None and data_dir:
        # Host lost its disk: bring profiles and data back first.
        backup.restore_if_empty()
        # Automatic by default: existing data saves itself on startup,
        # nobody has to tap Back up now after a restart.
        backup.startup_backup(background=True)
    profiles = profiles if profiles is not None else ProfileStore(
        os.path.join(data_dir, "profiles.db") if data_dir else ":memory:")
    llm = llm if llm is not None else LocalLLM()
    guest_db = (os.path.join(data_dir, "guest.db")
                if data_dir else ":memory:")
    agents = {"guest": agent if agent is not None else Aanvi(guest_db)}
    managers = {}
    brain_stores = {}
    lock = threading.Lock()
    auth_attempts = {}

    def brains_for(profile):
        name = profile["username"] if profile else "guest"
        if name not in brain_stores:
            path = (os.path.join(data_dir, "brains-%s.json" % name)
                    if data_dir else None)
            brain_stores[name] = BrainStore(path)
        return brain_stores[name]

    def connectors_for(profile):
        name = profile["username"] if profile else "guest"
        if name not in managers:
            path = (os.path.join(data_dir, "connectors-%s.json" % name)
                    if data_dir else None)
            managers[name] = ConnectorManager(ConnectorStore(path))
        return managers[name]

    def agent_for(profile):
        if not profile:
            return agents["guest"]
        username = profile["username"]  # regex-validated at register
        if username not in agents:
            db = (os.path.join(data_dir, username + ".db")
                  if data_dir else ":memory:")
            agents[username] = Aanvi(db)
        return agents[username]

    class Handler(BaseHTTPRequestHandler):
        def end_headers(self):
            # Every response, including downloads and redirects.
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Referrer-Policy", "same-origin")
            self.send_header(
                "Permissions-Policy",
                "camera=(self), microphone=(self), geolocation=()")
            if self.headers.get("X-Forwarded-Proto", "") == "https":
                self.send_header(
                    "Strict-Transport-Security",
                    "max-age=31536000; includeSubDomains")
            super().end_headers()

        def _origin_ok(self):
            origin = self.headers.get("Origin", "")
            if not origin:
                return True
            return urlsplit(origin).netloc == self.headers.get("Host", "")

        def _auth_gate(self, profile):
            """True when this request may proceed."""
            if require_auth and not profile:
                self._send_json(
                    401, {"error": "create a profile or log in first"})
                return False
            return True

        def _rate_limited(self, key, limit, window=600):
            now = time.time()
            hits = [t for t in auth_attempts.get(key, [])
                    if now - t < window]
            auth_attempts[key] = hits
            return len(hits) >= limit

        def _record_attempt(self, key):
            auth_attempts.setdefault(key, []).append(time.time())

        def _send(self, status, body, content_type, cookie=None):
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            if cookie:
                for one in (cookie if isinstance(cookie, list)
                            else [cookie]):
                    self.send_header("Set-Cookie", one)
            self.end_headers()
            self.wfile.write(body)

        def _send_json(self, status, payload):
            cookie = None
            if isinstance(payload, dict):
                token = payload.pop("_set_cookie", None)
                if token:
                    secure = ("; Secure" if self.headers.get(
                        "X-Forwarded-Proto", "") == "https" else "")
                    cookie = [
                        f"aanvi_session={token}; HttpOnly; "
                        "SameSite=Lax; Path=/; Max-Age=7776000" + secure]
                    profile = payload.get("profile") or {}
                    if profile.get("username"):
                        # Username only, readable by the page, so the
                        # login form remembers it even if localStorage
                        # was cleared or Safari/PWA storage differs.
                        cookie.append(
                            "aanvi_username="
                            + urllib.parse.quote(profile["username"])
                            + "; SameSite=Lax; Path=/; "
                              "Max-Age=7776000" + secure)
                elif payload.pop("_clear_cookie", None):
                    cookie = ("aanvi_session=; HttpOnly; SameSite=Lax; "
                              "Path=/; Max-Age=0")
            self._send(status, json.dumps(payload, default=str).encode(),
                       "application/json", cookie)

        def _token(self):
            auth = self.headers.get("Authorization", "")
            if auth.startswith("Bearer "):
                return auth[len("Bearer "):].strip()
            for part in self.headers.get("Cookie", "").split(";"):
                name, _, value = part.strip().partition("=")
                if name == "aanvi_session":
                    return value
            return None

        def _redirect_uri(self):
            base = os.environ.get("AANVI_PUBLIC_URL", "").rstrip("/")
            if not base:
                base = "http://" + self.headers.get(
                    "Host", "127.0.0.1:8765")
            return base + "/api/connectors/oauth/callback"

        def do_GET(self):
            path = self.path.split("?", 1)[0]
            if path in ("/api/connectors/oauth/start",
                        "/api/connectors/oauth/callback"):
                query = parse_qs(urlsplit(self.path).query)
                try:
                    with lock:
                        profile = profiles.profile_for_token(
                            self._token())
                        if not self._auth_gate(profile):
                            return
                        manager = connectors_for(profile)
                        if path.endswith("/start"):
                            url = manager.oauth_start_url(
                                query.get("service", [""])[0],
                                self._redirect_uri())
                            self.send_response(302)
                            self.send_header("Location", url)
                            self.send_header("Content-Length", "0")
                            self.end_headers()
                        else:
                            if query.get("error"):
                                raise ValueError(
                                    "sign-in was cancelled")
                            result = manager.oauth_callback(
                                query.get("code", [""])[0],
                                query.get("state", [""])[0])
                            self.send_response(302)
                            self.send_header(
                                "Location",
                                "/#apps?connected=" + result["service"])
                            self.send_header("Content-Length", "0")
                            self.end_headers()
                except (ValueError, TypeError, RuntimeError) as exc:
                    self.send_response(302)
                    self.send_header(
                        "Location", "/#apps?error="
                        + urllib.parse.quote(str(exc)))
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                return
            if path == "/api/study/download":
                import study_deck
                query = parse_qs(urlsplit(self.path).query)
                try:
                    job_id = int(query.get("id", ["0"])[0])
                except ValueError:
                    job_id = 0
                fmt = query.get("format", ["md"])[0]
                with lock:
                    profile = profiles.profile_for_token(
                        self._token())
                    if not self._auth_gate(profile):
                        return
                    agent = agent_for(profile)
                    if query.get("paper"):
                        import study_materials
                        try:
                            paper_id = int(query["paper"][0])
                        except ValueError:
                            paper_id = 0
                        paper = next((x for x in agent.study.get(
                            "papers", []) if x.get("id") == paper_id), None)
                        if not paper:
                            self._send_json(404, {"error": "paper not found"})
                            return
                        body = study_materials.paper_markdown(
                            paper,
                            include_answers=query.get("answers", ["0"])[0]
                            in ("1", "true", "yes")).encode()
                        self.send_response(200)
                        self.send_header("Content-Type", "text/markdown")
                        self.send_header(
                            "Content-Disposition",
                            'attachment; filename="aanvi-question-paper.md"')
                        self.send_header("Content-Length", str(len(body)))
                        self.end_headers()
                        self.wfile.write(body)
                        return
                    job = next((j for j in agent.study["jobs"]
                                if j["id"] == job_id), None)
                if fmt != "ics" and (not job or not job.get("deck")):
                    self._send_json(404, {"error": "deck not ready"})
                    return
                deck = (job or {}).get("deck") or {}
                if fmt == "ics":
                    import study as study_mod
                    events = ([{"title": "Assignment: " + a["title"],
                                "due": a.get("due")}
                               for a in agent.study["assignments"]]
                              + agent.study.get("sessions", []))
                    body, kind = study_mod.ics_bytes(events), \
                        "text/calendar"
                    self.send_response(200)
                    self.send_header("Content-Type", kind)
                    self.send_header(
                        "Content-Disposition",
                        'attachment; filename="aanvi-study.ics"')
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                    return
                if fmt == "pptx":
                    body, kind = study_deck.pptx_bytes(deck), \
                        "application/vnd.openxmlformats-" \
                        "officedocument.presentationml.presentation"
                elif fmt == "docx":
                    body, kind = study_deck.docx_bytes(deck), \
                        "application/vnd.openxmlformats-" \
                        "officedocument.wordprocessingml.document"
                else:
                    fmt, body, kind = "md", study_deck.markdown(
                        deck).encode(), "text/markdown"
                self.send_response(200)
                self.send_header("Content-Type", kind)
                self.send_header(
                    "Content-Disposition",
                    f'attachment; filename="aanvi-study.{fmt}"')
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            if path == "/":
                self._send(200, _INDEX, "text/html; charset=utf-8")
            elif path == "/manifest.webmanifest":
                self._send(200, MANIFEST_JSON.encode(),
                           "application/manifest+json")
            elif path == "/sw.js":
                self._send(200, SERVICE_WORKER_JS.encode(),
                           "text/javascript; charset=utf-8")
            elif path in ("/icon-192.png", "/icon-512.png"):
                size = 192 if "192" in path else 512
                self._send(200, icon_png(size), "image/png")
            elif path == "/icon.svg":
                self._send(200, ICON_SVG.encode(), "image/svg+xml")
            elif path == "/health":
                self._send_json(200, {"ok": True, "app": "aanvi"})
            else:
                self._send_json(404, {"error": "not found"})

        def do_POST(self):
            if not self._origin_ok():
                self._send_json(403, {"error": "bad origin"})
                return
            path = self.path.split("?", 1)[0]
            if path != "/command" and not path.startswith("/api/"):
                self._send_json(404, {"error": "not found"})
                return
            try:
                length = int(self.headers.get("Content-Length", 0))
            except ValueError:
                self._send_json(400, {"error": "bad Content-Length"})
                return
            if path in ("/api/fintrace/upload", "/api/study/upload",
                        "/api/transcribe"):
                cap = (MAX_AUDIO_BYTES if path == "/api/transcribe"
                       else MAX_UPLOAD_BYTES)
                if length < 0 or length > cap:
                    self._send_json(413, {"error": "file too large"})
                    return
                query = parse_qs(urlsplit(self.path).query)
                try:
                    with lock:
                        upload_profile = profiles.profile_for_token(
                            self._token())
                        if not self._auth_gate(upload_profile):
                            return
                        upload_agent = agent_for(upload_profile)
                        raw = self.rfile.read(length)
                        if path == "/api/transcribe":
                            result = brains_for(upload_profile).transcribe(
                                raw,
                                self.headers.get("Content-Type",
                                                 "audio/mp4"),
                                query.get("lang", ["en"])[0])
                        elif path == "/api/study/upload":
                            result = handle_study_upload(
                                upload_agent,
                                query.get("filename", [""])[0], raw,
                                subject=query.get("subject", [""])[0],
                                days=int(query.get("days", ["7"])[0]),
                                minutes=int(query.get(
                                    "minutes", ["50"])[0]))
                        else:
                            threshold = float(query.get(
                                "threshold", ["10000"])[0])
                            expected = float(query.get(
                                "expected", ["0"])[0])
                            result = handle_upload(
                                query.get("filename", [""])[0], raw,
                                threshold, expected, agent=upload_agent)
                except (ValueError, TypeError) as exc:
                    self._send_json(400, {"error": str(exc)})
                    return
                self._send_json(200, result)
                return
            cap = MAX_SYNC_BYTES if path == "/api/sync" else MAX_BODY_BYTES
            if length < 0 or length > cap:
                self._send_json(413, {"error": "body too large"})
                return
            try:
                data = json.loads(self.rfile.read(length) or b"{}")
            except (json.JSONDecodeError, UnicodeDecodeError):
                self._send_json(400, {"error": "body must be JSON"})
                return
            if not isinstance(data, dict):
                self._send_json(400, {"error": "body must be a JSON object"})
                return
            try:
                with lock:  # serialized: profiles/agents stay consistent
                    token = self._token()
                    profile = profiles.profile_for_token(token)
                    is_auth = path == "/api/auth" and data.get(
                        "action") in ("register", "login", "logout", "me")
                    if not is_auth and not self._auth_gate(profile):
                        return
                    if path == "/api/auth" and data.get("action") in (
                            "register", "login"):
                        ip = self.client_address[0]
                        key = (data["action"], ip,
                               "" if data["action"] == "register" else
                               str(data.get("username", "")).lower())
                        limit = 5 if data["action"] == "register" else 10
                        if self._rate_limited(key, limit):
                            self._send_json(
                                429, {"error": "too many tries, "
                                               "wait a few minutes"})
                            return
                        self._record_attempt(key)
                    agent = agent_for(profile)
                    # Joined partner: NEAR reads/writes the shared
                    # (inviter's) space; everything else stays theirs.
                    if path == "/api/near" and profile and \
                            data.get("action") != "invite_accept":
                        owner = profiles.near_owner_for(
                            profile["username"])
                        if owner:
                            agent = agent_for({"username": owner})
                    if path == "/command":
                        if not isinstance(data.get("text"), str):
                            self._send_json(
                                400, {"error": 'expected {"text": "..."}'})
                            return
                        result = agent.command(data["text"])
                    else:
                        result = handle_api(agent, path, data, {
                            "profiles": profiles, "llm": llm,
                            "profile": profile, "token": token,
                            "agent_for_username": lambda u: agent_for(
                                {"username": u}),
                            "connectors": connectors_for(profile),
                            "brains": brains_for(profile),
                            "require_auth": require_auth,
                            "backup": backup})
            except KeyError:
                self._send_json(404, {"error": "not found"})
                return
            except (ValueError, TypeError) as exc:
                self._send_json(400, {"error": str(exc)})
                return
            if backup is not None and data.get("action") not in (
                    "status", "export", "me", "list", "state"):
                if path == "/api/auth" and data.get("action") in (
                        "register", "login", "update"):
                    # Profile first: save now, not after a debounce a
                    # redeploy could beat. Failure is reported, the
                    # login itself still stands on this host.
                    saved = backup.backup_now()
                    if isinstance(result, dict):
                        result["backup"] = {
                            **backup.status(), "saved_now": saved["ok"]}
                else:
                    backup.mark_dirty()
            elif path == "/api/auth" and data.get("action") in (
                    "register", "login") and isinstance(result, dict):
                result["backup"] = {"on": False, "automatic": True,
                    "selected": True, "setup_needed": True,
                    "redeploy_safe": False,
                    "warning": ("Automatic backup is off on this "
                                "host: a redeploy can erase this "
                                "profile. Download your data and ask "
                                "the operator to set up Turso backup.")}
            self._send_json(200, result)

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer((host, port), Handler)
    if background_checks:
        # Aanvi alone, owner not looking: due checks run read-only
        # while this server is awake. Phone closed / Mac asleep =
        # checks sleep too; results wait in BROWSER + daily brief.
        def _watch():
            import time as _time
            while True:
                _time.sleep(30)
                try:
                    with lock:
                        for profile_agent in list(agents.values()):
                            profile_agent.run_due_checks()
                except Exception:
                    pass  # one bad check never kills the watcher
        threading.Thread(target=_watch, daemon=True,
                         name="aanvi-background-checks").start()
    return server


if __name__ == "__main__":
    data_dir = os.environ.get("AANVI_DATA_DIR", "data")
    os.makedirs(data_dir, exist_ok=True)
    # Local by default. Set AANVI_HOST=0.0.0.0 only on a network you
    # trust (home Wi-Fi / Tailscale) or behind a cloud host's HTTPS;
    # then always use a profile password. PORT is honoured for
    # free-cloud hosts that assign one.
    host = os.environ.get("AANVI_HOST", "127.0.0.1")
    port = int(os.environ.get("PORT",
                              os.environ.get("AANVI_PORT", "8765")))
    server = make_server(host=host, port=port, data_dir=data_dir,
                         background_checks=True)
    print(f"AI Portfolio UI on http://{host}:{port} (Ctrl-C to stop)")
    if host not in ("127.0.0.1", "localhost", "::1"):
        print("Reachable beyond this device: use a profile password "
              "and a trusted network / HTTPS only.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.shutdown()
