"""The short quiz on the brief, and the gap-finder that explains a wrong answer."""
from fastapi import APIRouter, BackgroundTasks, HTTPException

from app.config import setting
from app.models.schemas import NewQuizRequest, QuizAnswer, TraceRequest
from app.pipeline.ai import AiProblem
from app.pipeline.diagnostic import comes_before, get_status, read_answers, trace
from app.pipeline.explainer import get_lesson
from app.pipeline.questions import pick, ran_out, write_more, write_more_later
from app.store import load_paper

router = APIRouter(prefix="/quiz", tags=["quiz"])

ALL_SEEN = "You have now seen every question for this paper, so some of these will repeat."
AI_BUSY = "The AI is too busy to write new questions right now, so you may have seen some of these before."


@router.post("/new")
def new_quiz(sent: NewQuizRequest, background: BackgroundTasks):
    """One question for each topic, new to this student. The right answers stay on the server."""
    paper, note, has_key = load_paper(sent.paper), None, bool(setting("LLM_API_KEY"))
    if ran_out(paper["topics"], sent.seen):
        note = ALL_SEEN
        if has_key:
            try:
                write_more(sent.paper, "topics", sent.seen)
                paper = load_paper(sent.paper)
            except AiProblem:
                note = AI_BUSY
    chosen = [pick(topic, sent.seen) for topic in paper["topics"]]
    repeats = any(q["id"] in sent.seen for q in chosen)

    now_seen = [*sent.seen, *(q["id"] for q in chosen)]
    if has_key and not repeats and ran_out(paper["topics"], now_seen):
        background.add_task(write_more_later, sent.paper, "topics", now_seen)  # so the next quiz is ready at once
    return {"questions": [show(q) for q in chosen], "note": note if repeats else None}


@router.post("/answer")
def answer(sent: QuizAnswer):
    """Mark one answer of the short quiz."""
    topics = load_paper(sent.paper)["topics"]
    if sent.topic >= len(topics):
        raise HTTPException(400, "This paper has no such topic. Start a new quiz.")
    return mark(find(topics[sent.topic], sent.question), sent.choice)


@router.post("/trace")
def next_step(sent: TraceRequest, background: BackgroundTasks):
    """Say what comes next on the map. New questions are written later, so nobody has to wait for them."""
    step = find_gap(sent)
    if step["question"] and setting("LLM_API_KEY"):
        seen = [*sent.seen, *(a.question for a in sent.answers), step["question"]["question"]]
        idea = next(c for c in load_paper(sent.paper)["concepts"] if c["id"] == step["question"]["concept"])
        if ran_out([idea], seen):
            background.add_task(write_more_later, sent.paper, "concepts", seen)
    return step


def find_gap(sent: TraceRequest) -> dict:
    """A question, a lesson, or nothing more to ask.

    The website sends every answer so far, so the server has nothing to remember.
    """
    paper = load_paper(sent.paper)
    concepts = {c["id"]: c for c in paper["concepts"]}
    if any(t < 0 or t >= len(paper["topics"]) for t in sent.missed_topics):
        raise HTTPException(400, "This paper has no such topic. Start a new quiz.")
    if {a.concept for a in sent.answers} - set(concepts) or (sent.clicked and sent.clicked not in concepts):
        raise HTTPException(400, "This idea is not on the map. Reload the page.")

    # Missing a topic in the short quiz counts as missing the ideas it is about.
    marked, last = [(c, False) for t in sent.missed_topics for c in paper["topics"][t]["concepts"]], None
    for a in sent.answers:
        last = mark(find(concepts[a.concept], a.question), a.choice)
        marked.append((a.concept, last["correct"]))

    # Only look at ideas behind the missed topics, and behind anything the student chose to try.
    focus = {c for c, _ in marked}
    for c in list(focus):
        focus |= comes_before(concepts, c)
    step = trace({cid: c for cid, c in concepts.items() if cid in focus}, marked)

    ask, reason, because, lesson = step["ask"], step["reason"], step["because"], None
    if step["gap"]:
        lesson = get_lesson(concepts[step["gap"]])
        ask, reason = step["gap"], "check"
    if sent.clicked:
        ask, reason, because, lesson = sent.clicked, "clicked", None, get_lesson(concepts[sent.clicked])

    question = None
    if ask:
        q = pick(concepts[ask], [*sent.seen, *(a.question for a in sent.answers)])
        question = {"concept": ask, "question": q["id"], "text": q["text"], "options": q["options"], "reason": reason, "because": because}

    passed, missed, _ = read_answers(concepts, marked)
    return {"status": get_status(concepts, passed, missed), "last": last, "lesson": lesson, "question": question}


def show(question: dict) -> dict:
    """A question without its answer."""
    return {k: question[k] for k in ("id", "text", "options")}


def find(item: dict, question_id: str) -> dict:
    for question in item["questions"]:
        if question["id"] == question_id:
            return question
    raise HTTPException(409, "The server restarted and lost this question. Start a new quiz to go on.")


def mark(question: dict, choice: int) -> dict:
    return {"correct": choice == question["answer"], "right": question["answer"], "why": question["why"]}
