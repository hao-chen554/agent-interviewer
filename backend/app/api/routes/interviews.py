from typing import Annotated

from fastapi import APIRouter, Depends, status, HTTPException
from uuid import UUID
from openai import AsyncOpenAI
from app.api.dependencies import get_interview_repository, get_llm_client
from app.core.config import Settings, get_settings
from app.services.question_service import generate_interview_question
from app.repositories.interview_repository import (
    InMemoryInterviewRepository,
)
from app.schemas.evaluation import EvaluationRequest
from app.services.evaluation_service import evaluate_answer_with_llm
from app.schemas.interview import (
    InterviewAnswerRequest,
    InterviewCreateRequest,
    InterviewSession,
    InterviewStatus,
    InterviewTurn,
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


# 提交答案接口
@router.post(
    "/{session_id}/answers",
    response_model=InterviewSession,
)
async def submit_interview_answer(
    session_id: UUID,
    request: InterviewAnswerRequest,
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

    current_question = session.current_question

    evaluation = await evaluate_answer_with_llm(
        request=EvaluationRequest(
            question=current_question.content,
            answer=request.answer,
        ),
        client=client,
        settings=settings,
    )

    turn = InterviewTurn(
        question=current_question,
        answer=request.answer,
        evaluation=evaluation,
    )
    session.turns.append(turn)

    if len(session.turns) >= session.question_count:
        session.status = InterviewStatus.COMPLETED
        session.current_question = None
    else:
        session.current_question = await generate_interview_question(
            session=session,
            client=client,
            settings=settings,
        )

    return await repository.save(session)


# 生成报告接口
@router.get(
    "/{session_id}/report",
    response_model=InterviewReport,
)
async def get_interview_report(
    session_id: UUID,
    repository: Annotated[
        InMemoryInterviewRepository,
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
