"""Makes every quiz new: picks questions the student has not seen, and has the AI write more before they run out.

"items" are the topics or the ideas of a paper. Each one has a list of questions that only ever grows.
"""
import logging
import random
import threading
from difflib import SequenceMatcher

from app.models.schemas import AiQuestionSets
from app.pipeline.ai import QUICK_MODELS, AiProblem, ask_ai
from app.pipeline.mapper import mix_options
from app.store import load_paper, save_more

log = logging.getLogger("papertrace")
writing: dict[tuple, threading.Lock] = {}  # so that two people never pay for the same questions

TASK = """Write quiz questions for a student who has read the notes below.
For every numbered part, write 3 new questions, and make them different kinds:
- one that asks why something is done or why it works,
- one that asks what would happen if something changed or was missing,
- one with a small new example, or a comparison.
The notes of that part must give enough information to answer. Exactly one answer may be correct.
Never ask for a date, a score, a name or a number from the paper. That tests memory, not understanding.
Don't repeat a question from the "Already asked" list, not even in other words.
Keep all four answers about equally long."""


def unseen(item: dict, seen) -> list[dict]:
    return [q for q in item["questions"] if q["id"] not in seen]


def pick(item: dict, seen: list[str]) -> dict:
    """A question the student has not seen. If there is none, the one they saw longest ago."""
    last_seen = {question_id: when for when, question_id in enumerate(seen)}
    return random.choice(unseen(item, last_seen) or [min(item["questions"], key=lambda q: last_seen[q["id"]])])


def ran_out(items: list[dict], seen) -> bool:
    return any(not unseen(item, seen) for item in items)


def write_more(paper_id: str, kind: str, seen: list[str]) -> None:
    """Have the AI write new questions if the student has seen them all. kind is "topics" or "concepts"."""
    with writing.setdefault((paper_id, kind), threading.Lock()):
        paper = load_paper(paper_id)  # read it only now, because another request may have just added some
        if not ran_out(paper[kind], seen):
            return
        short = [item for item in paper[kind] if len(unseen(item, seen)) < 2]
        reply = ask_ai(AiQuestionSets, [{"type": "text", "text": TASK + "\n\n" + notes(paper, kind, short)}], models=QUICK_MODELS, pauses=(0,), seconds=40)
        old = [q["text"] for item in paper[kind] for q in item["questions"]]
        new = {}
        for part in reply.sets:
            for q in part.questions:
                if 1 <= part.number <= len(short) and not any(alike(q.text, text) for text in old):
                    new.setdefault(short[part.number - 1]["id"], []).append(mix_options(q))
                    old.append(q.text)
        save_more(paper_id, kind, new)


def write_more_later(paper_id: str, kind: str, seen: list[str]) -> None:
    """The same, but after the student got their page. If it fails, the next quiz tries again."""
    try:
        write_more(paper_id, kind, seen)
    except AiProblem as problem:
        log.warning("No new questions for %s yet: %s", paper_id, problem)
    except Exception:
        log.exception("Could not write new questions for %s", paper_id)


def notes(paper: dict, kind: str, items: list[dict]) -> str:
    """What the AI may use to write the questions."""
    ideas = {c["id"]: c for c in paper["concepts"]}
    parts = [f"Paper: {paper['title']}. {paper['about']}"]
    for number, item in enumerate(items, 1):
        if kind == "topics":
            text = [item["title"], item["summary"], *(f"{ideas[c]['name']}: {ideas[c]['idea']} Example: {ideas[c]['example']}" for c in item["concepts"])]
        else:
            text = [item["name"], item["idea"], f"Example: {item['example']}"]
        asked = [f"- {q['text']}" for q in item["questions"]]
        parts.append("\n".join([f"Part {number}: {text[0]}", *text[1:], "Already asked:", *asked]))
    return "\n\n".join(parts)


def alike(a: str, b: str) -> bool:
    return SequenceMatcher(None, a.casefold(), b.casefold(), autojunk=False).ratio() > 0.85
