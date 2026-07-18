from collections.abc import AsyncIterator
from openai import AsyncOpenAI

from app.clients.llm import create_llm_client
from app.core.config import get_settings
from app.repositories.interview_repository import InMemoryInterviewRepository

_interview_repository = InMemoryInterviewRepository()


async def get_llm_client() -> AsyncIterator[AsyncOpenAI]:
    settings = get_settings()
    client = create_llm_client(settings)

    try:
        yield client
    finally:
        await client.close()


def get_interview_repository() -> InMemoryInterviewRepository:
    return _interview_repository
