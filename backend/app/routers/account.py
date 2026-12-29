"""Sign up, sign in, and the papers an account has saved."""
from fastapi import APIRouter, Depends

from app import accounts, records
from app.config import setting
from app.models.schemas import GoogleSignIn, SavedPaper, SignIn, SignUp

router = APIRouter(prefix="/account", tags=["account"])


@router.post("/signup")
def sign_up(sent: SignUp):
    return accounts.sign_up(sent.email, sent.name, sent.password)


@router.post("/signin")
def sign_in(sent: SignIn):
    return accounts.sign_in(sent.name, sent.password)


@router.get("/google")
def google_button():
    """What the website needs to show the Google button. Empty means: no button. This id is not a secret."""
    return {"client_id": setting("GOOGLE_CLIENT_ID")}


@router.post("/google")
def sign_in_with_google(sent: GoogleSignIn):
    return accounts.sign_in_with_google(sent.credential)


@router.post("/signout")
def sign_out(token: str = Depends(accounts.token_sent)):
    accounts.sign_out(token)
    return {"done": True}


@router.get("/papers")
def papers(user: str = Depends(accounts.user)):
    return records.saved_papers(user)


@router.post("/papers/{paper_id}")
def save_paper(paper_id: str, sent: SavedPaper, user: str = Depends(accounts.user)):
    records.save(user, paper_id, sent)
    return {"done": True}


@router.delete("/papers/{paper_id}")
def remove_paper(paper_id: str, user: str = Depends(accounts.user)):
    records.remove(user, paper_id)
    return {"done": True}


@router.delete("/papers/{paper_id}/quizzes")
def remove_quizzes(paper_id: str, user: str = Depends(accounts.user)):
    records.remove_quizzes(user, paper_id)
    return {"done": True}
