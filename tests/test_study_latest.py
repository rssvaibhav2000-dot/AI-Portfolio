"""STUDY latest web sources and assignment support, mocked search."""

import datetime
import unittest
from unittest import mock

import server
import study_latest
import study_materials
from aanvi.agent import Aanvi
from ui import INDEX_HTML

TEXT = """Photosynthesis Basics
Photosynthesis is how plants convert sunlight water and carbon dioxide into glucose and oxygen inside chloroplasts. Chlorophyll absorbs light energy and drives the production of chemical energy for growth.
Light Reactions
The light reactions split water molecules and release oxygen while producing ATP and NADPH for later stages. Electron transport moves protons across the thylakoid membrane and creates a gradient.
Calvin Cycle
The Calvin cycle uses ATP and NADPH to fix carbon dioxide into organic molecules that become sugars. Rubisco is the enzyme that begins carbon fixation in the stroma of chloroplasts."""

RESULTS = [
    {
        "title": "New photosynthesis guidance for classrooms",
        "url": "https://example.org/photosynthesis-guidance",
        "snippet": ("20 Dec 2026. Updated guidance says chlorophyll "
                    "fluorescence helps teachers check plant stress "
                    "before visible damage appears."),
    },
    {
        "title": "Photosynthesis research update",
        "url": "https://university.example.edu/research/photosynthesis",
        "snippet": ("3 days ago. Researchers found a revised view of "
                    "electron transport and proton movement in leaves."),
    },
    {
        "title": "Private page must not pass",
        "url": "http://127.0.0.1:8765/private",
        "snippet": "20 Dec 2026 secret local page",
    },
    {
        "title": "Undated overview",
        "url": "https://example.net/overview",
        "snippet": "Plants use sunlight and water to make sugars.",
    },
]
TODAY = datetime.date(2026, 12, 28)


def material():
    item = study_materials.analyse_material(
        "biology-notes.txt", TEXT, subject="Biology")
    item["id"] = 41
    item["uploaded"] = "2026-12-01"
    return item


class LatestEngineTest(unittest.TestCase):
    def test_dates_sources_and_private_links(self):
        sources = study_latest.normalise_sources(RESULTS, today=TODAY)
        self.assertEqual(len(sources), 3)
        self.assertEqual(sources[0]["date"], "2026-12-25")
        self.assertEqual(sources[0]["date_label"], "25 Dec 2026")
        self.assertEqual(sources[-1]["date_label"], "Date not shown")
        self.assertTrue(all("127.0.0.1" not in item["url"]
                            for item in sources))
        self.assertEqual(study_latest.parse_date(
            "Updated Dec 12, 2026", TODAY), "2026-12-12")
        self.assertEqual(study_latest.parse_date(
            "2 weeks ago", TODAY), "2026-12-14")

    def test_material_and_web_stay_apart_with_quiz_labels(self):
        result = study_latest.bring_up_to_date(
            material=material(), today=TODAY,
            search_fn=lambda topic: RESULTS)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["topic"], "Biology Notes")
        self.assertEqual(result["from_material"]["title"],
                         "Biology Notes")
        self.assertTrue(result["from_material"]["points"])
        self.assertTrue(result["latest_web"])
        self.assertTrue(result["changed"])
        self.assertTrue(result["focus"])
        labels = {item["source_label"] for item in result["quiz"]}
        self.assertIn("From your material", labels)
        self.assertIn("Latest from the web", labels)
        web = [item for item in result["quiz"]
               if item["source_kind"] == "latest_web"]
        self.assertTrue(all(item["url"].startswith("https://")
                            for item in web))
        self.assertIn("Check the source", result["note"])

    def test_missing_dates_can_come_from_source_pages(self):
        result = study_latest.bring_up_to_date(
            "photosynthesis", today=TODAY,
            search_fn=lambda topic: [{
                "title": "Undated in snippet",
                "url": "https://example.org/story",
                "snippet": "A new result about leaves and light.",
            }],
            fetch_fn=lambda url, today=None: "2026-12-27")
        self.assertEqual(result["latest_web"][0]["date"], "2026-12-27")
        self.assertEqual(result["latest_web"][0]["date_label"],
                         "27 Dec 2026")

    def test_assignment_outline_flags_and_citations(self):
        assignment = {"id": 7, "title": "Plant energy essay",
                      "subject": "Biology", "kind": "essay"}
        result = study_latest.bring_up_to_date(
            material=material(), assignment=assignment, today=TODAY,
            search_fn=lambda topic: RESULTS)
        support = result["assignment_support"]
        self.assertTrue(support["outline"])
        self.assertTrue(support["flags"])
        self.assertTrue(any("25 Dec 2026" in item
                            and "https://" in item
                            for item in support["citations"]))
        self.assertIn("Do not copy web text", support["honesty"])
        self.assertNotIn("fluorescence helps teachers check",
                         " ".join(support["outline"]))

    def test_offline_and_empty_keep_material_flow(self):
        def offline(topic):
            raise ValueError("network down")

        result = study_latest.bring_up_to_date(
            material=material(), today=TODAY, search_fn=offline)
        self.assertEqual(result["status"], "offline")
        self.assertEqual(result["latest_web"], [])
        self.assertTrue(result["from_material"]["points"])
        self.assertIn("material still works", result["message"])
        empty = study_latest.bring_up_to_date(
            "rare topic", today=TODAY, search_fn=lambda topic: [])
        self.assertEqual(empty["status"], "no_results")
        self.assertIn("No clear web source", empty["message"])

    def test_phrases(self):
        self.assertEqual(study_latest.latest_request(
            "bring me up to date"), "")
        self.assertEqual(study_latest.latest_request(
            "latest on my material"), "")
        self.assertEqual(study_latest.latest_request(
            "what is new in photosynthesis"), "photosynthesis")
        self.assertEqual(study_latest.latest_request(
            "latest sources for my assignment"), "")
        self.assertIsNone(study_latest.latest_request("daily brief"))


