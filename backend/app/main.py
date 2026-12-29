import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import FRONTEND_ORIGIN
from app.db import DatabaseProblem
from app.routers import account, graph, papers, quiz

app = FastAPI(title="PaperTrace API")


@app.middleware("http")
async def explain_crashes(request: Request, go_on):
    """If our own code fails, the student still gets a clear message. The details go to the log."""
    try:
        return await go_on(request)
    except Exception:
        logging.getLogger("papertrace").exception("%s %s failed", request.method, request.url.path)
        return JSONResponse({"detail": "Something went wrong on the server. Please try again in a moment."}, 500)


@app.exception_handler(RequestValidationError)
async def explain_bad_request(request: Request, problem: RequestValidationError):
    logging.getLogger("papertrace").warning("%s was refused: %s", request.url.path, [(e["loc"], e["msg"]) for e in problem.errors()])
    return JSONResponse({"detail": "The page sent something the server did not understand. Reload the page, then try again."}, 422)


@app.exception_handler(DatabaseProblem)
async def explain_no_database(request: Request, problem: DatabaseProblem):
    return JSONResponse({"detail": str(problem)}, 503)


# The browser may only call this server from our own website. This comes last, so that error messages get through too.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_ORIGIN],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(papers.router)
app.include_router(graph.router)
app.include_router(quiz.router)
app.include_router(account.router)


@app.get("/health")
def health_check():
    return {"status": "ok", "service": "papertrace"}
