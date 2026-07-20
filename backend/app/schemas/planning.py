from typing import Self
from uuid import UUID, uuid4

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    model_validator,
)


class PlannedCompetencyResponse(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )

    name: str = Field(
        min_length=1,
        max_length=100,
        description="需要考察的能力名称",
    )

    description: str = Field(
        min_length=1,
        max_length=500,
        description="该能力的具体考察目标",
    )

    focus_points: list[str] = Field(
        min_length=1,
        max_length=5,
        description="需要重点考察的知识点",
    )

    priority: int = Field(
        ge=1,
        le=5,
        description="能力优先级",
    )

    target_questions: int = Field(
        ge=1,
        le=10,
        description="计划考察的题目数量",
    )


class InterviewPlanGenerationResponse(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )

    strategy: str = Field(
        min_length=1,
        max_length=1000,
        description="本场面试的整体考察策略",
    )

    competencies: list[PlannedCompetencyResponse] = Field(
        min_length=1,
        max_length=10,
        description="模型规划的能力维度",
    )


class InterviewCompetency(BaseModel):
    competency_id: UUID = Field(
        default_factory=uuid4,
    )

    name: str = Field(
        min_length=1,
        max_length=100,
        description="需要考察的能力名称",
    )

    description: str = Field(
        min_length=1,
        max_length=500,
        description="该能力的具体考察目标",
    )

    focus_points: list[str] = Field(
        min_length=1,
        max_length=5,
        description="该能力需要重点考察的知识点",
    )

    priority: int = Field(
        ge=1,
        le=5,
        description="能力优先级，5 表示最高",
    )

    target_questions: int = Field(
        ge=1,
        le=10,
        description="计划考察的题目数量",
    )

    completed_questions: int = Field(
        default=0,
        ge=0,
        description="已经完成的题目数量",
    )

    average_score: float | None = Field(
        default=None,
        ge=1,
        le=5,
        description="该能力当前的平均得分",
    )

    confidence: float = Field(
        default=0,
        ge=0,
        le=1,
        description="当前能力评估的可信度",
    )

    @model_validator(mode="after")
    def validate_question_progress(
        self,
    ) -> Self:
        if self.completed_questions > self.target_questions:
            raise ValueError("已完成题目数量不能超过计划题目数量")

        return self


class InterviewPlan(BaseModel):
    strategy: str = Field(
        min_length=1,
        max_length=1000,
        description="本场面试的整体考察策略",
    )

    competencies: list[InterviewCompetency] = Field(
        min_length=1,
        max_length=10,
        description="本场面试需要考察的能力",
    )

    current_competency_id: UUID | None = Field(
        default=None,
        description="当前正在考察的能力 ID",
    )

    @model_validator(mode="after")
    def validate_current_competency(
        self,
    ) -> Self:
        if self.current_competency_id is None:
            return self

        competency_ids = {competency.competency_id for competency in self.competencies}

        if self.current_competency_id not in competency_ids:
            raise ValueError("当前能力必须存在于面试计划中")

        return self
