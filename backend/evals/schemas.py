from pydantic import BaseModel, Field, model_validator

from app.schemas.evaluation import EvaluationDecision


class EvaluationCase(BaseModel):
    case_id: str = Field(
        min_length=1,
        max_length=100,
    )

    question: str = Field(
        min_length=1,
        max_length=1000,
    )

    answer: str = Field(
        min_length=1,
        max_length=5000,
    )

    competency_name: str = Field(
        min_length=1,
        max_length=100,
    )

    focus_points: list[str] = Field(
        default_factory=list,
        max_length=5,
    )

    expected_score_min: int = Field(
        ge=1,
        le=5,
    )

    expected_score_max: int = Field(
        ge=1,
        le=5,
    )

    expected_decision: EvaluationDecision

    expected_missing_point_keywords: list[str] = Field(
        default_factory=list,
        max_length=5,
    )

    @model_validator(mode="after")
    def validate_score_range(self) -> "EvaluationCase":
        if self.expected_score_min > self.expected_score_max:
            raise ValueError("expected_score_min 不能大于 expected_score_max")

        return self


class EvaluationCaseResult(BaseModel):
    case_id: str

    actual_score: int

    expected_score_min: int

    expected_score_max: int

    score_passed: bool

    actual_decision: EvaluationDecision

    expected_decision: EvaluationDecision

    decision_passed: bool

    actual_decision_reason: str

    actual_missing_points: list[str]

    expected_missing_point_keywords: list[str]

    matched_missing_point_keywords: list[str]

    missing_points_passed: bool

    passed: bool


class EvaluationRunSummary(BaseModel):
    total_cases: int = Field(
        ge=0,
    )

    passed_cases: int = Field(
        ge=0,
    )

    failed_cases: int = Field(
        ge=0,
    )

    pass_rate: float = Field(
        ge=0,
        le=1,
    )

    results: list[EvaluationCaseResult]


class EvaluationCaseStability(BaseModel):
    case_id: str

    runs: int = Field(
        ge=1,
    )

    passed_runs: int = Field(
        ge=0,
    )

    pass_rate: float = Field(
        ge=0,
        le=1,
    )

    scores: list[int]

    decisions: list[EvaluationDecision]

    consistent_decision: bool

    stable: bool


class EvaluationStabilitySummary(BaseModel):
    repetitions: int = Field(
        ge=1,
    )

    total_evaluations: int = Field(
        ge=0,
    )

    passed_evaluations: int = Field(
        ge=0,
    )

    pass_rate: float = Field(
        ge=0,
        le=1,
    )

    stable_cases: int = Field(
        ge=0,
    )

    cases: list[EvaluationCaseStability]
