"""Checks for the gap-finder. Run from the backend folder with:  python -m unittest tests.test_diagnostic"""
import itertools
import json
import pathlib
import unittest

from app.pipeline.diagnostic import comes_before, trace

DATA = json.loads((pathlib.Path(__file__).parent.parent / "data" / "demo" / "attention.json").read_text(encoding="utf-8"))
CONCEPTS = {c["id"]: c for c in DATA["concepts"]}


def possible_students():
    """Every set of concepts a student could know, where knowing one means knowing what it needs."""
    ids = list(CONCEPTS)
    for size in range(len(ids) + 1):
        for known in map(set, itertools.combinations(ids, size)):
            if all(comes_before(CONCEPTS, c) <= known for c in known):
                yield known


class Data(unittest.TestCase):
    def test_links_exist_and_have_no_loops(self):
        for c in CONCEPTS.values():
            for n in c["needs"]:
                self.assertIn(n, CONCEPTS)
            self.assertNotIn(c["id"], comes_before(CONCEPTS, c["id"]))

    def test_every_concept_has_good_questions(self):
        for c in CONCEPTS.values():
            self.assertGreaterEqual(len(c["questions"]), 3, c["id"])
            for q in c["questions"]:
                self.assertEqual(len(set(q["options"])), 4, q["text"])
                self.assertIn(q["answer"], range(4))


class GapFinder(unittest.TestCase):
    def test_same_path_as_slide_7(self):
        """Attention missed, queries passed, dot product passed, softmax missed: softmax is the gap."""
        answers = []
        for cid, correct in [("attention", False), ("qkv", True), ("dot", True), ("softmax", False)]:
            self.assertEqual(trace(CONCEPTS, answers)["ask"], cid)
            answers.append((cid, correct))
        end = trace(CONCEPTS, answers)
        self.assertEqual(end["gap"], "softmax")
        self.assertEqual(sum(s != "unknown" for s in end["status"].values()), 8)

    def test_after_learning_softmax_it_goes_back_to_attention(self):
        answers = [("attention", False), ("qkv", True), ("dot", True), ("softmax", False), ("softmax", True)]
        self.assertEqual(trace(CONCEPTS, answers)["ask"], "attention")
        answers.append(("attention", False))
        self.assertEqual(trace(CONCEPTS, answers)["gap"], "attention")

    def test_every_possible_student(self):
        """The first gap is always a real one, and learning each gap in turn always reaches the end."""
        most, count = 0, 0
        for start in possible_students():
            count += 1
            known, answers, first_gap = set(start), [], None
            for _ in range(100):
                step = trace(CONCEPTS, answers)
                if step["gap"]:
                    gap = step["gap"]
                    self.assertNotIn(gap, known)
                    self.assertTrue(comes_before(CONCEPTS, gap) <= known, f"{gap} is not the first missing idea")
                    if first_gap is None:
                        first_gap = gap
                        most = max(most, len(answers))
                    known.add(gap)  # the lesson works
                    answers.append((gap, True))
                elif step["ask"]:
                    answers.append((step["ask"], step["ask"] in known))
                else:
                    break
            else:
                self.fail(f"never finished for {start}")
            self.assertEqual(known, set(CONCEPTS))
            self.assertEqual(first_gap is None, len(start) == len(CONCEPTS))
        print(f"\n{count} possible students checked. The most questions needed to find the first gap was {most}.")


if __name__ == "__main__":
    unittest.main()
