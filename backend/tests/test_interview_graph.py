import asyncio
import json
from unittest.mock import AsyncMock, MagicMock
from app.schemas.planning import (
    InterviewCompetency,
    InterviewPlan,
)
from app.schemas.evaluation import (
    EvaluationDecision,
)
from app.core.config import Settings
from app.schemas.interview import (
    InterviewDifficulty,
    InterviewQuestion,
    InterviewSession,
    InterviewStatus,
)
from app.workflows.interview_graph import (
    InterviewGraphContext,
    interview_graph,
)


def create_graph_config(session: InterviewSession) -> dict:
    return {
        "configurable": {
            "thread_id": str(session.session_id),
        }
    }


def create_model_response(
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

    return response


def create_context(
    *responses: MagicMock,
) -> InterviewGraphContext:
    client = MagicMock()
    client.chat.completions.create = AsyncMock(
        side_effect=responses,
    )

    settings = Settings(
        llm_api_key="test-secret-key",
        llm_base_url="https://api.deepseek.com",
        llm_model="deepseek-v4-flash",
    )

    return InterviewGraphContext(
        client=client,
        settings=settings,
    )


def create_session(
    status: InterviewStatus,
    question_count: int = 5,
) -> InterviewSession:
    session = InterviewSession(
        target_position="Python Agent 开发实习生",
        difficulty=InterviewDifficulty.MEDIUM,
        question_count=question_count,
        status=status,
    )

    if status == InterviewStatus.IN_PROGRESS:
        session.current_question = InterviewQuestion(
            content="请解释 Python 中的异步编程模型。",
            topic="Python 异步编程",
        )

    return session


def test_created_session_generates_question() -> None:
    session = create_session(InterviewStatus.CREATED)
    context = create_context(
        create_plan_response(session.question_count),
        create_model_response(
            {
                "content": "请解释 Python 中的异步编程模型。",
                "topic": "Python 异步编程",
            }
        ),
    )

    result = asyncio.run(
        interview_graph.ainvoke(
            {
                "session": session,
            },
            context=context,
            config=create_graph_config(session),
        )
    )

    updated_session = result["session"]

    assert updated_session.status == InterviewStatus.IN_PROGRESS
    assert updated_session.current_question is not None
    assert (
        updated_session.current_question.content == "请解释 Python 中的异步编程模型。"
    )
    assert updated_session.plan is not None
    assert len(updated_session.plan.competencies) == 1
    assert updated_session.plan.current_competency_id is not None


def test_in_progress_session_waits_without_answer() -> None:
    session = create_session(InterviewStatus.IN_PROGRESS)
    context = create_context()

    result = asyncio.run(
        interview_graph.ainvoke(
            {
                "session": session,
            },
            context=context,
            config=create_graph_config(session),
        )
    )

    assert result["next_action"] == "wait_for_answer"
    assert result["session"] == session


def test_answer_is_evaluated_and_next_question_is_generated() -> None:
    session = create_session(
        InterviewStatus.IN_PROGRESS,
        question_count=2,
    )
    competency = InterviewCompetency(
        name="Python 异步编程",
        description="考察异步编程能力",
        focus_points=[
            "事件循环",
            "任务调度",
        ],
        priority=5,
        target_questions=2,
    )

    session.plan = InterviewPlan(
        strategy="优先考察异步编程",
        competencies=[competency],
        current_competency_id=(competency.competency_id),
    )

    assert session.current_question is not None

    session.current_question.competency_id = competency.competency_id
    context = create_context(
        create_model_response(
            {
                "score": 4,
                "strengths": ["回答抓住了核心概念"],
                "weaknesses": ["缺少实际案例"],
                "suggestion": ("建议补充实际项目经验"),
                "decision": "next_topic",
                "decision_reason": ("回答已经覆盖当前问题的核心内容"),
                "missing_points": [],
            }
        ),
        create_model_response(
            {
                "content": "请解释 Agent 中工具调用的流程。",
                "topic": "Agent 工具调用",
            }
        ),
    )

    result = asyncio.run(
        interview_graph.ainvoke(
            {
                "session": session,
                "answer": "异步编程适合处理 IO 密集型任务。",
            },
            context=context,
            config=create_graph_config(session),
        )
    )

    updated_session = result["session"]

    assert len(updated_session.turns) == 1
    assert updated_session.turns[0].evaluation.score == 4
    assert updated_session.status == InterviewStatus.IN_PROGRESS
    assert updated_session.current_question is not None
    assert updated_session.current_question.content == "请解释 Agent 中工具调用的流程。"
    assert updated_session.plan is not None

    updated_competency = updated_session.plan.competencies[0]

    assert updated_competency.completed_questions == 1
    assert updated_competency.average_score == 4
    assert updated_competency.confidence == 0.5
    assert updated_session.current_question.competency_id == competency.competency_id

    turn = updated_session.turns[0]

    assert turn.evaluation.decision == EvaluationDecision.NEXT_TOPIC

    assert turn.routing_decision == EvaluationDecision.NEXT_TOPIC

    assert turn.routing_reason


def test_low_score_generates_targeted_follow_up() -> None:
    session = create_session(
        InterviewStatus.IN_PROGRESS,
        question_count=2,
    )

    competency = InterviewCompetency(
        name="Agent 状态持久化",
        description=("考察 LangGraph checkpoint 与恢复机制"),
        focus_points=[
            "checkpoint",
            "故障恢复",
        ],
        priority=5,
        target_questions=2,
    )

    session.plan = InterviewPlan(
        strategy="优先考察状态持久化",
        competencies=[competency],
        current_competency_id=(competency.competency_id),
    )

    assert session.current_question is not None

    session.current_question.competency_id = competency.competency_id

    context = create_context(
        create_model_response(
            {
                "score": 2,
                "strengths": ["知道 checkpoint 可以保存状态"],
                "weaknesses": ["没有说明故障恢复机制"],
                "suggestion": ("补充 checkpoint 如何恢复工作流"),
                "decision": "follow_up",
                "decision_reason": ("回答缺少故障恢复细节"),
                "missing_points": [
                    "checkpoint 故障恢复",
                ],
            }
        ),
        create_model_response(
            {
                "content": (
                    "如果工作流执行中断，LangGraph 如何利用 checkpoint 恢复执行？"
                ),
                "topic": ("LangGraph checkpoint 恢复"),
            }
        ),
    )

    result = asyncio.run(
        interview_graph.ainvoke(
            {
                "session": session,
                "answer": ("checkpoint 可以保存图的状态。"),
            },
            context=context,
            config=create_graph_config(session),
        )
    )

    updated_session = result["session"]

    assert updated_session.status == InterviewStatus.IN_PROGRESS

    assert len(updated_session.turns) == 1

    completed_turn = updated_session.turns[0]

    assert completed_turn.evaluation.decision == EvaluationDecision.FOLLOW_UP

    assert completed_turn.routing_decision == EvaluationDecision.FOLLOW_UP

    assert completed_turn.routing_reason

    assert updated_session.current_question is not None

    assert updated_session.current_question.competency_id == competency.competency_id

    model_calls = context.client.chat.completions.create.await_args_list

    assert len(model_calls) == 2

    question_request = model_calls[1].kwargs

    question_user_content = json.loads(question_request["messages"][1]["content"])

    follow_up_context = question_user_content["follow_up_context"]

    assert follow_up_context is not None

    assert follow_up_context["previous_answer"] == "checkpoint 可以保存图的状态。"

    assert follow_up_context["missing_points"] == [
        "checkpoint 故障恢复",
    ]

    assert question_user_content["current_competency"]["name"] == "Agent 状态持久化"


def test_final_answer_completes_interview() -> None:
    session = create_session(
        InterviewStatus.IN_PROGRESS,
        question_count=1,
    )
    context = create_context(
        create_model_response(
            {
                "score": 4,
                "strengths": ["回答抓住了核心概念"],
                "weaknesses": ["缺少实际案例"],
                "suggestion": ("建议补充实际项目经验"),
                "decision": "next_topic",
                "decision_reason": ("回答已经覆盖当前问题的核心内容"),
                "missing_points": [],
            }
        )
    )

    result = asyncio.run(
        interview_graph.ainvoke(
            {
                "session": session,
                "answer": "异步编程适合处理 IO 密集型任务。",
            },
            context=context,
            config=create_graph_config(session),
        )
    )

    updated_session = result["session"]

    assert len(updated_session.turns) == 1
    assert updated_session.status == InterviewStatus.COMPLETED
    assert updated_session.current_question is None

    turn = updated_session.turns[0]

    assert turn.evaluation.decision == EvaluationDecision.NEXT_TOPIC

    assert turn.routing_decision == EvaluationDecision.COMPLETE


def test_completed_session_remains_completed() -> None:
    session = create_session(InterviewStatus.COMPLETED)
    context = create_context()

    result = asyncio.run(
        interview_graph.ainvoke(
            {
                "session": session,
            },
            context=context,
            config=create_graph_config(session),
        )
    )

    assert result["next_action"] == "complete"
    assert result["session"] == session


def test_graph_saves_checkpoint() -> None:
    session = create_session(InterviewStatus.CREATED)

    context = create_context(
        create_plan_response(session.question_count),
        create_model_response(
            {
                "content": "请介绍一下你自己。",
                "topic": "自我介绍",
            }
        ),
    )

    config = create_graph_config(session)

    result = asyncio.run(
        interview_graph.ainvoke(
            {"session": session},
            config=config,
            context=context,
        )
    )

    snapshot = interview_graph.get_state(config)

    assert snapshot.values["session"] == result["session"]
    assert snapshot.next == ()


def create_plan_response(
    question_count: int,
) -> MagicMock:
    return create_model_response(
        {
            "strategy": ("优先考察 Agent 核心能力"),
            "competencies": [
                {
                    "name": "Agent 工作流设计",
                    "description": ("考察有状态工作流设计能力"),
                    "focus_points": [
                        "状态建模",
                        "条件路由",
                    ],
                    "priority": 5,
                    "target_questions": (question_count),
                }
            ],
        }
    )
