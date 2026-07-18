from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.api.dependencies import get_interview_repository
from app.repositories.interview_repository import (
    InMemoryInterviewRepository,
)
from app.schemas.interview import InterviewCreateRequest, InterviewSession


router = APIRouter(
    prefix="/api/v1/interviews",
    tags=["interviews"],
)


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
