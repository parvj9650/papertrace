"""Checks for the whole server. Run from the backend folder with:  python -m unittest

No AI key is needed. A pretend AI replies instead, and it makes mistakes on purpose.
"""
import pathlib
import random
import sqlite3
import tempfile
import threading
import unittest
from unittest import mock

import pymupdf
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app import accounts, db, store
from app.main import app
from app.models.schemas import AiPaper, AiQuestion, AiQuestionSets, TraceRequest
from app.pipeline import ai, layout, mapper, questions
from app.pipeline.explainer import find_page
from app.pipeline.reader import PdfProblem, read_pdf
from app.routers import papers, quiz

PAGES = [
    "Plants make their own food from light. This process is called photosynthesis and it happens in the leaves.",
    "Chlorophyll is the green pigment that absorbs light inside the leaf. It gives plants their colour.",
    "The light energy splits water and releases oxygen into the air. The plant then builds sugar from carbon dioxide.",
]


def setUpModule():
    """Never touch the real saved papers, not even by accident."""
    folder = tempfile.TemporaryDirectory()
    unittest.addModuleCleanup(folder.cleanup)
    for part in (mock.patch.object(db, "FILE", pathlib.Path(folder.name) / "shared.db"), mock.patch.object(db, "setting", return_value=""),
                 mock.patch.dict(accounts.COST, n=2)):  # quick passwords, so the tests don't take long
        part.start()
        unittest.addModuleCleanup(part.stop)


def make_pdf(pages=PAGES, **options) -> bytes:
    pdf = pymupdf.open()
    for text in pages:
        pdf.new_page().insert_textbox((50, 50, 500, 700), text)
    return pdf.tobytes(**options)


def question(text):
    return {"text": text, "right": "Yes", "wrong": ["No", "Maybe", "Never"], "why": "Because."}


def concept(name, page, quote, needs, explained=True):
    return {"name": name, "explained_in_paper": explained, "page": page, "quote": quote, "needs": needs,
            "idea": "An idea.", "example": "An example.", "questions": [question(name + " 1"), question(name + " 2")]}


PRETEND_REPLY = {
    "title": "How plants eat", "about": "How plants turn light into food.",
    "topics": [
        {"title": "Light", "summary": "s", "page": 3, "quote": "Chlorophyll is the green pigment that absorbs light", "concepts": ["Chlorophyll"], "question": question("t1")},
        {"title": "Made up", "summary": "s", "page": 1, "quote": "this sentence is nowhere in the document at all", "concepts": ["No such idea"], "question": question("t2")},
    ],
    "formulas": [{"name": "Half", "latex": "$\x0crac{1}{2}$", "page": 1, "quote": "Plants make their own food from light", "meaning": "m", "symbols": [{"symbol": "x", "meaning": "m"}]}],
    "concepts": [
        concept("Light", 1, "Plants make their own food from light", ["Photosynthesis"], explained=False),  # makes a loop
        concept("Chlorophyll", 2, "Chlorophyll is the green pigment that absorbs light", ["light"]),
        concept("Photosynthesis", 3, "The light energy splits water and releases oxygen", ["Chlorophyll", "Light", "Photosynthesis"]),
    ],
}


class Reader(unittest.TestCase):
    def test_reads_each_page(self):
        pages = read_pdf(make_pdf())
        self.assertEqual(len(pages), 3)
        self.assertIn("Chlorophyll", pages[1])

    def test_explains_what_is_wrong(self):
        locked = make_pdf(encryption=pymupdf.PDF_ENCRYPT_AES_256, user_pw="a", owner_pw="b")
        for data, words in ((b"%PDF-not really", "could not be opened"), (locked, "password"), (make_pdf([""]), "a scan"), (make_pdf(["x"] * 61), "61 pages")):
            with self.assertRaisesRegex(PdfProblem, words):
                read_pdf(data)


