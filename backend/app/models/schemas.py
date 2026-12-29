"""The shape of the data. Pydantic checks that everything matches it, including the AI's reply."""
from typing import Annotated

from pydantic import BaseModel, Field, model_validator


# ---- what we ask the AI to send back ----
class AiQuestion(BaseModel):
    text: str
    right: str = Field(description="The one correct answer, short")
    wrong: list[str] = Field(min_length=3, max_length=3, description="Three believable wrong answers, about as long as the right one")
    why: str = Field(description="One simple sentence that explains the right answer")

    @model_validator(mode="after")
    def options_must_differ(self):
        if len({o.strip().casefold() for o in (self.right, *self.wrong)}) != 4:
            raise ValueError("two answers are the same")
        return self


class AiTopic(BaseModel):
    title: str = Field(description="Short topic name, at most 8 words")
    summary: str = Field(description="2 or 3 short sentences in simple words")
    page: int = Field(description="PDF page where the paper explains this. The first page of the file is 1")
    quote: str = Field(description="8 to 20 words copied exactly from that page. Pick a sentence with no math symbols in it")
    concepts: list[str] = Field(description="Names of concepts from the concepts list that a reader needs for this topic")
    question: AiQuestion = Field(description="A quiz question that the summary above gives enough information to answer")


class AiSymbol(BaseModel):
    symbol: str = Field(description="LaTeX without $ signs")
    meaning: str = Field(description="What it stands for, in a few simple words")


class AiFormula(BaseModel):
    name: str
    latex: str = Field(description="The formula exactly as the paper gives it, in LaTeX without $ signs")
    page: int = Field(description="PDF page the formula is on. The first page of the file is 1")
    quote: str = Field(description="8 to 20 words copied exactly from a sentence near the formula on that page. Pick words with no math symbols in them")
    meaning: str = Field(description="What the formula does, in 1 or 2 simple sentences")
    symbols: list[AiSymbol] = Field(min_length=1, max_length=10)


class AiConcept(BaseModel):
    name: str
    explained_in_paper: bool = Field(description="False if the paper uses this idea but assumes the reader already knows it")
    page: int = Field(description="PDF page where it is explained, or first used if it is not explained")
    quote: str = Field(description="8 to 20 words copied exactly from that page. Pick a sentence with no math symbols in it")
    needs: list[str] = Field(description="Names of concepts from this list that must be understood first. Direct needs only")
    idea: str = Field(description="2 or 3 short sentences that teach the idea in simple words")
    example: str = Field(description="One small, concrete example")
    questions: list[AiQuestion] = Field(min_length=1, max_length=2)


class AiQuestionSet(BaseModel):
    number: int = Field(description="The number of the part these questions are about")
    questions: list[AiQuestion] = Field(min_length=1)


class AiQuestionSets(BaseModel):
    """New questions for a paper that was read before."""
    sets: list[AiQuestionSet] = Field(min_length=1)


class AiPaper(BaseModel):
    title: str
    about: str = Field(description="What the paper is about and why it matters, in 2 simple sentences")
    topics: list[AiTopic] = Field(min_length=2, max_length=8)
    formulas: list[AiFormula] = Field(max_length=8, description="The most important formulas. Empty if the paper has none")
    concepts: list[AiConcept] = Field(min_length=3, max_length=15)


# ---- what the website sends us ----
Short, Long = Annotated[str, Field(max_length=300)], Annotated[str, Field(max_length=3000)]
SeenQuestions = Annotated[list[Annotated[str, Field(max_length=40)]], Field(default=[], max_length=2000)]  # ids, the newest last
Date = Annotated[str, Field(pattern=r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z$")]  # like 2026-12-30T09:15:00.000Z


class Answer(BaseModel):
    concept: str
    question: str
    choice: int = Field(ge=0, le=3)


class NewQuizRequest(BaseModel):
    paper: str
    seen: SeenQuestions


class QuizAnswer(BaseModel):
    """One answer in the short quiz on the brief."""
    paper: str
    topic: int = Field(ge=0)
    question: str
    choice: int = Field(ge=0, le=3)


class TraceRequest(BaseModel):
    """Everything the gap-finder needs to decide the next step."""
    paper: str
    missed_topics: list[int] = Field(default=[], max_length=20)
    answers: list[Answer] = Field(default=[], max_length=500)
    seen: SeenQuestions
    clicked: str | None = None


class SignIn(BaseModel):
    name: Short  # or the email
    password: Short


class SignUp(SignIn):
    email: Short


class GoogleSignIn(BaseModel):
    credential: str = Field(max_length=5000)  # made by Google's button


class SavedAnswer(BaseModel):
    """One answer in a finished quiz, with everything needed to show it again."""
    topic: Short
    page: int | None
    text: Long
    options: list[Long] = Field(min_length=2, max_length=6)
    choice: int = Field(ge=0, le=5)
    right: int = Field(ge=0, le=5)
    why: Long


class SavedQuiz(BaseModel):
    date: Date
    answers: list[SavedAnswer] = Field(min_length=1, max_length=20)


class SavedPaper(BaseModel):
    """What the website adds to an account. Only the new parts are sent."""
    title: Short = ""
    opened: Date
    seen: SeenQuestions
    quizzes: list[SavedQuiz] = Field(default=[], max_length=1000)
