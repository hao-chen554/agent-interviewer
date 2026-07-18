from uuid import UUID

from pydantic import BaseModel, Field

from app.schemas.interview import InterviewDifficulty


class InterviewTurnReport(BaseModel):
    question_id: UUID
    question: str
    topic: str
    answer: str
    score: int = Field(ge=1, le=5)
    strengths: list[str]
    weaknesses: list[str]
    suggestion: str


class InterviewReport(BaseModel):
    session_id: UUID
    target_position: str
    difficulty: InterviewDifficulty
    overall_score: float = Field(ge=1, le=5)
    planned_questions: int
    completed_questions: int
    strengths: list[str]
    weaknesses: list[str]
    suggestions: list[str]
    turns: list[InterviewTurnReport]
