from datetime import UTC, datetime
from enum import StrEnum
from uuid import UUID, uuid4
from app.schemas.planning import InterviewPlan
from pydantic import BaseModel, Field

from app.schemas.evaluation import (
    EvaluationDecision,
    EvaluationResponse,
)


class InterviewDifficulty(StrEnum):
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"


class InterviewStatus(StrEnum):
    CREATED = "created"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"


class InterviewCreateRequest(BaseModel):
    target_position: str = Field(
        min_length=1,
        max_length=100,
        description="用户希望模拟面试的目标岗位",
    )
    difficulty: InterviewDifficulty = InterviewDifficulty.MEDIUM
    question_count: int = Field(
        default=5,
        ge=1,
        le=10,
        description="本次面试的题目数量",
    )


class QuestionGenerationResponse(BaseModel):
    content: str = Field(
        min_length=1,
        max_length=2000,
        description="生成的面试问题",
    )
    topic: str = Field(
        min_length=1,
        max_length=100,
        description="问题考察的主题",
    )


class InterviewQuestion(BaseModel):
    question_id: UUID = Field(default_factory=uuid4)
    competency_id: UUID | None = None
    content: str = Field(
        min_length=1,
        max_length=2000,
        description="面试问题内容",
    )
    topic: str = Field(
        min_length=1,
        max_length=100,
        description="问题考察的主题",
    )


class InterviewTurn(BaseModel):
    question: InterviewQuestion
    answer: str = Field(
        min_length=1,
        max_length=5000,
        description="候选人的回答",
    )
    evaluation: EvaluationResponse
    routing_decision: EvaluationDecision = EvaluationDecision.NEXT_TOPIC

    routing_reason: str = ""


class InterviewAnswerRequest(BaseModel):
    answer: str = Field(
        min_length=1,
        max_length=5000,
        description="候选人对当前问题的回答",
    )


class InterviewSession(BaseModel):
    session_id: UUID = Field(default_factory=uuid4)
    target_position: str
    difficulty: InterviewDifficulty
    question_count: int
    status: InterviewStatus = InterviewStatus.CREATED
    current_question: InterviewQuestion | None = None
    turns: list[InterviewTurn] = Field(default_factory=list)

    plan: InterviewPlan | None = None

    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
