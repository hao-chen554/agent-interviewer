import asyncio
import json
from unittest.mock import AsyncMock, MagicMock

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
        create_model_response(
            {
                "content": "请解释 Python 中的异步编程模型。",
                "topic": "Python 异步编程",
            }
        )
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
    context = create_context(
        create_model_response(
            {
                "score": 4,
                "strengths": ["回答抓住了核心概念"],
                "weaknesses": ["缺少实际案例"],
                "suggestion": "建议补充实际项目经验",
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
                "suggestion": "建议补充实际项目经验",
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
        create_model_response(
            {
                "content": "请介绍一下你自己。",
                "topic": "自我介绍",
            }
        )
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
