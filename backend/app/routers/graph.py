"""The concept map. The right answers to the questions stay on the server."""
from fastapi import APIRouter

from app.store import load_paper

router = APIRouter(prefix="/papers", tags=["map"])


@router.get("/{paper_id}/map")
def concept_map(paper_id: str):
    keep = ("id", "name", "page", "used_on", "needs", "x", "y")
    return [{k: c[k] for k in keep} for c in load_paper(paper_id)["concepts"]]
