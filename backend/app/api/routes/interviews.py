from typing import Annotated
from uuid import UUID
from fastapi import Request
from sse_starlette import EventSourceResponse

from app.services.interview_stream_service import (
    stream_interview_answer,
)
from openai import AsyncOpenAI
from app.api.dependencies import (
    get_interview_graph,
    get_interview_repository,
    get_llm_client,
)
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    status,
)
from app.schemas.workflow import (
    InterviewWorkflowStateResponse,
)
from app.services.workflow_state_service import (
    create_checkpoint_response,
)
from langgraph.graph.state import CompiledStateGraph
from app.core.config import Settings, get_settings
from app.repositories.interview_repository import (
    InterviewRepository,
)

from app.workflows.interview_graph import (
    InterviewGraphContext,
)

from app.schemas.interview import (
    InterviewAnswerRequest,
    InterviewCreateRequest,
    InterviewSession,
    InterviewStatus,
)
from app.schemas.report import InterviewReport
from app.services.report_service import generate_interview_report

router = APIRouter(
    prefix="/api/v1/interviews",
    tags=["interviews"],
)


# 创建面试接口
@router.post(
    "",
    response_model=InterviewSession,
    status_code=status.HTTP_201_CREATED,
)
async def create_interview(
    request: InterviewCreateRequest,
    repository: Annotated[
        InterviewRepository,
        Depends(get_interview_repository),
    ],
) -> InterviewSession:
    session = InterviewSession(
        target_position=request.target_position,
        difficulty=request.difficulty,
        question_count=request.question_count,
    )

    return await repository.save(session)


@router.get(
    "",
    response_model=list[InterviewSession],
)
async def list_interviews(
    repository: Annotated[
        InterviewRepository,
        Depends(get_interview_repository),
    ],
    limit: Annotated[
        int,
        Query(ge=1, le=100),
    ] = 20,
    offset: Annotated[
        int,
        Query(ge=0),
    ] = 0,
) -> list[InterviewSession]:
    return await repository.list_recent(
        limit=limit,
        offset=offset,
    )


# 查询面试接口
@router.get(
    "/{session_id}",
    response_model=InterviewSession,
)
async def get_interview(
    session_id: UUID,
    repository: Annotated[
        InterviewRepository,
        Depends(get_interview_repository),
    ],
) -> InterviewSession:
    session = await repository.get(session_id)

    if session is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="面试会话不存在",
        )

    return session


# 开始面试接口
@router.post(
    "/{session_id}/start",
    response_model=InterviewSession,
)
async def start_interview(
    session_id: UUID,
    repository: Annotated[
        InterviewRepository,
        Depends(get_interview_repository),
    ],
    client: Annotated[
        AsyncOpenAI,
        Depends(get_llm_client),
    ],
    settings: Annotated[
        Settings,
        Depends(get_settings),
    ],
    graph: Annotated[
        CompiledStateGraph,
        Depends(get_interview_graph),
    ],
) -> InterviewSession:
    session = await repository.get(session_id)

    if session is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="面试会话不存在",
        )

    if session.status != InterviewStatus.CREATED:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="面试已经开始或完成",
        )

    graph_config = {
        "configurable": {
            "thread_id": str(session.session_id),
        }
    }

    graph_result = await graph.ainvoke(
        {"session": session},
        config=graph_config,
        context=InterviewGraphContext(
            client=client,
            settings=settings,
        ),
    )

    updated_session = graph_result["session"]

    return await repository.save(updated_session)


# 提交答案接口
@router.post(
    "/{session_id}/answers",
    response_model=InterviewSession,
)
async def submit_interview_answer(
    session_id: UUID,
    request: InterviewAnswerRequest,
    repository: Annotated[
        InterviewRepository,
        Depends(get_interview_repository),
    ],
    client: Annotated[
        AsyncOpenAI,
        Depends(get_llm_client),
    ],
    settings: Annotated[
        Settings,
        Depends(get_settings),
    ],
    graph: Annotated[
        CompiledStateGraph,
        Depends(get_interview_graph),
    ],
) -> InterviewSession:
    session = await repository.get(session_id)

    if session is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="面试会话不存在",
        )

    if session.status != InterviewStatus.IN_PROGRESS:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="面试尚未开始或已经完成",
        )

    if session.current_question is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="当前没有可回答的问题",
        )

    graph_config = {
        "configurable": {
            "thread_id": str(session.session_id),
        }
    }

    graph_result = await graph.ainvoke(
        {
            "session": session,
            "answer": request.answer,
        },
        config=graph_config,
        context=InterviewGraphContext(
            client=client,
            settings=settings,
        ),
    )

    updated_session = graph_result["session"]

    return await repository.save(updated_session)


@router.post(
    "/{session_id}/answers/stream",
    response_class=EventSourceResponse,
)
async def stream_answer(
    session_id: UUID,
    request: InterviewAnswerRequest,
    http_request: Request,
    repository: Annotated[
        InterviewRepository,
        Depends(get_interview_repository),
    ],
    client: Annotated[
        AsyncOpenAI,
        Depends(get_llm_client),
    ],
    settings: Annotated[
        Settings,
        Depends(get_settings),
    ],
    graph: Annotated[
        CompiledStateGraph,
        Depends(get_interview_graph),
    ],
) -> EventSourceResponse:
    session = await repository.get(session_id)

    if session is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="面试会话不存在",
        )

    if session.status != InterviewStatus.IN_PROGRESS:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="面试尚未开始或已经完成",
        )

    if session.current_question is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="当前没有可回答的问题",
        )

    event_stream = stream_interview_answer(
        request=http_request,
        graph=graph,
        repository=repository,
        session=session,
        answer=request.answer,
        context=InterviewGraphContext(
            client=client,
            settings=settings,
        ),
    )

    return EventSourceResponse(
        event_stream,
        ping=15,
        send_timeout=30,
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


# 生成报告接口
@router.get(
    "/{session_id}/report",
    response_model=InterviewReport,
)
async def get_interview_report(
    session_id: UUID,
    repository: Annotated[
        InterviewRepository,
        Depends(get_interview_repository),
    ],
) -> InterviewReport:
    session = await repository.get(session_id)

    if session is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="面试会话不存在",
        )

    if session.status != InterviewStatus.COMPLETED:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="面试尚未完成",
        )

    return generate_interview_report(session)


@router.get(
    "/{session_id}/workflow-state",
    response_model=InterviewWorkflowStateResponse,
)
async def get_interview_workflow_state(
    session_id: UUID,
    repository: Annotated[
        InterviewRepository,
        Depends(get_interview_repository),
    ],
    graph: Annotated[
        CompiledStateGraph,
        Depends(get_interview_graph),
    ],
    history_limit: Annotated[
        int,
        Query(ge=1, le=100),
    ] = 20,
) -> InterviewWorkflowStateResponse:
    session = await repository.get(session_id)

    if session is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="面试会话不存在",
        )

    graph_config = {
        "configurable": {
            "thread_id": str(session_id),
        }
    }

    history = []

    async for snapshot in graph.aget_state_history(
        graph_config,
        limit=history_limit,
    ):
        checkpoint = create_checkpoint_response(
            snapshot,
        )

        if checkpoint is not None:
            history.append(checkpoint)

    latest = history[0] if history else None

    return InterviewWorkflowStateResponse(
        session_id=session_id,
        latest=latest,
        history=history,
    )
