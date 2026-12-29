"""What each account has saved: its papers, the finished quizzes and the questions already asked."""
import json
import time

from app.db import places, work
from app.models.schemas import SavedPaper
from app.store import check_id

MAX_SEEN = 1000  # for each paper, the newest


def saved_papers(user_id: str) -> list[dict]:
    with work() as run:
        papers = {paper_id: {"id": paper_id, "title": title, "opened": opened, "seen": [], "quizzes": []}
                  for paper_id, title, opened in run("SELECT paper_id, title, opened FROM saved WHERE user_id = %s ORDER BY opened DESC", user_id)}
        for paper_id, question in run("SELECT paper_id, question_id FROM seen WHERE user_id = %s ORDER BY at", user_id):
            papers[paper_id]["seen"].append(question)
        for paper_id, date, answers in run("SELECT paper_id, date, answers FROM quizzes WHERE user_id = %s ORDER BY date", user_id):
            papers[paper_id]["quizzes"].append({"date": date, "answers": json.loads(answers)})
    for paper in papers.values():
        paper["seen"] = paper["seen"][-MAX_SEEN:]
    return list(papers.values())


def save(user_id: str, paper_id: str, sent: SavedPaper) -> None:
    """Adds to what is there and never replaces it. So sending something twice, or from two devices, does no harm."""
    check_id(paper_id)
    now = time.time()
    seen = [(user_id, paper_id, question, now + place / 1e5) for place, question in enumerate(dict.fromkeys(sent.seen))]
    quizzes = [(user_id, paper_id, quiz.date, json.dumps([a.model_dump() for a in quiz.answers], ensure_ascii=False)) for quiz in sent.quizzes]
    with work() as run:
        run("""INSERT INTO saved (user_id, paper_id, title, opened) VALUES (%s, %s, %s, %s) ON CONFLICT (user_id, paper_id) DO UPDATE SET
               title = CASE WHEN excluded.title <> '' THEN excluded.title ELSE saved.title END,
               opened = CASE WHEN excluded.opened > saved.opened THEN excluded.opened ELSE saved.opened END""",
            user_id, paper_id, sent.title.replace("\x00", ""), sent.opened)
        if seen:
            run(f"INSERT INTO seen (user_id, paper_id, question_id, at) VALUES {places(seen)} ON CONFLICT (user_id, paper_id, question_id) DO UPDATE SET at = excluded.at",
                *(value for row in seen for value in row))
        if quizzes:
            run(f"INSERT INTO quizzes (user_id, paper_id, date, answers) VALUES {places(quizzes)} ON CONFLICT DO NOTHING",
                *(value for row in quizzes for value in row))


def remove(user_id: str, paper_id: str) -> None:
    """Takes a paper out of an account, with its quizzes. If this account uploaded it and nobody else saved it, the PDF is deleted too."""
    with work() as run:
        run("DELETE FROM saved WHERE user_id = %s AND paper_id = %s", user_id, paper_id)
        gone = run("DELETE FROM papers WHERE id = %s AND owner = %s AND NOT EXISTS (SELECT 1 FROM saved WHERE paper_id = %s) RETURNING id", paper_id, user_id, paper_id)
        if gone:
            run("DELETE FROM questions WHERE paper_id = %s", paper_id)


def remove_quizzes(user_id: str, paper_id: str) -> None:
    with work() as run:
        run("DELETE FROM quizzes WHERE user_id = %s AND paper_id = %s", user_id, paper_id)