class LatestApiAndRoutingTest(unittest.TestCase):
    def setUp(self):
        self.agent = Aanvi()
        uploaded = server.handle_study_upload(
            self.agent, "biology-notes.txt", TEXT.encode(),
            subject="Biology")
        self.material_id = uploaded["material"]["id"]

    def tearDown(self):
        self.agent.close()

    def test_material_and_assignment_actions_save_sources(self):
        with mock.patch("study_latest.search_latest",
                        return_value=RESULTS):
            latest = server.handle_api(self.agent, "/api/study", {
                "action": "material_latest", "id": self.material_id})
            made = server.handle_api(self.agent, "/api/study", {
                "action": "assignment", "title": "Plant energy essay",
                "subject": "Biology", "kind": "essay",
                "latest_sources": True})
            again = server.handle_api(self.agent, "/api/study", {
                "action": "assignment_latest",
                "id": made["assignment"]["id"]})
        self.assertEqual(latest["latest"]["status"], "ok")
        self.assertTrue(made["latest"]["assignment_support"]["citations"])
        self.assertTrue(again["latest"]["assignment_support"]["flags"])
        urls = [item["url"] for item in self.agent.study["sources"]]
        self.assertEqual(len(urls), len(set(urls)))
        self.assertTrue(any(item.get("date_label") == "25 Dec 2026"
                            for item in self.agent.study["sources"]))
        self.assertEqual(
            self.agent.study["assignments"][-1]["latest_web"]["status"],
            "ok")

    def test_voice_text_routing(self):
        with mock.patch("study_latest.search_latest",
                        return_value=RESULTS):
            for text in ("bring me up to date",
                         "latest on my material",
                         "what is new in photosynthesis",
                         "latest sources for my assignment"):
                result = self.agent.command(text)
                self.assertEqual(result["module"], "study", text)
                self.assertIn("latest", result, text)
                self.assertTrue(result["latest"]["latest_web"], text)

    def test_ui_markers(self):
        for marker in ("Latest on this topic", "Bring me up to date",
                       "Latest for my assignment", "From your material",
                       "Latest from the web", "Assignment help",
                       "Add latest web sources", "data-as-latest",
                       "material_latest", "assignment_latest"):
            self.assertIn(marker, INDEX_HTML)


if __name__ == "__main__":
    unittest.main()
