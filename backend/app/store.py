"""Saves finished papers, so each PDF only goes to the AI once.

A paper is kept with its PDF. Questions written later are kept one by one, because their number keeps growing.
"""
import hashlib
import json
import re
import time

from fastapi import HTTPException

from app.config import DEMO
from app.db import DatabaseProblem, places, work


def check_id(paper_id: str) -> str:
    if paper_id != "demo" and not re.fullmatch(r"[0-9a-f]{16}", paper_id):
        raise HTTPException(404, "This address does not match any paper. Choose a PDF to start.")
    return paper_id


def question_id(question: dict) -> str:
    return hashlib.sha256(question["text"].encode()).hexdigest()[:10]


def has_paper(paper_id: str) -> bool:
    if check_id(paper_id) == "demo":
        return True
    with work() as run:
        return bool(run("SELECT 1 FROM papers WHERE id = %s", paper_id))


def load_paper(paper_id: str) -> dict:
    """The paper with all its questions. Every question gets a short id made from its text."""
    if check_id(paper_id) == "demo":
        paper = json.loads((DEMO / "attention.json").read_text(encoding="utf-8"))
        try:
            with work() as run:
                more = later_questions(run, paper_id)
        except DatabaseProblem:
            more = []  # the demo has enough questions of its own
    else:
        with work() as run:
            found = run("SELECT paper FROM papers WHERE id = %s", paper_id)
            more = later_questions(run, paper_id)
        if not found:
            raise HTTPException(404, "This paper is no longer on the server. Choose its PDF again to get it back.")
        paper = json.loads(found[0][0])

    for number, topic in enumerate(paper["topics"]):
        topic["id"] = str(number)
        if "question" in topic:  # papers saved by the first version have only one
            topic["questions"] = [topic.pop("question")]
    items = {(kind, item["id"]): item for kind in ("topics", "concepts") for item in paper[kind]}
    for kind, item_id, question in more:
        if (kind, item_id) in items:
            items[kind, item_id]["questions"].append(json.loads(question))
    for item in items.values():
        for question in item["questions"]:
            question["id"] = question_id(question)
    return paper


def later_questions(run, paper_id: str) -> list[tuple]:
    return run("SELECT kind, item_id, question FROM questions WHERE paper_id = %s ORDER BY added, id", paper_id)


def load_pdf(paper_id: str) -> bytes:
    with work() as run:
        found = run("SELECT pdf FROM papers WHERE id = %s", check_id(paper_id))
    if not found or not found[0][0]:
        raise HTTPException(404, "This PDF is no longer on the server. Choose it again to get it back.")
    return bytes(found[0][0])


def save_paper(paper_id: str, paper: dict, pdf: bytes = b"", owner: str | None = None) -> None:
    """owner is the account that uploaded it, or None for a guest."""
    with work() as run:
        run("""INSERT INTO papers (id, paper, pdf, owner) VALUES (%s, %s, %s, %s)
               ON CONFLICT (id) DO UPDATE SET paper = excluded.paper, pdf = excluded.pdf""",
            check_id(paper_id), json.dumps(paper, ensure_ascii=False), pdf, owner)


def save_more(paper_id: str, kind: str, new: dict[str, list[dict]]) -> None:
    """Add questions to a paper. new is {topic or idea id: [questions]}."""
    rows = [(paper_id, kind, item_id, question_id(q), json.dumps(q, ensure_ascii=False), time.time())
            for item_id, questions in new.items() for q in questions]
    if rows:
        with work() as run:
            run(f"INSERT INTO questions (paper_id, kind, item_id, id, question, added) VALUES {places(rows)} ON CONFLICT DO NOTHING",
                *(value for row in rows for value in row))
