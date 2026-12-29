"""Map: the AI finds the topics, formulas and ideas in the PDF. Then plain code checks its work."""
import base64
import random

from app.models.schemas import AiPaper, AiQuestion
from app.pipeline.ai import LARGE_MODEL_TIMEOUT, MODEL_TIMEOUT, ask_ai
from app.pipeline.explainer import find_page
from app.pipeline.layout import clean_links, place

TASK = """Read the attached paper and return:
1. topics: the 4 or 5 most important topics a student should take away, in the order the paper presents them.
   Together the summaries are a short brief of the whole paper. Give each topic one quiz question.
2. formulas: up to 6 of the most important formulas, with the meaning of every symbol. Leave this empty if the paper has none.
3. concepts: the 6 to 8 ideas a reader must understand. Include basic ideas that the paper uses but does not explain.
   For each, list the other concepts it directly needs. Never let two concepts need each other.
   Give each concept one quiz question of its own.
Questions test understanding, not memory of the wording. Exactly one answer may be correct.
Page numbers count from the first page of the PDF file, which is page 1."""


LARGE_PDF_BYTES = 1_500_000  # above 1.5 MB, send extracted text instead of raw base64 PDF
LARGE_PDF_PAGES = 10
MAX_TEXT_CHARS = 45_000


def clean_page_text(text: str) -> str:
    """Drop repetitive archive footers and extra blank lines so the AI reads faster."""
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    lines = [line for line in lines if not line.lower().startswith(("this content downloaded from", "all use subject to https://about.jstor.org"))]
    return "\n".join(lines)


def read_with_ai(pdf: bytes, say=lambda message: None, pages: list[str] | None = None) -> AiPaper:
    """Send the PDF (or extracted page text for large files) to the AI. say(message) reports progress."""
    is_large = len(pdf) >= LARGE_PDF_BYTES or (pages is not None and len(pages) > LARGE_PDF_PAGES)
    if is_large and pages:
        numbered = "\n\n".join(f"--- Page {i} ---\n{clean_page_text(text)}" for i, text in enumerate(pages, 1))
        if len(numbered) > MAX_TEXT_CHARS:
            numbered = numbered[:MAX_TEXT_CHARS] + "\n\n[Remaining pages truncated to fit model limit.]"
        parts = [{"type": "text", "text": numbered}, {"type": "text", "text": TASK}]
        return ask_ai(AiPaper, parts, seconds=LARGE_MODEL_TIMEOUT, say=say)
    document = {"type": "document", "data": base64.b64encode(pdf).decode("ascii"), "mime_type": "application/pdf"}
    return ask_ai(AiPaper, [document, {"type": "text", "text": TASK}], seconds=LARGE_MODEL_TIMEOUT if is_large else MODEL_TIMEOUT, say=say)


def build_paper(ai: AiPaper, pages: list[str]) -> dict:
    """Check pages, links and questions, and return the paper in the form we save."""
    ids = {}
    for concept in ai.concepts:
        ids.setdefault(concept.name.strip().casefold(), f"c{len(ids) + 1}")

    def to_ids(names):
        found = [ids.get(n.strip().casefold()) for n in names]
        return list(dict.fromkeys(i for i in found if i))

    concepts = {}
    for c in ai.concepts:
        cid = ids[c.name.strip().casefold()]
        if cid in concepts:
            continue  # the AI listed the same concept twice
        page = find_page(c.quote, c.page, pages)
        concepts[cid] = {
            "id": cid, "name": c.name.strip(), "page": page if c.explained_in_paper else None, "used_on": page,
            "needs": [n for n in to_ids(c.needs) if n != cid], "idea": c.idea, "example": c.example,
            "questions": [mix_options(q) for q in c.questions],
        }
    clean_links(concepts)
    place(concepts)
    return {
        "title": ai.title, "about": ai.about, "page_count": len(pages), "pdf": None,
        "topics": [{"title": t.title, "summary": t.summary, "page": find_page(t.quote, t.page, pages), "concepts": to_ids(t.concepts),
                    "questions": [mix_options(t.question)]} for t in ai.topics],
        "formulas": [{"name": f.name, "latex": fix_latex(f.latex), "page": find_page(f.quote, f.page, pages), "meaning": f.meaning,
                      "symbols": [{"symbol": fix_latex(s.symbol), "meaning": s.meaning} for s in f.symbols]} for f in ai.formulas],
        "concepts": list(concepts.values()),
    }


def mix_options(q: AiQuestion) -> dict:
    """Shuffle the options, so the right answer is not always in the same place."""
    options = [q.right, *q.wrong]
    random.Random(q.text).shuffle(options)
    return {"text": q.text, "options": options, "answer": options.index(q.right), "why": q.why}


def fix_latex(text: str) -> str:
    """Undo a common slip: the AI writes \\frac, but JSON reads \\f as a special character."""
    for broken, right in (("\x0c", r"\f"), ("\x08", r"\b"), ("\t", r"\t"), ("\r", r"\r")):
        text = text.replace(broken, right)
    return text.strip().strip("$").strip()
