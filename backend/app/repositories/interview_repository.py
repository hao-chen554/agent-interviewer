import asyncio
from uuid import UUID

from app.schemas.interview import InterviewSession
from typing import Protocol

class InterviewRepository(Protocol):
    async def save(
        self,
        session: InterviewSession,
    ) -> InterviewSession:
        ...

    async def get(
        self,
        session_id: UUID,
    ) -> InterviewSession | None:
        ...

class InMemoryInterviewRepository:
    def __init__(self) -> None:
        self._sessions: dict[UUID, InterviewSession] = {}
        self._lock = asyncio.Lock()

    async def save(
        self,
        session: InterviewSession,
    ) -> InterviewSession:
        async with self._lock:
            stored_session = session.model_copy(deep=True)
            self._sessions[session.session_id] = stored_session

        return stored_session.model_copy(deep=True)

    async def get(
        self,
        session_id: UUID,
    ) -> InterviewSession | None:
        async with self._lock:
            session = self._sessions.get(session_id)

        if session is None:
            return None

        return session.model_copy(deep=True)
