"""STUDY material upload, finish early plan, papers, quizzes, language."""

import io
import unittest
import zipfile

import server
import study_materials as materials
from aanvi.agent import Aanvi
from ui import INDEX_HTML

TEXT = """Photosynthesis Basics
Photosynthesis is how plants convert sunlight water and carbon dioxide into glucose and oxygen inside chloroplasts. Chlorophyll absorbs light energy and drives the production of chemical energy for growth.
Light Reactions
The light reactions split water molecules and release oxygen while producing ATP and NADPH for later stages. Electron transport moves protons across the thylakoid membrane and creates a gradient.
Calvin Cycle
The Calvin cycle uses ATP and NADPH to fix carbon dioxide into organic molecules that become sugars. Rubisco is the enzyme that begins carbon fixation in the stroma of chloroplasts."""


def office_bytes(kind):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        if kind == "docx":
            archive.writestr(
                "word/document.xml",
                "<w:document xmlns:w='urn:x'><w:body><w:p><w:r>"
                "<w:t>" + TEXT + "</w:t></w:r></w:p></w:body></w:document>")
        else:
            archive.writestr(
                "ppt/slides/slide1.xml",
                "<p:sld xmlns:p='urn:x' xmlns:a='urn:y'><a:t>"
                + TEXT + "</a:t></p:sld>")
    return buffer.getvalue()


class MaterialEngineTest(unittest.TestCase):
    def test_extract_text_docx_pptx_and_reject_scanned_pdf(self):
        self.assertIn("Photosynthesis",
                      materials.extract_upload("notes.txt", TEXT.encode())[0])
        self.assertIn("Calvin", materials.extract_upload(
            "notes.docx", office_bytes("docx"))[0])
        self.assertIn("Rubisco", materials.extract_upload(
            "slides.pptx", office_bytes("pptx"))[0])
        with self.assertRaisesRegex(ValueError, "scanned|text layer"):
            materials.extract_upload("scan.pdf", b"%PDF-1.4\n%%EOF")

    def test_plan_finishes_learning_before_practice(self):
        material = materials.analyse_material("biology.txt", TEXT)
        plan = materials.finish_plan(material, days=7, minutes_per_day=45)
        self.assertEqual(len(plan["sessions"]), 7)
        self.assertLess(plan["finish_learning_by"], plan["exam_ready_by"])
        self.assertEqual(plan["sessions"][-2]["kind"], "paper")
        self.assertEqual(plan["sessions"][-1]["kind"], "rest")
        self.assertTrue(all(s["focus"] for s in plan["sessions"]))

    def test_quiz_paper_and_scoring_are_grounded(self):
        material = materials.analyse_material("biology.txt", TEXT)
        quiz = materials.material_quiz(material, 6, seed=3)
        self.assertEqual(len(quiz), 6)
        self.assertTrue(all(q["answer"] in q["choices"] for q in quiz))
        self.assertTrue(all(q["answer"].lower() in q["explain"].lower()
                            for q in quiz))
        result = materials.score_attempt(
            quiz, {str(q["id"]): q["answer"] for q in quiz})
        self.assertEqual(result["percent"], 100)
        paper = materials.question_paper(material, 60)
        self.assertGreater(paper["total_marks"], 20)
        self.assertIn("Section A", materials.paper_markdown(paper))
        self.assertIn("Answer key", materials.paper_markdown(
            paper, include_answers=True))

    def test_done_studying_phrases_and_retest_phrases(self):
        for phrase in ("I'm done studying", "I am done studying",
                       "done studying", "I finished studying",
                       "test me on my material"):
            self.assertTrue(materials.is_done_studying(phrase), phrase)
        self.assertFalse(materials.is_done_studying("I am done"))
        for phrase in ("retest me", "test my weak parts",
                       "I am done restudying"):
            self.assertTrue(materials.is_retest_request(phrase), phrase)

    def test_weak_topics_get_only_focused_restudy_and_retest(self):
        material = materials.analyse_material("biology.txt", TEXT)
        quiz = materials.done_studying_quiz(material, seed=4)
        self.assertGreaterEqual(len(quiz), 6)
        answers = {}
        weak_title = quiz[0]["section"]
        for question in quiz:
            answers[str(question["id"])] = (
                "wrong" if question["section"] == weak_title
                else question["answer"])
        result = materials.score_attempt(quiz, answers, material=material)
        self.assertFalse(result["strong"])
        self.assertEqual(result["weak_sections"], [weak_title])
        self.assertEqual(
            [item["section"] for item in result["restudy_plan"]],
            [weak_title])
        self.assertTrue(result["restudy_plan"][0]["missed_terms"])
        self.assertIn("Learn these words",
                      result["restudy_plan"][0]["steps"][-1])
        retest = materials.retest_quiz(
            material, weak_section_ids=result["weak_section_ids"],
            seed=9)
        self.assertTrue(retest)
        self.assertEqual({q["section"] for q in retest}, {weak_title})
        perfect = materials.score_attempt(
            retest, {str(q["id"]): q["answer"] for q in retest},
            material=material)
        self.assertTrue(perfect["strong"])
        self.assertEqual(perfect["restudy_plan"], [])

    def test_language_progress_is_honest_and_actionable(self):
        progress = materials.language_progress(
            {"language": "de", "level": "basic", "goal": "travel",
             "xp": 40, "lessons_done": 2, "words": 10, "streak": 2},
            [{"front": "Thank you — in German?", "back": "Vielen Dank",
              "box": 4, "due": "2999-01-01"}],
            [{"percent": 75}])
        self.assertEqual(progress["language"], "German")
        self.assertEqual(progress["cefr"], "A1")
        self.assertEqual(progress["cards_mastered"], 1)
        self.assertIn("not a certified", progress["honest"])


