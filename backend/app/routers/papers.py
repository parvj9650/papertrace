"""Upload a PDF, follow its progress, then get its topics and formulas."""
import hashlib
import logging
import threading

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Response, UploadFile

from app.accounts import user_or_guest
from app.config import setting
from app.db import DatabaseProblem
from app.pipeline.ai import AiProblem
from app.pipeline.mapper import build_paper, read_with_ai
from app.pipeline.questions import write_more_later
from app.pipeline.reader import PdfProblem, read_pdf
from app.store import has_paper, load_paper, load_pdf, save_paper

router = APIRouter(prefix="/papers", tags=["papers"])
log = logging.getLogger("papertrace")
MAX_BYTES = 20 * 1024 * 1024

# What is happening to each upload: {paper id: {"state": ..., "message": ..., "pages": ...}}
progress: dict[str, dict] = {}
cancelled: set[str] = set()
lock = threading.Lock()


@router.post("/upload")
def upload(file: UploadFile, background: BackgroundTasks, user: str | None = Depends(user_or_guest)):
    data = file.file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "This PDF is larger than 20 MB. Make it smaller, or upload only the pages you need.")
    if b"%PDF-" not in data[:1024]:
        raise HTTPException(415, "This file is not a PDF. Open it, save or print it as a PDF, then upload that.")

    paper_id = hashlib.sha256(data).hexdigest()[:16]  # the same PDF always gets the same id
    if has_paper(paper_id):
        return {"id": paper_id, "state": "ready", "message": "", "pages": None}
    with lock:
        cancelled.discard(paper_id)
        if progress.get(paper_id, {}).get("state") not in ("reading", "thinking"):
            progress[paper_id] = {"state": "reading", "message": "Reading the pages", "pages": None}
            background.add_task(process, paper_id, data, user)
    return {"id": paper_id, **progress[paper_id]}


@router.post("/{paper_id}/cancel")
def cancel_upload(paper_id: str):
    with lock:
        cancelled.add(paper_id)
        progress.pop(paper_id, None)
    return {"done": True}


def process(paper_id: str, data: bytes, user: str | None) -> None:
    """Runs after the upload is answered: read the PDF, ask the AI, check its work, save."""
    def report(state, message, pages=None):
        with lock:
            if paper_id in cancelled:
                return
            progress[paper_id] = {"state": state, "message": message, "pages": pages}

    count = None
    try:
        pages = read_pdf(data)
        count = len(pages)
        if paper_id in cancelled:
            return
        if not setting("LLM_API_KEY"):
            words = sum(len(p.split()) for p in pages)
            return report("needs_key", f"I read all {count} pages, about {words:,} words. Finding the topics and formulas needs an AI key.", count)
        report("thinking", "Finding the important topics and formulas", count)
        paper = build_paper(read_with_ai(data, lambda message: report("thinking", message, count), pages=pages), pages)
        if paper_id in cancelled:
            return
        save_paper(paper_id, paper, data, user)
        report("ready", "", count)
        first = [q["id"] for topic in load_paper(paper_id)["topics"] for q in topic["questions"]]
        write_more_later(paper_id, "topics", first)  # the student is reading now, so get a second quiz ready
    except (PdfProblem, AiProblem, DatabaseProblem) as problem:
        report("failed", str(problem), count)
    except Exception:
        log.exception("Could not process paper %s", paper_id)
        report("failed", "Something went wrong while reading this PDF. Please try again. If it happens twice, try another PDF.", count)


@router.get("/{paper_id}/status")
def status(paper_id: str):
    if paper_id in progress:
        return {"id": paper_id, **progress[paper_id]}
    if has_paper(paper_id):
        return {"id": paper_id, "state": "ready", "message": "", "pages": None}
    raise HTTPException(404, "The server restarted while it was reading your PDF. Please choose the PDF again.")


@router.get("/{paper_id}")
def overview(paper_id: str):
    """The brief, which a student sees first: what the paper is about, its topics and its formulas."""
    paper = load_paper(paper_id)
    topics = [{k: t[k] for k in ("title", "summary", "page")} for t in paper["topics"]]
    return {"id": paper_id, **{k: paper[k] for k in ("title", "about", "page_count", "pdf", "formulas")}, "topics": topics}


@router.get("/{paper_id}/pdf")
def pdf(paper_id: str):
    return Response(load_pdf(paper_id), media_type="application/pdf", headers={"Content-Disposition": f'inline; filename="{paper_id}.pdf"', "Cache-Control": "private, max-age=3600"})
