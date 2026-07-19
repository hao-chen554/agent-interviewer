from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends
from openai import AsyncOpenAI
from sqlalchemy.ext.asyncio import AsyncSession

from app.clients.llm import create_llm_client
from app.core.config import get_settings
from app.db.session import get_database_session
from app.repositories.interview_repository import InterviewRepository
from app.repositories.sqlalchemy_interview_repository import (
    SQLAlchemyInterviewRepository,
)


async def get_llm_client() -> AsyncIterator[AsyncOpenAI]:
    settings = get_settings()
    client = create_llm_client(settings)

    try:
        yield client
    finally:
        await client.close()


def get_interview_repository(
    database_session: Annotated[
        AsyncSession,
        Depends(get_database_session),
    ],
) -> InterviewRepository:
    return SQLAlchemyInterviewRepository(database_session)