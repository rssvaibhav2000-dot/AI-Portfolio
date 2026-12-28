import json
import os
import tempfile
import unittest

from glance.store import MemoryStore


class TestCaptureRecall(unittest.TestCase):
    def setUp(self):
        self.store = MemoryStore()

    def tearDown(self):
        self.store.close()

    def test_recall_with_provenance(self):
        self.store.capture("Vaibhav lives in Berlin and writes novels",
                           "chat", "profile")
        results = self.store.recall("where Berlin novels")
        self.assertTrue(results)
        self.assertEqual(results[0]["provenance"], "chat")
        self.assertGreater(results[0]["score"], 0)
        self.assertNotIn("hash", results[0])

    def test_recall_ranks_relevant_first_and_respects_limit(self):
        self.store.capture("train platform nine at the station")
        self.store.capture("train timetable for tomorrow morning")
        self.store.capture("cooking rice and dal for dinner")
        results = self.store.recall("train platform", limit=1)
        self.assertEqual(len(results), 1)
        self.assertIn("platform", results[0]["text"])

    def test_recall_no_match_and_empty_store(self):
        self.assertEqual(self.store.recall("anything"), [])
        self.store.capture("hello world again")
        self.assertEqual(self.store.recall("zebra quantum"), [])
        self.assertEqual(self.store.recall("the and of"), [])

    def test_dedupe_case_and_whitespace_insensitive(self):
        first = self.store.capture("Same   text here")
        second = self.store.capture("same text here")
        self.assertTrue(first["stored"])
        self.assertTrue(second["duplicate"])
        self.assertEqual(first["id"], second["id"])

    def test_capture_rejects_empty_and_non_string(self):
        for bad in ("", "   ", None, 42):
            with self.assertRaises((ValueError, TypeError)):
                self.store.capture(bad)

    def test_recall_rejects_bad_limit(self):
        for bad in (0, -1, 1.5, True, "5"):
            with self.assertRaises(ValueError):
                self.store.recall("x", limit=bad)


class TestPermissions(unittest.TestCase):
    def setUp(self):
        self.store = MemoryStore()

    def tearDown(self):
        self.store.close()

    def test_denied_source_cannot_capture(self):
        self.store.set_permission("secret", False)
        result = self.store.capture("x y z", "secret")
        self.assertFalse(result["stored"])
        self.assertEqual(result["reason"], "permission_denied")

    def test_revoked_source_hidden_everywhere(self):
        self.store.capture("the meeting is confirmed on friday morning",
                           "vault")
        self.store.capture("the meeting is not confirmed on friday morning",
                           "vault")
        self.store.capture("public note about trains", "chat")
        self.assertTrue(self.store.contradictions())
        self.store.set_permission("vault", False)
        self.assertEqual(self.store.recall("meeting friday"), [])
        self.assertEqual(self.store.contradictions(), [])
        exported = json.loads(self.store.export_json())
        self.assertEqual([item["source"] for item in exported], ["chat"])

    def test_regranting_permission_restores_visibility(self):
        self.store.capture("hidden gem memory", "vault")
        self.store.set_permission("vault", False)
        self.assertEqual(self.store.recall("hidden gem"), [])
        self.store.set_permission("vault", True)
        self.assertTrue(self.store.recall("hidden gem"))


class TestSummarizeContradictions(unittest.TestCase):
    def setUp(self):
        self.store = MemoryStore()

    def tearDown(self):
        self.store.close()

    def test_summarize_picks_top_sentence(self):
        summary = self.store.summarize(
            "Cats sleep all day. Dogs bark. Birds fly. Fish swim.", 1)
        self.assertIn("Cats sleep", summary)

    def test_summarize_short_text_unchanged(self):
        self.assertEqual(self.store.summarize("One. Two.", 3), "One. Two.")
        self.assertEqual(self.store.summarize("", 3), "")

    def test_summarize_rejects_bad_max(self):
        for bad in (0, -1, 2.5, False):
            with self.assertRaises(ValueError):
                self.store.summarize("One. Two.", bad)

    def test_contradiction_detection(self):
        self.store.capture("the meeting is confirmed on friday morning")
        self.store.capture("the meeting is not confirmed on friday morning")
        self.store.capture("lunch is at noon with the team")
        pairs = self.store.contradictions()
        self.assertEqual(len(pairs), 1)
        self.assertIn("meeting", pairs[0]["shared"])


class TestImportExportPersistence(unittest.TestCase):
    def test_export_import_roundtrip(self):
        source = MemoryStore()
        source.capture("Berlin train platform nine", "chat", "travel")
        source.capture("Novel draft chapter four", "notes")
        target = MemoryStore()
        results = target.import_json(source.export_json())
        self.assertTrue(all(r["stored"] for r in results))
        self.assertTrue(target.recall("train platform"))
        # Re-importing the same export dedupes instead of duplicating.
        again = target.import_json(source.export_json())
        self.assertTrue(all(r["duplicate"] for r in again))
        source.close()
        target.close()

    def test_import_rejects_malformed(self):
        store = MemoryStore()
        for bad in ("not json", "{}", '[{"nope": 1}]', "[42]", None):
            with self.assertRaises(ValueError):
                store.import_json(bad)
        store.close()

    def test_file_backed_persistence_across_instances(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "mem.db")
            with MemoryStore(path) as store:
                store.capture("persistent memory about Berlin")
            with MemoryStore(path) as reopened:
                self.assertTrue(reopened.recall("persistent Berlin"))


if __name__ == "__main__":
    unittest.main()