class CheckingTheAi(unittest.TestCase):
    def setUp(self):
        self.paper = mapper.build_paper(AiPaper.model_validate(PRETEND_REPLY), PAGES)
        self.by_name = {c["name"]: c for c in self.paper["concepts"]}

    def test_page_numbers(self):
        self.assertEqual(find_page("Plants make their\nown food from  light", 1, PAGES), 1)
        self.assertEqual(self.paper["topics"][0]["page"], 2, "the AI said page 3, but the sentence is on page 2")
        self.assertIsNone(self.paper["topics"][1]["page"], "an invented quote must not get a page")

    def test_quotes_with_math_in_them(self):
        """The PDF text often has a gap where a symbol was. The AI fills it in, and that is still a true quote."""
        pages = ["The estimate is where\n is a penalty function\nwhich has several pos-\nsible interpretations, and the penalty", "The algorithm converges to a minimizer of the function"]
        self.assertEqual(find_page("where C(theta) is a penalty function which has several possible interpretations", 2, pages), 1)
        for invented in ("where the penalty function is chosen by the reader and has no interpretation", "The function converges when the minimizer of an algorithm is found"):
            self.assertIsNone(find_page(invented, 1, pages), invented)

    def test_background_ideas_have_no_page(self):
        self.assertIsNone(self.by_name["Light"]["page"])
        self.assertEqual(self.by_name["Light"]["used_on"], 1)

    def test_loops_and_extra_links_are_removed(self):
        light, green, photo = (self.by_name[n] for n in ("Light", "Chlorophyll", "Photosynthesis"))
        self.assertEqual((light["needs"], green["needs"], photo["needs"]), ([], [light["id"]], [green["id"]]))
        self.assertTrue(light["x"] < green["x"] < photo["x"])

    def test_the_wrong_link_in_a_loop_is_the_one_removed(self):
        """A basic idea can't need an advanced one, so that link goes and the real ones stay."""
        concepts = {c["id"]: {**c} for c in store.load_paper("demo")["concepts"]}
        real = {cid: c["needs"] for cid, c in concepts.items()}
        concepts["dot"]["needs"] = ["vectors", "transformer"]
        layout.clean_links(concepts)
        self.assertEqual({cid: c["needs"] for cid, c in concepts.items()}, real)

    def test_map_is_easy_to_read(self):
        """On many different maps: arrows go right, ideas don't overlap, and lines miss the other ideas."""
        shapes = [{cid: c["needs"] for cid, c in ((c["id"], c) for c in store.load_paper("demo")["concepts"])}]
        for seed in range(30):
            chance = random.Random(seed)
            shapes.append({f"c{i}": [f"c{n}" for n in range(i) if chance.random() < 1.6 / max(i, 1)] for i in range(12)})
        lines = 0
        for shape in shapes:
            concepts = {cid: {"id": cid, "needs": list(needs), "page": 1, "used_on": 1} for cid, needs in shape.items()}
            layout.clean_links(concepts)
            layout.place(concepts)
            spots = {cid: (c["x"], c["y"]) for cid, c in concepts.items()}
            self.assertEqual(len(set(spots.values())), len(spots))
            self.assertTrue(all(spots[n][0] < spots[cid][0] for cid, c in concepts.items() for n in c["needs"]))
            lines += layout.lines_through_ideas(layout.make_graph(concepts), spots)
        print(f"\n{len(shapes)} maps drawn. Lines through an idea: {lines}.")
        self.assertLessEqual(lines, len(shapes) // 5)

    def test_broken_latex_is_repaired(self):
        self.assertEqual(self.paper["formulas"][0]["latex"], r"\frac{1}{2}")

    def test_two_equal_answers_are_refused(self):
        with self.assertRaises(ValidationError):
            AiQuestion(text="?", right="Yes", wrong=["yes ", "No", "Maybe"], why="w")


class BusyAi(unittest.TestCase):
    """What happens when Google's AI has a problem."""

    def ask(self, *replies):
        self.said = []
        with mock.patch.object(ai.genai, "Client") as client, mock.patch.object(ai, "setting", side_effect=lambda name, default="": default), mock.patch.object(ai.time, "sleep") as self.sleep:
            self.create = client.return_value.interactions.create
            self.create.side_effect = replies
            return mapper.read_with_ai(b"%PDF-", self.said.append)

    def problem(self, code):
        error = Exception("a technical message")
        error.status_code = code
        return error

    def test_a_backup_model_is_used(self):
        good = mock.Mock(output_text=AiPaper.model_validate(PRETEND_REPLY).model_dump_json())
        for first in (self.problem(503), self.problem(429), self.problem(None), mock.Mock(output_text="half an ans")):
            self.assertEqual(self.ask(first, good).title, "How plants eat")
            self.assertEqual([c.kwargs["model"] for c in self.create.call_args_list], ["gemini-4-hydrogen", "gemini-3.6-flash"])
            self.assertEqual(len(self.said), 1)

    def test_it_waits_when_every_model_is_busy(self):
        good = mock.Mock(output_text=AiPaper.model_validate(PRETEND_REPLY).model_dump_json())
        self.assertEqual(self.ask(self.problem(503), self.problem(429), self.problem(503), good).title, "How plants eat")
        self.sleep.assert_called_once_with(15)
        self.assertEqual(self.create.call_args.kwargs["model"], "gemini-4-hydrogen")

    def test_the_format_has_no_list_lengths(self):
        sent = str(ai.without_limits(AiPaper.model_json_schema()))
        self.assertNotIn("Items'", sent.replace("'items'", ""))
        self.assertIn("wrong", sent)

    def test_the_message_says_what_is_wrong(self):
        for code, words, calls in ((503, "very busy", 12), (429, "limit", 3), (None, "did not answer", 3), (401, "key was not accepted", 1), (400, "could not read this PDF", 3)):
            with self.assertRaisesRegex(ai.AiProblem, words):
                self.ask(*[self.problem(code)] * 12)
            self.assertEqual(self.create.call_count, calls, code)


class WithServer(unittest.TestCase):
    """A server with its own empty database, and no AI key."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        for part in (mock.patch.object(db, "FILE", pathlib.Path(folder.name) / "test.db"), mock.patch.dict(papers.progress, clear=True), mock.patch.dict(papers.waiting, clear=True), mock.patch.dict(accounts.wrong, clear=True),
                     mock.patch.object(quiz, "setting", return_value=""), mock.patch.object(papers, "write_more_later")):
            part.start()
            self.addCleanup(part.stop)
        self.web = TestClient(app)

    def upload(self, data, key="pretend", **options):
        with mock.patch.object(papers, "setting", return_value=key):
            return self.web.post("/papers/upload", files={"file": ("a.pdf", data, "application/pdf")}, **options)


class Website(WithServer):
    def test_upload_to_brief_to_quiz(self):
        with mock.patch.object(papers, "read_with_ai", return_value=AiPaper.model_validate(PRETEND_REPLY)) as reader:
            data = make_pdf()
            pid = self.upload(data).json()["id"]
            self.assertEqual(self.web.get(f"/papers/{pid}/status").json()["state"], "ready")
            papers.progress.clear()  # the server restarts, and the paper must still be there
            self.assertEqual(self.web.get(f"/papers/{pid}/status").json()["state"], "ready")
            self.assertEqual(self.upload(data).json()["state"], "ready")
            brief = self.web.get(f"/papers/{pid}").json()
            self.assertEqual(brief["title"], "How plants eat")
            pdf = self.web.get(f"/papers/{pid}/pdf")
            self.assertEqual((pdf.headers["content-type"], pdf.content), ("application/pdf", data))
            first = self.web.post("/quiz/new", json={"paper": pid}).json()["questions"][0]
            self.assertEqual(set(first), {"id", "text", "options"}, "the right answer must stay on the server")
            sent = {"paper": pid, "topic": 0, "question": first["id"], "choice": first["options"].index("Yes")}
            self.assertTrue(self.web.post("/quiz/answer", json=sent).json()["correct"])
            reader.assert_called_once()

    def test_without_a_key(self):
        pid = self.upload(make_pdf(), key="").json()["id"]
        status = self.web.get(f"/papers/{pid}/status").json()
        self.assertEqual((status["state"], status["pages"]), ("needs_key", 3))

    def test_ai_failure_is_reported_and_can_be_retried(self):
        data = make_pdf()  # made once, because every new PDF file gets its own id
        with mock.patch.object(papers, "read_with_ai", side_effect=ai.AiProblem("Try later.")):
            pid = self.upload(data).json()["id"]
        self.assertEqual(self.web.get(f"/papers/{pid}/status").json()["message"], "Try later.")
        with mock.patch.object(papers, "read_with_ai", return_value=AiPaper.model_validate(PRETEND_REPLY)):
            self.assertEqual(self.upload(data).json()["id"], pid)
        self.assertEqual(self.web.get(f"/papers/{pid}/status").json()["state"], "ready")

    def cancel_while_reading(self, *steps):
        """Upload a PDF. While the pretend AI reads it, students upload the same PDF again or cancel."""
        data, asked = make_pdf(), []

        def pretend_ai(_, say):
            asked.append(1)
            for step in steps:
                if step == "cancel":
                    self.web.post(f"/papers/{papers.hashlib.sha256(data).hexdigest()[:16]}/cancel")
                else:
                    self.upload(data)
            say("Another AI is taking over")
            asked.append(2)
            return AiPaper.model_validate(PRETEND_REPLY)

        with mock.patch.object(papers, "read_with_ai", side_effect=pretend_ai):
            pid = self.upload(data).json()["id"]
        return self.web.get(f"/papers/{pid}/status").json().get("state"), store.has_paper(pid), asked

    def test_cancel_stops_before_the_next_ai_and_saves_nothing(self):
        self.assertEqual(self.cancel_while_reading("cancel"), (None, False, [1]))

    def test_cancel_and_the_same_pdf_again_reads_it_once(self):
        self.assertEqual(self.cancel_while_reading("cancel", "upload"), ("ready", True, [1, 2]))

    def test_one_student_can_not_cancel_for_another(self):
        self.assertEqual(self.cancel_while_reading("upload", "cancel"), ("ready", True, [1, 2]))
        self.assertEqual(self.cancel_while_reading("upload", "cancel", "cancel"), (None, False, [1]))

    def test_bad_requests(self):
        self.assertEqual(self.upload(b"hello").status_code, 415)
        for path in ("/papers/nothing", "/papers/..%2F..%2F.env", "/papers/0123456789abcdef/map"):
            self.assertEqual(self.web.get(path).status_code, 404, path)
        for path, body, code in (("answer", {"topic": 99, "question": "x", "choice": 0}, 400), ("answer", {"topic": 0, "question": "x", "choice": 0}, 409),
                                 ("trace", {"missed_topics": [99]}, 400), ("trace", {"clicked": "nothing"}, 400), ("answer", {"topic": "?"}, 422)):
            reply = self.web.post("/quiz/" + path, json={"paper": "demo", **body})
            self.assertEqual((reply.status_code, type(reply.json()["detail"])), (code, str), "every error must be a sentence")

    def test_a_crash_still_gives_a_clear_message(self):
        with mock.patch.object(quiz, "load_paper", side_effect=RuntimeError("secret detail")), self.assertLogs("papertrace"):
            reply = self.web.post("/quiz/new", json={"paper": "demo"}, headers={"Origin": "http://localhost:5173"})
        self.assertEqual(reply.status_code, 500)
        self.assertNotIn("secret", reply.text)
        self.assertIn("access-control-allow-origin", reply.headers, "without this the browser hides the message")


class NewQuizEveryTime(WithServer):
    """A student who keeps taking quizzes on one paper."""

    def setUp(self):
        super().setUp()
        self.seen, self.count = [], 0

    def take(self, paper="demo"):
        reply = self.web.post("/quiz/new", json={"paper": paper, "seen": self.seen}).json()
        ids = [q["id"] for q in reply["questions"]]
        repeats = len(set(ids) & set(self.seen))
        self.seen = [s for s in self.seen if s not in ids] + ids  # like the website: the newest last
        return repeats, reply["note"], ids

    def pretend_ai(self, shape, parts, **options):
        """Writes 3 questions for every part of the notes, and repeats an old one on purpose."""
        self.count += 1
        numbers = [int(line.split()[1][:-1]) for line in parts[0]["text"].splitlines() if line.startswith("Part ")]
        old = next(line[2:] for line in parts[0]["text"].split("Already asked:")[1].splitlines() if line.startswith("- "))
        return AiQuestionSets.model_validate({"sets": [{"number": n, "questions": [question(old), *(question("".join(random.choices("abcdefghij ", k=40))) for _ in range(3))]} for n in [*numbers, 99]]})

    def test_the_demo_has_four_different_quizzes_without_ai(self):
        for _ in range(4):
            self.assertEqual(self.take()[:2], (0, None))
        oldest = self.seen[:5]
        repeats, note, ids = self.take()
        self.assertEqual((repeats, note), (5, quiz.ALL_SEEN))
        self.assertEqual(ids, oldest, "when all were seen, the oldest come back first")

    def test_with_ai_it_never_repeats(self):
        with mock.patch.object(quiz, "setting", return_value="key"), mock.patch.object(questions, "ask_ai", side_effect=self.pretend_ai):
            for number in range(12):
                self.assertEqual(self.take()[:2], (0, None), f"quiz {number + 1}")
        self.assertLessEqual(self.count, 4, "the AI should be asked only now and then")
        texts = [q["text"] for t in store.load_paper("demo")["topics"] for q in t["questions"]]
        self.assertEqual(len(texts), len(set(texts)), "a repeated question was saved")

    def test_the_next_quiz_is_written_before_it_is_needed(self):
        with mock.patch.object(quiz, "setting", return_value="key"), mock.patch.object(questions, "ask_ai", side_effect=self.pretend_ai):
            for _ in range(3):
                self.take()
            self.assertEqual(self.count, 0)
            self.take()  # the last saved quiz, so new questions are written right after it
            self.assertEqual(self.count, 1)

    def test_a_busy_ai_does_not_stop_the_quiz(self):
        with mock.patch.object(quiz, "setting", return_value="key"), mock.patch.object(questions, "ask_ai", side_effect=ai.AiProblem(ai.BUSY)):
            for _ in range(4):
                self.assertEqual(self.take()[:2], (0, None))
            self.assertEqual(self.take()[:2], (5, quiz.AI_BUSY))

    def test_questions_on_the_map_change_too(self):
        with mock.patch.object(quiz, "setting", return_value="key"), mock.patch.object(questions, "ask_ai", side_effect=self.pretend_ai):
            seen = []
            for _ in range(8):
                step = self.web.post("/quiz/trace", json={"paper": "demo", "clicked": "dot", "seen": seen}).json()
                self.assertNotIn(step["question"]["question"], seen)
                seen.append(step["question"]["question"])

    def test_papers_saved_by_the_first_version_still_open(self):
        paper = mapper.build_paper(AiPaper.model_validate(PRETEND_REPLY), PAGES)
        for topic in paper["topics"]:
            topic["question"] = topic.pop("questions")[0]
        store.save_paper("0123456789abcdef", paper)
        self.assertEqual(self.take("0123456789abcdef")[:2], (0, None))


QUIZ = {"date": "2026-12-29T10:00:00.000Z", "answers": [{"topic": "Light", "page": None, "text": "Why?", "options": ["a", "b", "c", "d"], "choice": 1, "right": 2, "why": "w"}]}
PAPER = "0123456789abcdef"


class Accounts(WithServer):
    """Each student sees their own papers, on every device, and nobody else's."""

    def enter(self, name="Asha", password="a long pretend one", way="signup", email=None):
        email = email or f"{name.split()[0].casefold()}@example.com"
        return self.entered(self.web.post(f"/account/{way}", json={"name": name, "password": password, "email": email}))

    def google(self, email="asha@example.com", number="1", name="Asha Rao", **parts):
        """Google's answer is pretended. Everything after it is real."""
        person = {"sub": number, "email": email, "email_verified": True, "name": name, **parts}
        with mock.patch.object(accounts, "setting", return_value="our-website"), mock.patch.object(accounts.id_token, "verify_oauth2_token", return_value=person):
            return self.entered(self.web.post("/account/google", json={"credential": "x"}))

    def entered(self, reply):
        return {"Authorization": "Bearer " + reply.json().get("token", "")}, reply

    def save(self, who, paper=PAPER, **parts):
        return self.web.post(f"/account/papers/{paper}", json={"title": "How plants eat", "opened": "2026-12-29T10:00:00.000Z", **parts}, headers=who)

    def saved(self, who):
        return self.web.get("/account/papers", headers=who).json()

    def test_another_device_shows_the_same_papers(self):
        laptop, _ = self.enter()
        self.save(laptop, seen=["q1", "q2", "q3"], quizzes=[QUIZ])
        self.save(laptop, "demo", opened="2026-12-30T10:00:00.000Z")
        phone, reply = self.enter(" asha ", way="signin")
        self.assertEqual(reply.json()["name"], "Asha")
        self.assertNotEqual(phone, laptop)
        self.assertEqual([p["id"] for p in self.saved(phone)], ["demo", PAPER], "the last opened comes first")
        self.assertEqual(self.saved(phone)[1], {"id": PAPER, "title": "How plants eat", "opened": "2026-12-29T10:00:00.000Z", "seen": ["q1", "q2", "q3"], "quizzes": [QUIZ]})

    def test_nobody_sees_or_changes_the_papers_of_others(self):
        (asha, _), (ravi, _) = self.enter(), self.enter("Ravi")
        self.save(asha, quizzes=[QUIZ])
        self.assertEqual(self.saved(ravi), [])
        self.web.delete(f"/account/papers/{PAPER}/quizzes", headers=ravi)
        self.web.delete(f"/account/papers/{PAPER}", headers=ravi)
        self.assertEqual(self.saved(asha)[0]["quizzes"], [QUIZ])

    def test_sending_twice_or_from_two_devices_loses_nothing(self):
        who, _ = self.enter()
        later = {**QUIZ, "date": "2026-12-29T11:00:00.000Z"}
        self.save(who, seen=["q1", "q2"], quizzes=[later])
        self.save(who, seen=["q2", "q1", "q1", "q3"], quizzes=[QUIZ, later, later], title="", opened="2026-12-01T10:00:00.000Z")
        paper = self.saved(who)[0]
        self.assertEqual([q["date"] for q in paper["quizzes"]], [QUIZ["date"], later["date"]])
        self.assertEqual((paper["seen"], paper["title"], paper["opened"][:10]), (["q2", "q1", "q3"], "How plants eat", "2026-12-29"))

    def test_removing(self):
        who, _ = self.enter()
        self.save(who, seen=["q1"], quizzes=[QUIZ])
        self.web.delete(f"/account/papers/{PAPER}/quizzes", headers=who)
        self.assertEqual((self.saved(who)[0]["quizzes"], self.saved(who)[0]["seen"]), ([], ["q1"]))
        self.save(who, quizzes=[QUIZ])
        self.web.delete(f"/account/papers/{PAPER}", headers=who)
        self.assertEqual(self.saved(who), [])
        self.save(who)
        self.assertEqual((self.saved(who)[0]["quizzes"], self.saved(who)[0]["seen"]), ([], []), "old quizzes must not come back")

    def test_a_pdf_is_deleted_only_when_nobody_needs_it(self):
        (asha, _), (ravi, _) = self.enter(), self.enter("Ravi")
        with mock.patch.object(papers, "read_with_ai", return_value=AiPaper.model_validate(PRETEND_REPLY)):
            mine, guests = self.upload(make_pdf(), headers=asha).json()["id"], self.upload(make_pdf()).json()["id"]
        for who in (asha, ravi):
            for paper in (mine, guests, "demo"):
                self.save(who, paper)
        def open_after_removing(who, paper):
            self.web.delete(f"/account/papers/{paper}", headers=who)
            return self.web.get(f"/papers/{paper}/pdf").status_code == 200
        self.assertTrue(open_after_removing(asha, mine), "Ravi still has it")
        self.assertTrue(open_after_removing(ravi, mine), "Ravi did not upload it, so he can't delete it")
        self.save(asha, mine)
        self.assertFalse(open_after_removing(asha, mine))
        self.assertTrue(open_after_removing(asha, guests), "a guest may still need it")
        self.web.delete("/account/papers/demo", headers=asha)
        self.assertEqual(self.web.get("/papers/demo").status_code, 200)

    def test_signing_up_explains_what_is_wrong(self):
        self.enter()
        for name, password, code, words in (("ASHA", "another long one", 409, "email already exists"), ("Al", "another long one", 400, "3 to 30"), ("x" * 31, "another long one", 400, "3 to 30"), ("a\x00bc", "another long one", 400, "3 to 30"),
                                            ("Ravi", "short", 400, "8 characters"), ("Ravi Kumar", "ravi kumar", 400, "same as your"), ("Ravi", "RAVI@example.com", 400, "same as your"),
                                            ("ravi@example.com", "another long one", 400, "@ in it")):
            reply = self.enter(name, password, email="asha@example.com" if name == "ASHA" else "ravi@example.com")[1]
            self.assertEqual(reply.status_code, code, name)
            self.assertIn(words, reply.json()["detail"])
        self.assertIn("This username already", self.enter("ASHA", email="other@example.com")[1].json()["detail"])
        for email in ("asha", "a@b", "a b@example.com", "@example.com", "a@@example.com", "x" * 250 + "@example.com", "a\x00@example.com"):
            self.assertIn("email address does not look right", self.enter("Ravi", email=email)[1].json()["detail"], email)
        self.assertEqual(self.enter("\u092a\u093e\u0930\u094d\u0935")[1].status_code, 200, "a name in Hindi")

    def test_a_wrong_password(self):
        self.enter()
        for name, password in (("Asha", "a wrong pretend one"), ("Nobody", "a long pretend one"), ("Asha", "")):
            self.assertEqual(self.enter(name, password, "signin")[1].status_code, 401)
        for _ in range(accounts.MAX_WRONG):
            self.enter("Asha", "guess", "signin")
        self.assertEqual(self.enter(way="signin")[1].status_code, 429, "nobody may guess forever")
        self.assertEqual(self.enter("asha@example.com", way="signin")[1].status_code, 429, "the email must not give more tries")
        accounts.wrong.update({who: [when - accounts.WAIT for when in times] for who, times in accounts.wrong.items()})
        self.assertEqual(self.enter(way="signin")[1].status_code, 200)

    def test_signing_in_with_the_email(self):
        self.enter(email="Asha.Rao@Example.com")
        self.assertEqual(self.enter(" asha.rao@example.COM ", way="signin")[1].json()["name"], "Asha")

    def test_google_opens_the_same_account_every_time(self):
        laptop, first = self.google()
        self.save(laptop, quizzes=[QUIZ])
        phone, again = self.google(email="new.address@example.com", name="Asha R")
        self.assertEqual((first.json()["name"], again.json()["name"]), ("Asha Rao", "Asha Rao"))
        self.assertEqual(self.saved(phone)[0]["quizzes"], [QUIZ])
        self.assertIn("Google button", self.enter("asha@example.com", way="signin")[1].json()["detail"], "there is no password to guess")
        self.assertIn("Google button", self.enter("Asha Rao", "", way="signin")[1].json()["detail"])

    def test_google_names(self):
        names = [self.google(f"{n}@example.com", str(n), name)[1].json()["name"] for n, name in enumerate(("Maya", "maya", "Maya", "Al", "", "x" * 40, "a@b.com me"))]
        self.assertEqual(names, ["Maya", "maya 2", "Maya 3", "Student", "Student 2", "x" * 26, "ab.com me"])

    def test_a_stranger_who_used_your_email_first_gets_nothing(self):
        """A stranger signs up with Asha's email and waits. Then Asha comes with Google and saves a paper."""
        stranger, _ = self.enter("Stranger", email="asha@example.com")
        asha, _ = self.google("Asha@example.com")
        self.save(asha, quizzes=[QUIZ])
        self.assertEqual(self.web.get("/account/papers", headers=stranger).status_code, 401)
        for name in ("Stranger", "asha@example.com"):
            self.assertEqual(self.enter(name, way="signin")[1].status_code, 401)
        self.assertEqual(self.enter("Ravi", email="asha@example.com")[1].status_code, 409)
        self.assertEqual(len(self.saved(asha)), 1)

    def test_a_google_account_with_the_email_of_another_one(self):
        asha, _ = self.google()
        self.save(asha)
        self.assertEqual(self.google(number="2")[1].status_code, 409)
        self.assertEqual(len(self.saved(asha)), 1)

    def test_google_must_confirm_everything(self):
        self.assertEqual(self.google(email_verified=False)[1].status_code, 401)
        self.assertEqual(self.google(email="")[1].status_code, 401)
        send = lambda: self.web.post("/account/google", json={"credential": "made up"})
        with mock.patch.object(accounts, "setting", return_value=""):
            self.assertEqual(send().status_code, 503)
        with mock.patch.object(accounts, "setting", return_value="our-website"):
            for error, code in ((ValueError("secret detail"), 401), (accounts.GoogleAuthError("secret detail"), 401), (accounts.TransportError("secret detail"), 503)):
                with mock.patch.object(accounts.id_token, "verify_oauth2_token", side_effect=error) as check:
                    reply = send()
                self.assertEqual((reply.status_code, "secret" in reply.text), (code, False))
                self.assertEqual(check.call_args.args[2], "our-website", "a sign-in for another website must not work here")

    def test_accounts_from_the_first_version_still_work(self):
        with db.work() as run:  # that version had no emails
            run("DROP INDEX one_email")
            run("DROP INDEX one_google_id")
            run("ALTER TABLE users DROP COLUMN email")
            run("ALTER TABLE users DROP COLUMN google_id")
            run("INSERT INTO users (id, login, name, password) VALUES (%s, %s, %s, %s)", "old", "asha", "Asha", "salt$" + accounts.scramble("a long pretend one", "salt"))
        db.ready.clear()
        old, reply = self.enter(way="signin")
        self.assertEqual(reply.status_code, 200)
        self.save(old)
        self.assertEqual(self.enter("Ravi")[1].status_code, 200)
        self.assertEqual(self.google("someone@example.com")[1].status_code, 200)
        self.assertEqual(len(self.saved(old)), 1)

    def test_only_a_signed_in_student_gets_in(self):
        who, _ = self.enter()
        for headers in ({}, {"Authorization": "Bearer made-up"}, {"Authorization": "Bearer "}, {"Authorization": "x"}):
            self.assertEqual(self.web.get("/account/papers", headers=headers).status_code, 401)
            self.assertEqual(self.save(headers).status_code, 401)
        self.web.post("/account/signout", headers=who)
        self.assertEqual(self.web.get("/account/papers", headers=who).status_code, 401)
        with mock.patch.object(accounts, "STAY_SIGNED_IN", -1):
            old, _ = self.enter(way="signin")
        self.assertEqual(self.web.get("/account/papers", headers=old).status_code, 401)

    def test_the_database_holds_no_password_and_no_token(self):
        who, _ = self.enter()
        with db.work() as run:
            everything = str(run("SELECT * FROM users") + run("SELECT * FROM sessions"))
        self.assertIn("Asha", everything)
        self.assertNotIn("pretend", everything)
        self.assertNotIn(who["Authorization"][7:], everything)

    def test_bad_records_are_refused(self):
        who, _ = self.enter()
        for paper, parts in (("../secret", {}), ("nothing", {}), (PAPER, {"opened": "yesterday"}), (PAPER, {"quizzes": [{**QUIZ, "answers": []}]}), (PAPER, {"title": "x" * 301}), (PAPER, {"seen": ["x" * 41]})):
            self.assertIn(self.save(who, paper, **parts).status_code, (404, 422), (paper, parts))
        self.assertEqual(self.saved(who), [])

    def test_many_at_the_same_time(self):
        """Twenty requests at once must not lose anything, nor make two accounts with one name."""
        who, _ = self.enter()
        codes = []
        def visit(number):
            codes.append(self.save(who, seen=[f"q{number}"], quizzes=[{**QUIZ, "date": f"2026-12-29T10:00:{number:02}.000Z"}]).status_code)
            codes.append(self.enter("Ravi")[1].status_code)
        threads = [threading.Thread(target=visit, args=(n,)) for n in range(10)]
        [t.start() for t in threads]
        [t.join() for t in threads]
        self.assertEqual((codes.count(200), codes.count(409)), (11, 9))
        self.assertEqual((len(self.saved(who)[0]["quizzes"]), len(self.saved(who)[0]["seen"])), (10, 10))


class NoDatabase(WithServer):
    """The database is down. The demo must still work, and everything else must say what is wrong."""

    def test_the_demo_still_works(self):
        with mock.patch.object(db.sqlite3, "connect", side_effect=sqlite3.OperationalError("secret detail")), self.assertLogs("papertrace"):
            self.assertEqual(self.web.get("/papers/demo").status_code, 200)
            self.assertEqual(len(self.web.post("/quiz/new", json={"paper": "demo"}).json()["questions"]), 5)
            for reply in (self.web.get(f"/papers/{PAPER}"), self.web.post("/account/signin", json={"name": "Asha", "password": "x"})):
                self.assertEqual(reply.status_code, 503)
                self.assertIn("try again", reply.json()["detail"])
                self.assertNotIn("secret", reply.text)


class Demo(unittest.TestCase):
    def setUp(self):
        self.web = TestClient(app)
        self.paper = store.load_paper("demo")
        self.concepts = {c["id"]: c for c in self.paper["concepts"]}

    def trace(self, **body):
        return self.web.post("/quiz/trace", json={"paper": "demo", **body}).json()

    def test_brief_is_complete(self):
        for t in self.paper["topics"]:
            self.assertTrue(t["concepts"] and set(t["concepts"]) <= set(self.concepts))
            self.assertGreaterEqual(len(t["questions"]), 4)
            for q in t["questions"]:
                self.assertEqual(len(set(q["options"])), 4)
                self.assertIn(q["answer"], range(4))
        for item in self.paper["topics"] + self.paper["formulas"]:
            self.assertIn(item["page"], range(1, 16))

    def test_missed_topic_leads_to_softmax(self):
        """Attention topic missed: the student knows everything except softmax."""
        topic = next(i for i, t in enumerate(self.paper["topics"]) if t["concepts"] == ["attention"])
        self.assertEqual(self.study([topic], known=set(self.concepts) - {"softmax", "attention"}),
                         ["qkv", "dot", "softmax", "learn softmax", "softmax", "attention"])

    def test_any_missed_topics_always_reach_the_end(self):
        topics = range(len(self.paper["topics"]))
        for missed in ([t for t in topics if number >> t & 1] for number in range(1, 2 ** len(topics))):
            for known in (set(), {"vectors", "dot"}, set(self.concepts)):
                self.study(missed, known)

    def study(self, missed_topics, known):
        """Play a student who knows some ideas and learns from every lesson. Returns what happened."""
        known, answers, story = set(known), [], []
        for _ in range(60):
            step = quiz.find_gap(TraceRequest(paper="demo", missed_topics=missed_topics, answers=answers))
            q = step["question"]
            if q is None:
                return story
            if step["lesson"]:
                story.append("learn " + q["concept"])
            if step["lesson"] or q["reason"] == "retry":
                known.add(q["concept"])
            story.append(q["concept"])
            right = quiz.find(self.concepts[q["concept"]], q["question"])["answer"]
            answers.append({"concept": q["concept"], "question": q["question"], "choice": right if q["concept"] in known else (right + 1) % 4})
        self.fail(f"never finished for topics {missed_topics}")

    def test_map_opens_without_a_question(self):
        step = self.trace()
        self.assertIsNone(step["question"])
        self.assertEqual(set(step["status"].values()), {"unknown"})
        self.assertEqual(self.trace(clicked="dot")["question"]["concept"], "dot")


if __name__ == "__main__":
    unittest.main()
