import asyncio
import json
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.core.config import Settings
from app.core.exceptions import ModelResponseError
from app.schemas.interview import (
    InterviewDifficulty,
    InterviewSession,
)
from app.services.planning_service import (
    generate_interview_plan,
)


def create_settings() -> Settings:
    return Settings(
        llm_api_key="test-secret-key",
        llm_base_url="https://api.deepseek.com",
        llm_model="deepseek-v4-flash",
    )


def create_session() -> InterviewSession:
    return InterviewSession(
        target_position="Agent 开发实习生",
        difficulty=(InterviewDifficulty.MEDIUM),
        question_count=3,
    )


def create_client_with_response(
    payload: dict[str, object],
) -> MagicMock:
    message = MagicMock()
    message.content = json.dumps(
        payload,
        ensure_ascii=False,
    )

    choice = MagicMock()
    choice.message = message

    response = MagicMock()
    response.choices = [choice]

    client = MagicMock()
    client.chat.completions.create = AsyncMock(
        return_value=response,
    )

    return client


def test_generate_interview_plan() -> None:
    client = create_client_with_response(
        {
            "strategy": ("优先考察 Agent 工作流，再考察模型应用能力。"),
            "competencies": [
                {
                    "name": "Agent 工作流设计",
                    "description": ("考察 LangGraph 工作流设计能力"),
                    "focus_points": [
                        "状态建模",
                        "条件路由",
                    ],
                    "priority": 5,
                    "target_questions": 2,
                },
                {
                    "name": "LLM 应用开发",
                    "description": ("考察模型 API 与结构化输出"),
                    "focus_points": [
                        "Prompt 设计",
                        "错误处理",
                    ],
                    "priority": 4,
                    "target_questions": 1,
                },
            ],
        }
    )

    plan = asyncio.run(
        generate_interview_plan(
            session=create_session(),
            client=client,
            settings=create_settings(),
        )
    )

    assert len(plan.competencies) == 2
    assert sum(competency.target_questions for competency in plan.competencies) == 3

    first_competency = plan.competencies[0]

    assert plan.current_competency_id == (first_competency.competency_id)
    assert first_competency.completed_questions == 0
    assert first_competency.average_score is None
    assert first_competency.confidence == 0

    client.chat.completions.create.assert_awaited_once()


def test_rejects_incorrect_question_total() -> None:
    client = create_client_with_response(
        {
            "strategy": "测试策略",
            "competencies": [
                {
                    "name": "Agent 工作流设计",
                    "description": "测试描述",
                    "focus_points": ["状态建模"],
                    "priority": 5,
                    "target_questions": 1,
                }
            ],
        }
    )

    with pytest.raises(
        ModelResponseError,
        match="题目总数与用户设置不一致",
    ):
        asyncio.run(
            generate_interview_plan(
                session=create_session(),
                client=client,
                settings=create_settings(),
            )
        )
