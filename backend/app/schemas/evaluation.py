from enum import StrEnum

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
)


class EvaluationDecision(StrEnum):
    FOLLOW_UP = "follow_up"
    NEXT_TOPIC = "next_topic"
    COMPLETE = "complete"


class EvaluationRequest(BaseModel):
    question: str = Field(
        min_length=1,
        max_length=1000,
    )

    answer: str = Field(
        min_length=1,
        max_length=5000,
    )

    competency_name: str | None = Field(
        default=None,
        max_length=100,
    )

    focus_points: list[str] = Field(
        default_factory=list,
        max_length=5,
    )


class EvaluationBase(BaseModel):
    score: int = Field(
        ge=1,
        le=5,
    )

    strengths: list[str]

    weaknesses: list[str]

    suggestion: str


class EvaluationGenerationResponse(EvaluationBase):
    model_config = ConfigDict(
        extra="forbid",
    )

    decision: EvaluationDecision

    decision_reason: str = Field(
        min_length=1,
        max_length=1000,
    )

    missing_points: list[str] = Field(
        max_length=5,
    )


class EvaluationResponse(EvaluationBase):
    decision: EvaluationDecision = EvaluationDecision.NEXT_TOPIC

    decision_reason: str = ""

    missing_points: list[str] = Field(
        default_factory=list,
        max_length=5,
    )
