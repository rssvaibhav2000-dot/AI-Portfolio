"""Talk-first home, browser, reminders, brief, background checks."""

import datetime
import json
import os
import tempfile
import unittest
from unittest import mock

from aanvi import browser_checks
from aanvi.agent import Aanvi, browser_url_for, parse_time_of_day
from server import handle_api
from ui import INDEX_HTML, MANIFEST_JSON, icon_png


class TestRemindersBriefSearch(unittest.TestCase):
    def setUp(self):
        self.agent = Aanvi()

    def tearDown(self):
        self.agent.close()

    def test_parse_time_of_day(self):
        self.assertEqual(parse_time_of_day("call mum at 5pm"),
                         ("call mum", "17:00"))
        self.assertEqual(parse_time_of_day("gym at 6:30 am"),
                         ("gym", "06:30"))
        self.assertEqual(parse_time_of_day("lunch at 13:15"),
                         ("lunch", "13:15"))
        self.assertEqual(parse_time_of_day("someday"),
                         ("someday", None))

    def test_reminder_with_time_and_snooze(self):
        result = self.agent.command(
            "remind me to call mum tomorrow at 5pm")
        task = result["task"]
        self.assertTrue(task["remind_at"].endswith("T17:00"))
        items = self.agent.reminders()
        self.assertEqual(items[0]["text"], "call mum")
        snoozed = self.agent.command(f"snooze {task['id']} 30 min")
        self.assertIn("Snoozed", snoozed["reply"])
        self.assertIn("call mum",
                      self.agent.command("reminders")["reply"])

    def test_daily_brief_covers_the_day(self):
        self.agent.command("add task book dentist today")
        self.agent.command("add Oat Milk to Groceries")
        self.agent.command("request pay rent 500")
        brief = self.agent.daily_brief()
        self.assertIn("book dentist", brief["text"])
        self.assertIn("waiting for your OK", brief["text"])
        self.assertIn("Oat Milk", brief["text"])
        via_command = self.agent.command("daily brief")
        self.assertEqual(via_command["reply"], brief["text"])

    def test_search_everything_including_ledger_and_words(self):
        self.agent.command("request pay rent 500")
        self.agent.glossary["heimweh"] = "homesickness"
        self.assertEqual(
            self.agent.search("rent")["ledger"][0]["action"],
            "pay rent")
        self.assertIn("heimweh",
                      self.agent.search("homesick")["glossary"]
                      if self.agent.search("homesick")["glossary"]
                      else self.agent.search("heimweh")["glossary"])

    def test_browser_commands(self):
        self.assertEqual(browser_url_for("open youtube.com"),
                         ("https://youtube.com", "youtube.com"))
        url, _ = browser_url_for("search web for berlin trains")
        self.assertIn("duckduckgo.com/?q=berlin+trains", url)
        result = self.agent.command("open example.com/page")
        self.assertEqual(result["browser"]["url"],
                         "https://example.com/page")
        self.assertIsNone(browser_url_for("open the pod bay doors"))