class MaterialApiTest(unittest.TestCase):
    def setUp(self):
        self.agent = Aanvi()

    def tearDown(self):
        self.agent.close()

    def test_upload_plan_quiz_paper_and_history(self):
        uploaded = server.handle_study_upload(
            self.agent, "biology-notes.txt", TEXT.encode(),
            subject="Biology", days=7, minutes=45)
        material = uploaded["material"]
        self.assertEqual(material["subject"], "Biology")
        self.assertEqual(len(material["plan"]["sessions"]), 7)
        self.assertNotIn("text", material["sections"][0])
        self.assertTrue(self.agent.study["flashcards"])
        self.assertEqual(uploaded["history_entry"]["module"], "study")

        quiz = server.handle_api(self.agent, "/api/study", {
            "action": "material_quiz", "id": material["id"], "count": 5})
        answers = {str(q["id"]): q["answer"] for q in quiz["quiz"]}
        scored = server.handle_api(self.agent, "/api/study", {
            "action": "material_quiz_score", "id": material["id"],
            "answers": answers})
        self.assertEqual(scored["result"]["percent"], 100)
        self.assertEqual(scored["language_progress"]["recent_quiz_percents"],
                         [100])

        paper = server.handle_api(self.agent, "/api/study", {
            "action": "material_paper", "id": material["id"]})
        self.assertTrue(paper["paper"]["section_a"])
        state = server.handle_api(self.agent, "/api/study",
                                  {"action": "state"})
        self.assertIn("language_progress", state)
        self.assertNotIn("last_quiz", state["study"]["materials"][0])

    def test_paste_text_and_agent_routing(self):
        made = server.handle_api(self.agent, "/api/study", {
            "action": "material_text", "filename": "biology.txt",
            "text": TEXT, "days": 5, "minutes": 30})
        self.assertTrue(made["material"]["plan"]["sessions"])
        for text, key in (("quiz me on my material", "quiz"),
                          ("make a question paper", "paper"),
                          ("finish my material early", "material_plan"),
                          ("how am I learning", "language_progress")):
            result = self.agent.command(text)
            self.assertEqual(result["module"], "study", text)
            self.assertIn(key, result, text)

    def test_done_studying_api_voice_and_retest_loop(self):
        made = server.handle_api(self.agent, "/api/study", {
            "action": "material_text", "filename": "biology.txt",
            "text": TEXT, "days": 5, "minutes": 30})
        material_id = made["material"]["id"]

        spoken = self.agent.command("I'm done studying")
        self.assertEqual(spoken["module"], "study")
        self.assertEqual(spoken["mode"], "done")
        self.assertTrue(spoken["quiz"])
        weak_title = spoken["quiz"][0]["section"]
        answers = {
            str(q["id"]): ("wrong" if q["section"] == weak_title
                           else q["answer"])
            for q in spoken["quiz"]}
        scored = server.handle_api(self.agent, "/api/study", {
            "action": "material_quiz_score", "id": material_id,
            "answers": answers})
        self.assertEqual(scored["result"]["weak_sections"], [weak_title])
        self.assertEqual(scored["study_loop"]["status"], "restudy")
        self.assertEqual(
            [item["section"] for item in scored["result"]["restudy_plan"]],
            [weak_title])

        asked = self.agent.command("what should I study again")
        self.assertIn(weak_title, asked["reply"])
        retest = self.agent.command("retest me")
        self.assertEqual(retest["mode"], "retest")
        self.assertEqual({q["section"] for q in retest["quiz"]},
                         {weak_title})
        perfect = server.handle_api(self.agent, "/api/study", {
            "action": "material_quiz_score", "id": material_id,
            "answers": {str(q["id"]): q["answer"]
                        for q in retest["quiz"]}})
        self.assertTrue(perfect["result"]["strong"])
        self.assertEqual(perfect["study_loop"]["status"], "strong")
        self.assertEqual(perfect["study_loop"]["weak_sections"], [])

    def test_ui_markers(self):
        for marker in ("Your study material", "materialDrop",
                       "I am done studying", "Retest weak parts",
                       "Your study again plan", "material_done",
                       "material_retest", "Start material quiz",
                       "Make question paper", "Language progress",
                       "/api/study/upload"):
            self.assertIn(marker, INDEX_HTML)


if __name__ == "__main__":
    unittest.main()
