from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.schemas.planning import (
    InterviewCompetency,
    InterviewPlan,
    InterviewPlanGenerationResponse,
)


def create_test_competency() -> InterviewCompetency:
    return InterviewCompetency(
        name="Agent 工作流设计",
        description=("考察候选人设计有状态 Agent 工作流的能力"),
        focus_points=[
            "状态建模",
            "条件路由",
            "故障恢复",
        ],
        priority=5,
        target_questions=2,
    )


def test_create_interview_plan() -> None:
    competency = create_test_competency()

    plan = InterviewPlan(
        strategy=("优先考察 Agent 工作流设计，再根据回答决定是否追问。"),
        competencies=[competency],
        current_competency_id=(competency.competency_id),
    )

    assert len(plan.competencies) == 1
    assert plan.current_competency_id == (competency.competency_id)
    assert competency.completed_questions == 0
    assert competency.average_score is None
    assert competency.confidence == 0


def test_rejects_invalid_competency_progress() -> None:
    with pytest.raises(
        ValidationError,
        match="已完成题目数量不能超过",
    ):
        InterviewCompetency(
            name="Python 异步编程",
            description="考察异步任务管理能力",
            focus_points=["任务取消"],
            priority=5,
            target_questions=1,
            completed_questions=2,
        )


def test_rejects_unknown_current_competency() -> None:
    competency = create_test_competency()

    with pytest.raises(
        ValidationError,
        match="当前能力必须存在",
    ):
        InterviewPlan(
            strategy="测试面试策略",
            competencies=[competency],
            current_competency_id=uuid4(),
        )


def test_validate_plan_generation_response() -> None:
    response = InterviewPlanGenerationResponse.model_validate(
        {
            "strategy": ("优先考察 Agent 核心能力，并根据回答深度动态追问。"),
            "competencies": [
                {
                    "name": "Agent 工作流设计",
                    "description": ("考察有状态工作流的设计和实现能力"),
                    "focus_points": [
                        "状态建模",
                        "条件路由",
                        "持久化",
                    ],
                    "priority": 5,
                    "target_questions": 2,
                }
            ],
        }
    )

    assert len(response.competencies) == 1

    competency = response.competencies[0]

    assert competency.name == ("Agent 工作流设计")
    assert competency.priority == 5
    assert competency.target_questions == 2


def test_generated_plan_rejects_runtime_fields() -> None:
    with pytest.raises(ValidationError):
        (
            InterviewPlanGenerationResponse.model_validate(
                {
                    "strategy": "测试策略",
                    "competencies": [
                        {
                            "name": "Python 异步编程",
                            "description": ("考察异步任务管理"),
                            "focus_points": ["事件循环"],
                            "priority": 4,
                            "target_questions": 1,
                            "completed_questions": 1,
                        }
                    ],
                }
            )
        )
