from typing import Annotated

from fastapi import APIRouter, Depends, status, HTTPException
from uuid import UUID
from openai import AsyncOpenAI
from app.api.dependencies import get_interview_repository, get_llm_client
from app.core.config import Settings, get_settings
from app.schemas.interview import InterviewStatus
from app.services.question_service import generate_interview_question
from app.repositories.interview_repository import (
    InMemoryInterviewRepository,
)
from app.schemas.interview import InterviewCreateRequest, InterviewSession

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
        InMemoryInterviewRepository,
        Depends(get_interview_repository),
    ],
) -> InterviewSession:
    session = InterviewSession(
        target_position=request.target_position,
        difficulty=request.difficulty,
        question_count=request.question_count,
    )

    return await repository.save(session)


# 查询面试接口
@router.get(
    "/{session_id}",
    response_model=InterviewSession,
)
async def get_interview(
    session_id: UUID,
    repository: Annotated[
        InMemoryInterviewRepository,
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
        InMemoryInterviewRepository,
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

    question = await generate_interview_question(
        session=session,
        client=client,
        settings=settings,
    )

    session.current_question = question
    session.status = InterviewStatus.IN_PROGRESS

    return await repository.save(session)
