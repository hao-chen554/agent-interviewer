import asyncio
import logging
from collections.abc import AsyncIterator
from typing import Any

from fastapi import Request
from langgraph.graph.state import CompiledStateGraph
from sse_starlette import JSONServerSentEvent

from app.core.exceptions import (
    ModelResponseError,
    ModelServiceError,
)
from app.repositories.interview_repository import (
    InterviewRepository,
)
from app.schemas.interview import InterviewSession
from app.workflows.interview_graph import (
    InterviewGraphContext,
)

logger = logging.getLogger(__name__)


def _read_updated_session(
    node_update: Any,
) -> InterviewSession | None:
    if not isinstance(node_update, dict):
        return None

    session_value = node_update.get("session")

    if isinstance(session_value, InterviewSession):
        return session_value

    if isinstance(session_value, dict):
        try:
            return InterviewSession.model_validate(
                session_value,
            )
        except ValueError:
            return None

    return None


async def stream_interview_answer(
    request: Request,
    graph: CompiledStateGraph,
    repository: InterviewRepository,
    session: InterviewSession,
    answer: str,
    context: InterviewGraphContext,
) -> AsyncIterator[JSONServerSentEvent]:
    graph_config = {
        "configurable": {
            "thread_id": str(session.session_id),
        }
    }

    latest_session = session
    event_id = 1

    yield JSONServerSentEvent(
        event="workflow_started",
        id=str(event_id),
        data={
            "session_id": str(session.session_id),
            "message": "开始处理候选人回答",
        },
    )

    try:
        async for part in graph.astream(
            {
                "session": session,
                "answer": answer,
            },
            config=graph_config,
            context=context,
            stream_mode="updates",
            version="v2",
        ):
            if part["type"] != "updates":
                continue

            updates = part["data"]

            if not isinstance(updates, dict):
                continue

            for node_name, node_update in updates.items():
                updated_session = _read_updated_session(
                    node_update,
                )

                if updated_session is not None:
                    latest_session = updated_session

                    # 每完成一个会话状态更新就保存，降低断线丢失风险。
                    await repository.save(latest_session)

                if await request.is_disconnected():
                    return

                next_action = None

                if isinstance(node_update, dict):
                    possible_next_action = node_update.get(
                        "next_action"
                    )

                    if isinstance(possible_next_action, str):
                        next_action = possible_next_action

                event_id += 1

                yield JSONServerSentEvent(
                    event="node_completed",
                    id=str(event_id),
                    data={
                        "node": node_name,
                        "next_action": next_action,
                        "interview_status": (
                            latest_session.status.value
                        ),
                        "completed_questions": len(
                            latest_session.turns
                        ),
                    },
                )

        event_id += 1

        yield JSONServerSentEvent(
            event="workflow_completed",
            id=str(event_id),
            data={
                "session": latest_session.model_dump(
                    mode="json",
                )
            },
        )
    except asyncio.CancelledError:
        # 客户端断线或者服务关闭时，让取消信号继续传播。
        raise
    except (ModelServiceError, ModelResponseError) as exc:
        event_id += 1

        yield JSONServerSentEvent(
            event="workflow_error",
            id=str(event_id),
            data={
                "detail": str(exc),
            },
        )
    except Exception:
        logger.exception(
            "Unexpected error while streaming interview workflow"
        )

        event_id += 1

        yield JSONServerSentEvent(
            event="workflow_error",
            id=str(event_id),
            data={
                "detail": "工作流执行失败",
            },
        )