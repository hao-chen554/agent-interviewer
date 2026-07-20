import asyncio
import json
from unittest.mock import AsyncMock, MagicMock
from app.schemas.evaluation import (
    EvaluationDecision,
    EvaluationResponse,
)
from app.core.config import Settings
from app.schemas.interview import (
    InterviewDifficulty,
    InterviewQuestion,
    InterviewSession,
    InterviewTurn,
)
from app.schemas.planning import (
    InterviewCompetency,
    InterviewPlan,
)
from app.services.question_service import (
    generate_interview_question,
)


def test_question_uses_follow_up_context() -> None:
    competency = InterviewCompetency(
        name="Agent 工作流设计",
        description=("考察有状态工作流的设计能力"),
        focus_points=[
            "状态建模",
            "条件路由",
        ],
        priority=5,
        target_questions=2,
    )

    plan = InterviewPlan(
        strategy="优先考察 Agent 工作流",
        competencies=[competency],
        current_competency_id=(competency.competency_id),
    )

    session = InterviewSession(
        target_position="Agent 开发实习生",
        difficulty=(InterviewDifficulty.MEDIUM),
        question_count=2,
        plan=plan,
    )

    previous_question = InterviewQuestion(
        competency_id=competency.competency_id,
        content=("LangGraph 为什么需要 checkpoint？"),
        topic="LangGraph 持久化",
    )

    previous_evaluation = EvaluationResponse(
        score=2,
        strengths=["知道 checkpoint 可以保存状态"],
        weaknesses=["没有说明失败恢复机制"],
        suggestion=("补充 checkpoint 在故障恢复中的作用"),
        decision=EvaluationDecision.FOLLOW_UP,
        decision_reason=("回答缺少 checkpoint 恢复机制"),
        missing_points=[
            "checkpoint 故障恢复",
        ],
    )

    session.turns.append(
        InterviewTurn(
            question=previous_question,
            answer=("checkpoint 可以保存图的状态。"),
            evaluation=previous_evaluation,
            routing_decision=(EvaluationDecision.FOLLOW_UP),
            routing_reason=("回答存在关键遗漏，继续追问"),
        )
    )

    message = MagicMock()
    message.content = json.dumps(
        {
            "content": ("LangGraph 中如何设计条件路由？"),
            "topic": "LangGraph 条件路由",
        },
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

    settings = Settings(
        llm_api_key="test-secret-key",
        llm_base_url="https://api.deepseek.com",
        llm_model="deepseek-v4-flash",
    )

    question = asyncio.run(
        generate_interview_question(
            session=session,
            client=client,
            settings=settings,
        )
    )

    assert question.competency_id == (competency.competency_id)
    assert question.topic == ("LangGraph 条件路由")

    request_arguments = client.chat.completions.create.await_args.kwargs

    user_content = json.loads(request_arguments["messages"][1]["content"])

    follow_up_context = user_content["follow_up_context"]

    assert follow_up_context is not None

    assert follow_up_context["original_question"] == "LangGraph 为什么需要 checkpoint？"

    assert follow_up_context["previous_answer"] == "checkpoint 可以保存图的状态。"

    assert follow_up_context["missing_points"] == [
        "checkpoint 故障恢复",
    ]

    assert user_content["previous_questions"] == ["LangGraph 为什么需要 checkpoint？"]

    assert user_content["current_competency"]["name"] == "Agent 工作流设计"

    assert user_content["current_competency"]["focus_points"] == [
        "状态建模",
        "条件路由",
    ]