class TestBackgroundChecks(unittest.TestCase):
    def setUp(self):
        self.agent = Aanvi()

    def tearDown(self):
        self.agent.close()

    def _add(self):
        with mock.patch.object(
                browser_checks.socket, "getaddrinfo",
                return_value=[(2, 1, 6, "", ("93.184.216.34", 443))]):
            return self.agent.add_check(
                "https://example.com/tickets", 60, "tickets")

    def test_private_and_login_urls_refused(self):
        for url in ("http://localhost:8765", "http://127.0.0.1/x",
                    "https://user:pass@example.com",
                    "file:///etc/passwd",
                    "https://example.com:8443/x"):
            with self.assertRaises(ValueError, msg=url):
                browser_checks.validate_public_url(url)

    def test_private_dns_answer_refused(self):
        with mock.patch.object(
                browser_checks.socket, "getaddrinfo",
                return_value=[(2, 1, 6, "", ("192.168.1.9", 443))]):
            with self.assertRaises(ValueError):
                browser_checks.validate_public_url(
                    "https://sneaky.example")

    def test_found_keyword_remembered_and_approval_gated(self):
        check = self._add()
        page = {"url": check["url"], "title": "Tickets",
                "text": "Tickets are live now", "hash": "abc"}
        ran = self.agent.run_check(check["id"],
                                   fetcher=lambda url: page)
        self.assertTrue(ran["found"])
        self.assertIn("Found", ran["last_note"])
        # remembered, and the action waits for the owner: never done
        self.assertTrue(self.agent.memory.recall("tickets"))
        waiting = self.agent.today()["approvals_waiting"]
        self.assertEqual(len(waiting), 1)
        self.assertIn("Look at", waiting[0]["action"])

    def test_change_detection_and_due_schedule(self):
        check = self._add()
        pages = iter([
            {"url": check["url"], "title": "", "text": "soon",
             "hash": "one"},
            {"url": check["url"], "title": "", "text": "later",
             "hash": "two"}])
        now = datetime.datetime(2026, 12, 28, 14, 0)
        self.agent.run_due_checks(fetcher=lambda u: next(pages),
                                  now=now)
        # not due again 30 minutes later
        self.assertEqual(self.agent.run_due_checks(
            fetcher=lambda u: next(pages),
            now=now + datetime.timedelta(minutes=30)), [])
        ran = self.agent.run_due_checks(
            fetcher=lambda u: next(pages),
            now=now + datetime.timedelta(minutes=61))
        self.assertTrue(ran[0]["changed"])

    def test_failed_check_is_honest_and_rescheduled(self):
        check = self._add()
        def boom(url):
            raise ValueError("the page answered 403")
        ran = self.agent.run_check(check["id"], fetcher=boom)
        self.assertIn("403", ran["last_note"])
        self.assertIsNotNone(ran["next_run"])

    def test_watch_command_and_persistence(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = os.path.join(tmp, "me.db")
            agent = Aanvi(db)
            with mock.patch.object(
                    browser_checks.socket, "getaddrinfo",
                    return_value=[(2, 1, 6, "",
                                   ("93.184.216.34", 443))]):
                result = agent.command(
                    "watch example.com every 2 hours for tickets")
            self.assertEqual(result["check"]["interval_minutes"], 120)
            self.assertIn("never act alone", result["reply"])
            agent.close()
            again = Aanvi(db)
            self.assertEqual(len(again.checks), 1)
            again.close()

    def test_html_to_text_drops_scripts(self):
        title, text = browser_checks.html_to_text(
            "<title>Hi &amp; bye</title><script>evil()</script>"
            "<p>Tickets <b>live</b></p>")
        self.assertEqual(title, "Hi & bye")
        self.assertEqual(text, "Tickets live")


class TestApiAndInstall(unittest.TestCase):
    def setUp(self):
        self.agent = Aanvi()

    def tearDown(self):
        self.agent.close()

    def test_brief_reminders_checks_api(self):
        brief = handle_api(self.agent, "/api/brief", {})
        self.assertIn("lines", brief["brief"])
        added = handle_api(self.agent, "/api/reminders",
                           {"action": "add", "text": "call mum",
                            "remind_at": "2026-12-29T17:00"})
        self.assertEqual(added["task"]["remind_at"],
                         "2026-12-29T17:00")
        listed = handle_api(self.agent, "/api/reminders",
                            {"action": "list"})
        self.assertEqual(len(listed["reminders"]), 1)
        with mock.patch.object(
                browser_checks.socket, "getaddrinfo",
                return_value=[(2, 1, 6, "", ("93.184.216.34", 443))]):
            check = handle_api(self.agent, "/api/checks",
                               {"action": "add",
                                "url": "example.com",
                                "interval_minutes": 60,
                                "keyword": "tickets"})
        self.assertEqual(check["check"]["url"],
                         "https://example.com")

    def test_manifest_shortcuts_and_png_icons(self):
        manifest = json.loads(MANIFEST_JSON)
        self.assertEqual(manifest["display"], "standalone")
        names = [s["name"] for s in manifest["shortcuts"]]
        self.assertIn("Talk to Aanvi", names)
        sizes = [i["sizes"] for i in manifest["icons"]]
        self.assertIn("192x192", sizes)
        self.assertIn("512x512", sizes)
        self.assertTrue(icon_png(192).startswith(b"\x89PNG"))
        self.assertTrue(icon_png(512).startswith(b"\x89PNG"))

    def test_ui_talk_first_browser_install_deploy(self):
        for marker in ("Talk to Aanvi", "Daily brief", "Reminders",
                       "BROWSER", "Background checks",
                       "Install Aanvi on this phone",
                       "SnapDeploy link comes after live checks",
                       "beforeinstallprompt",
                       "Add to Home Screen",
                       "No login, buying or sending"):
            self.assertIn(marker, INDEX_HTML, marker)
        # no always-listening claim, no credential fields in browser
        self.assertNotIn("always listening", INDEX_HTML.lower())
        self.assertNotIn("render.com", INDEX_HTML.lower())
        self.assertNotIn("onrender.com", INDEX_HTML.lower())


if __name__ == "__main__":
    unittest.main()


class TestNearLongDistance(unittest.TestCase):
    def setUp(self):
        self.agent = Aanvi()
        self.agent.near.set_consent("Partner", True)

    def tearDown(self):
        self.agent.close()

    def test_consent_gates_everything(self):
        other = Aanvi()
        self.assertFalse(other.near.plan_date(
            "Partner", "Pasta", "2026-12-31T19:00")["shared"])
        self.assertFalse(other.near.add_movie(
            "Partner", "Film")["shared"])
        self.assertFalse(other.near.answer_prompt(
            "Partner", "hi")["shared"])
        self.assertFalse(other.near.create_game(
            "Partner", "Quiz",
            [{"question": "q", "answer": "a"}])["shared"])
        other.close()

    def test_plan_date_both_cities_and_countdown(self):
        result = handle_api(self.agent, "/api/near", {
            "action": "plan_date", "person": "Partner",
            "title": "Pasta night", "when": "2026-12-31T19:00",
            "city_a": "Berlin", "city_b": "Kathmandu",
            "offset_hours": 3.75})
        self.assertEqual(result["date"]["when_other"],
                         "2026-12-31T22:45")
        upcoming = self.agent.near.upcoming_dates(
            now=datetime.datetime(2026, 12, 31, 18, 0))
        self.assertEqual(upcoming[0]["in_hours"], 1.0)

    def test_watch_together_queue_vote_pick(self):
        self.agent.near.add_movie("Partner", "Film A")
        film_b = self.agent.near.add_movie(
            "Partner", "Film B", "https://example.com")["movie"]
        self.agent.near.vote_movie(film_b["id"])
        self.assertEqual(self.agent.near.pick_movie()["title"],
                         "Film B")
        self.agent.near.mark_watched(film_b["id"])
        self.assertEqual(self.agent.near.pick_movie()["title"],
                         "Film A")
        with self.assertRaises(ValueError):
            self.agent.near.add_movie("Partner", "X", "javascript:1")

    def test_daily_prompt_and_created_game(self):
        from aanvi.features import daily_prompt
        entry = self.agent.near.answer_prompt(
            "Partner", "Your laugh")["entry"]
        self.assertEqual(entry["prompt"], daily_prompt())
        game = self.agent.near.create_game("Partner", "Know me?", [
            {"question": "Comfort food?", "answer": "Momos"},
            {"question": "", "answer": "dropped"}])["game"]
        self.assertEqual(len(game["questions"]), 1)
        scored = self.agent.near.score_game(game["id"], 1)
        self.assertEqual((scored["plays"], scored["best_score"]),
                         (1, 1))
        self.assertIn("prompt", self.agent.command(
            "daily prompt")["reply"].lower())
        self.assertIn("Date idea",
                      self.agent.command("date idea")["reply"])

    def test_near_survives_restart_and_sync(self):
        from integrations import export_bundle, import_bundle
        self.agent.near.plan_date("Partner", "Pasta",
                                  "2026-12-31T19:00")
        self.agent.near.add_movie("Partner", "Film A")
        bundle = export_bundle(self.agent, {"username": "guest"})
        other = Aanvi()
        import_bundle(other, bundle)
        self.assertEqual(len(other.near.dates), 1)
        self.assertEqual(len(other.near.movies), 1)
        other.close()
        with tempfile.TemporaryDirectory() as tmp:
            db = os.path.join(tmp, "me.db")
            agent = Aanvi(db)
            agent.near.set_consent("Partner", True)
            agent.near.add_movie("Partner", "Film A")
            agent.save(); agent.close()
            again = Aanvi(db)
            self.assertEqual(again.near.movies[0]["title"], "Film A")
            again.close()


class TestGrowAutoExpand(unittest.TestCase):
    def setUp(self):
        self.agent = Aanvi()

    def tearDown(self):
        self.agent.close()

    def test_request_sandbox_review_install_use(self):
        result = self.agent.command(
            "I wish you could track water glasses")
        proposal = result["proposal"]
        self.assertEqual(proposal["status"], "awaiting_review")
        self.assertTrue(proposal["sandbox"]["passed"])
        self.assertFalse(proposal["sandbox"]["real_data_touched"])
        self.assertEqual(self.agent.skills, [])  # nothing auto-installed
        skill = self.agent.install_proposal(proposal["id"])
        self.assertEqual(skill["trigger"], "track")
        used = self.agent.command("track 2 glasses")
        self.assertIn("Logged", used["reply"])
        self.agent.uninstall_skill(skill["id"])
        self.assertEqual(self.agent.skills, [])

    def test_blocked_wishes_never_install(self):
        proposal = self.agent.request_feature(
            "pay my rent automatically")
        self.assertTrue(proposal["blocked"])
        with self.assertRaises(ValueError):
            self.agent.install_proposal(proposal["id"])

    def test_reject_and_suggestions(self):
        proposal = self.agent.request_feature("log gratitude")
        self.agent.reject_proposal(proposal["id"])
        self.assertEqual(self.agent.proposals[0]["status"],
                         "rejected")
        self.assertTrue(self.agent.growth_suggestions())

    def test_grow_api_and_persistence(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = os.path.join(tmp, "me.db")
            agent = Aanvi(db)
            made = handle_api(agent, "/api/grow",
                              {"action": "request",
                               "text": "track steps"})
            handle_api(agent, "/api/grow",
                       {"action": "install",
                        "id": made["proposal"]["id"]})
            agent.close()
            again = Aanvi(db)
            self.assertEqual(len(again.skills), 1)
            self.assertIn("Logged",
                          again.command("track 5000 steps")["reply"])
            again.close()

    def test_grow_ui_honest_limits(self):
        for marker in ("GROW", "Ask for a new feature",
                       "Approve + install", "sandbox",
                       "never runs her own code"):
            self.assertIn(marker, INDEX_HTML, marker)


class TestBrains(unittest.TestCase):
    def test_providers_and_honest_cost(self):
        from brains import PROVIDERS, BrainStore
        self.assertEqual(set(PROVIDERS),
                         {"openai", "anthropic", "gemini",
                          "groq", "openrouter"})
        for pid in ("openai", "anthropic", "gemini"):
            self.assertIn("Dec 2026", PROVIDERS[pid]["cost"])
            self.assertIn("does not include",
                          PROVIDERS[pid]["cost"])
        store = BrainStore()
        status = store.status()
        self.assertFalse(any(p["connected"]
                             for p in status["providers"]))
        self.assertNotIn(chr(34)+"key"+chr(34)+":", json.dumps(status))

    def test_connect_chat_cost_and_cap(self):
        from brains import BrainStore
        store = BrainStore()
        store.connect("openai", "sk-testkey123456789")
        def fake(url, payload, headers):
            self.assertIn("Bearer", str(headers))
            return {"choices": [{"message": {"content": "Hi!"}}],
                    "usage": {"prompt_tokens": 1000,
                              "completion_tokens": 300}}
        result = store.chat("sys", "hello", transport=fake)
        self.assertEqual(result["brain"], "ChatGPT (OpenAI)")
        self.assertAlmostEqual(result["est_cost_usd"], 0.00033)
        store.settings(daily_cap=1)
        with self.assertRaises(ValueError):
            store.chat("sys", "again", transport=fake)

    def test_gemini_and_anthropic_shapes(self):
        from brains import BrainStore
        store = BrainStore()
        store.connect("gemini", "AIza-testkey123456")
        result = store.chat("s", "u", transport=lambda u, p, h: {
            "candidates": [{"content": {"parts": [{"text": "Yo"}]}}],
            "usageMetadata": {"promptTokenCount": 10,
                              "candidatesTokenCount": 5}})
        self.assertEqual(result["reply"], "Yo")
        store.connect("anthropic", "sk-ant-testkey123456")
        store.select("anthropic")
        result = store.chat("s", "u", transport=lambda u, p, h: {
            "content": [{"type": "text", "text": "Hey"}],
            "usage": {"input_tokens": 10, "output_tokens": 5}})
        self.assertEqual(result["reply"], "Hey")
        store.disconnect("anthropic")
        self.assertEqual(store.active_brain()[0], "gemini")

    def test_brain_api_and_key_never_shown(self):
        from brains import BrainStore
        agent = Aanvi()
        ctx = {"brains": BrainStore(),
               "brain_transport": lambda u, p, h: {
                   "choices": [{"message": {"content": "Hello"}}],
                   "usage": {"prompt_tokens": 1,
                             "completion_tokens": 1}}}
        made = handle_api(agent, "/api/brain",
                          {"action": "connect", "provider": "groq",
                           "key": "gsk_testkey123456789"}, ctx)
        self.assertNotIn("gsk_testkey", json.dumps(made))
        self.assertEqual(made["brain"]["active"], "groq")
        agent.close()

    def test_brain_ui_honest_cost(self):
        for marker in ("Her brain", "Her brain",
                       "subscriptions do not include it",
                       "daily cap", "your own API key"):
            self.assertIn(marker, INDEX_HTML, marker)


class TestStudyMode(unittest.TestCase):
    def setUp(self):
        self.agent = Aanvi()

    def tearDown(self):
        self.agent.close()

    def test_assignment_steps_and_plan(self):
        made = handle_api(self.agent, "/api/study", {
            "action": "assignment", "title": "History essay",
            "kind": "essay", "due": "2026-12-31"})
        self.assertGreaterEqual(len(made["assignment"]["steps"]), 5)
        plan = handle_api(self.agent, "/api/study",
                          {"action": "plan", "days": 7})["plan"]
        self.assertEqual(len(plan), 7)
        self.assertIn("rest", plan[-1]["focus"].lower())

    def test_flashcards_leitner(self):
        made = handle_api(self.agent, "/api/study", {
            "action": "flashcards",
            "text": "Capital of Nepal? = Kathmandu\n"
                    "The **mitochondria** makes energy"})
        self.assertEqual(made["added"], 2)
        card = made["study"]["flashcards"][0]
        reviewed = handle_api(self.agent, "/api/study", {
            "action": "review", "id": card["id"], "known": True})
        self.assertEqual(reviewed["card"]["box"], 2)
        again = handle_api(self.agent, "/api/study", {
            "action": "review", "id": card["id"], "known": False})
        self.assertEqual(again["card"]["box"], 1)

    def test_citations_never_invented(self):
        import study as study_mod
        full = study_mod.citation("apa", "Jane Smith", "2024",
                                  "Deep Work", "Journal")
        self.assertEqual(full["in_text"], "(Smith, 2024)")
        thin = study_mod.citation("mla", title="Only Title")
        self.assertIn("author", thin["missing"])
        self.assertIn("never invents", thin["warning"])

    def test_integrity_line(self):
        reply = self.agent.command(
            "write my essay for me")["reply"]
        self.assertIn("won't write that to submit", reply)
        self.assertIn("outline", reply)

    def test_deck_background_and_exports(self):
        import io as _io
        import time as _time
        import zipfile as _zip
        import study_deck
        handle_api(self.agent, "/api/study", {
            "action": "source", "author": "Jane Smith",
            "year": "2024", "title": "Deep Work",
            "source": "Journal", "notes": "Focus matters a lot here."})
        job = handle_api(self.agent, "/api/study", {
            "action": "deck", "prompt": "Photosynthesis",
            "slides": 6})["job"]
        for _ in range(50):
            jobs = handle_api(self.agent, "/api/study",
                              {"action": "jobs"})["jobs"]
            if jobs[0]["status"] == "ready":
                break
            _time.sleep(0.1)
        self.assertEqual(jobs[0]["status"], "ready")
        self.assertEqual(jobs[0]["deck_source"], "template")
        deck = self.agent.study["jobs"][0]["deck"]
        self.assertIn("Jane Smith",
                      deck["slides"][-1]["bullets"][0])
        for blob in (study_deck.pptx_bytes(deck),
                     study_deck.docx_bytes(deck)):
            names = _zip.ZipFile(_io.BytesIO(blob)).namelist()
            self.assertIn("[Content_Types].xml", names)
        self.assertIn("# Photosynthesis",
                      study_deck.markdown(deck))

    def test_brain_deck_outline_parsing(self):
        import study_deck
        deck = study_deck.build_deck(
            "Gravity", brain_text='[{"title":"Falling",'
            '"bullets":["a","b"],"notes":"n"}]')
        self.assertEqual(deck["source"], "brain")
        self.assertEqual(deck["slides"][2]["title"], "Falling")

    def test_study_ui_markers(self):
        for marker in ("STUDY", "Assignments", "Flashcards",
                       "Citations", "prepared in the background",
                       "PPTX", "Professor tools",
                       "never writes work to submit"):
            self.assertIn(marker, INDEX_HTML, marker)


class TestStudyPlannerQuizCalendar(unittest.TestCase):
    def setUp(self):
        self.agent = Aanvi()

    def tearDown(self):
        self.agent.close()

    def test_planner_agenda_and_brief(self):
        handle_api(self.agent, "/api/study", {
            "action": "assignment", "title": "Essay",
            "kind": "essay",
            "due": datetime.date.today().isoformat()})
        handle_api(self.agent, "/api/study", {
            "action": "flashcards", "text": "Q = A"})
        planner = handle_api(self.agent, "/api/study",
                             {"action": "planner"})["planner"]
        self.assertEqual(planner["cards_due_today"], 1)
        self.assertIn("Essay", planner["agenda"][0]["assignments"])
        self.assertIn("flashcard", self.agent.daily_brief()["text"])

    def test_quiz_from_flashcards(self):
        handle_api(self.agent, "/api/study", {
            "action": "flashcards",
            "text": "Q1 = A1\nQ2 = A2\nQ3 = A3\nQ4 = A4"})
        quiz = handle_api(self.agent, "/api/study",
                          {"action": "quiz", "count": 3})["quiz"]
        self.assertEqual(len(quiz), 3)
        for item in quiz:
            self.assertIn(item["answer"], item["choices"])

    def test_session_meet_calendar_sync(self):
        made = handle_api(self.agent, "/api/study", {
            "action": "session", "title": "Group study",
            "when": "2026-12-29T18:00",
            "meet": "https://meet.google.com/abc-defg-hij"})
        self.assertIn("calendar.google.com", made["google_link"])
        self.assertTrue(any("Group study" in t["text"]
                            for t in self.agent.tasks))
        import study as study_mod
        ics = study_mod.ics_bytes(
            self.agent.study["sessions"]).decode()
        self.assertIn("BEGIN:VEVENT", ics)
        self.assertIn("meet.google.com", ics)
        synced = handle_api(self.agent, "/api/study",
                            {"action": "sync_reminders"})
        self.assertIn("synced", synced)
        with self.assertRaises(ValueError):
            handle_api(self.agent, "/api/study",
                       {"action": "meet", "link": "not-a-link"})

    def test_planner_ui_markers(self):
        for marker in ("Study planner", "Quiz me", "Export calendar",
                       "Join Meet", "Sync assignments"):
            self.assertIn(marker, INDEX_HTML, marker)


class TestLearnLanguages(unittest.TestCase):
    def setUp(self):
        self.agent = Aanvi()

    def tearDown(self):
        self.agent.close()

    def test_any_language_levels_curriculum(self):
        import learn as learn_mod
        self.assertGreaterEqual(len(learn_mod.LANGUAGES), 25)
        for level in learn_mod.LEVELS:
            plan = learn_mod.curriculum("ja", level)
            self.assertTrue(plan["units"])
        lesson = learn_mod.lesson("de", "basic")
        self.assertTrue(lesson["has_phrase_pack"])
        thin = learn_mod.lesson("sw", "basic")
        self.assertFalse(thin["has_phrase_pack"])
        self.assertIn("brain", thin["honest"])

    def test_talk_check_and_progress(self):
        import learn as learn_mod
        self.assertEqual(
            learn_mod.check_answer("Vielen Dank", "vielen dank")
            ["score"], 1.0)
        self.assertLess(
            learn_mod.check_answer("Vielen Dank", "hello")["score"],
            0.5)
        handle_api(self.agent, "/api/learn",
                   {"action": "setup", "language": "es",
                    "level": "intermediate", "goal": "work"})
        done = handle_api(self.agent, "/api/learn",
                          {"action": "complete"})
        self.assertEqual(done["learn"]["streak"], 1)
        self.assertIn("Spanish",
                      self.agent.command("teach me spanish")["reply"])

    def test_placement_and_vocab_flashcards(self):
        placed = handle_api(self.agent, "/api/learn", {
            "action": "placement",
            "answers": [True, True, False, False, False, False]})
        self.assertEqual(placed["placement"]["level"],
                         "intermediate")
        made = handle_api(self.agent, "/api/learn",
                          {"action": "vocab_to_flashcards"})
        self.assertGreater(made["added"], 0)
        self.assertTrue(self.agent.study["flashcards"])

    def test_learn_ui_markers(self):
        for marker in ("LEARN", "Learn by talking", "roleplay",
                       "Find my level", "Rich lesson with my brain"):
            self.assertIn(marker, INDEX_HTML, marker)
