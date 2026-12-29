"""Explain: check the AI's page numbers, and prepare the lesson for one concept."""
import unicodedata
from difflib import SequenceMatcher


def squash(text: str) -> str:
    """Keep only letters and digits, so line breaks, hyphens and spacing don't matter."""
    return "".join(ch for ch in unicodedata.normalize("NFKC", text).lower() if ch.isalnum())


def likeness(wanted: str, page: str) -> float:
    """How much of a squashed quote is in one place on a page, from 0 to 1.

    Many PDFs have no text for math symbols, so a true quote can have small pieces missing.
    """
    longest = SequenceMatcher(None, wanted, page, autojunk=False).find_longest_match()
    if longest.size < 15:
        return 0
    start = max(longest.b - longest.a - 30, 0)  # only look around the longest matching piece
    nearby = page[start:longest.b - longest.a + len(wanted) + 30]
    pieces = SequenceMatcher(None, wanted, nearby, autojunk=False).get_matching_blocks()
    return sum(p.size for p in pieces if p.size >= 4) / len(wanted)


def find_page(quote: str, page: int, pages: list[str]) -> int | None:
    """Return the page that really contains the quote, or None if no page does.

    The AI's page is tried first. If the quote is on another page, that page is returned instead.
    """
    wanted = squash(quote)
    if len(wanted) < 20:  # too short to prove anything
        return None
    texts = {n: squash(text) for n, text in enumerate(pages, 1)}
    order = sorted(texts, key=lambda n: n != page)  # the AI's page first
    for number in order:
        if wanted in texts[number]:
            return number
    best = max(order, key=lambda n: likeness(wanted, texts[n]))
    return best if likeness(wanted, texts[best]) >= 0.75 else None


def get_lesson(concept: dict) -> dict:
    """What the lesson card shows. "page" is None when the paper doesn't explain the idea."""
    return {k: concept.get(k) for k in ("id", "name", "idea", "example", "page", "used_on")}
