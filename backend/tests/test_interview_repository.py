import asyncio
from datetime import timedelta
from uuid import uuid4

from app.repositories.interview_repository import (
    InMemoryInterviewRepository,
)
from app.schemas.interview import (
    InterviewDifficulty,
    InterviewSession,
    InterviewStatus,
)


def create_test_session() -> InterviewSession:
    return InterviewSession(
        target_position="Python Agent 开发实习生",
        difficulty=InterviewDifficulty.MEDIUM,
        question_count=5,
    )


def test_save_and_get_interview_session() -> None:
    async def run_test() -> None:
        repository = InMemoryInterviewRepository()
        session = create_test_session()

        saved_session = await repository.save(session)
        loaded_session = await repository.get(session.session_id)

        assert loaded_session is not None
        assert loaded_session == saved_session
        assert loaded_session is not session

    asyncio.run(run_test())


def test_get_missing_session_returns_none() -> None:
    async def run_test() -> None:
        repository = InMemoryInterviewRepository()

        loaded_session = await repository.get(uuid4())

        assert loaded_session is None

    asyncio.run(run_test())


def test_loaded_session_changes_are_not_saved_automatically() -> None:
    async def run_test() -> None:
        repository = InMemoryInterviewRepository()
        session = create_test_session()

        await repository.save(session)

        loaded_session = await repository.get(session.session_id)

        assert loaded_session is not None

        loaded_session.status = InterviewStatus.COMPLETED

        loaded_again = await repository.get(session.session_id)

        assert loaded_again is not None
        assert loaded_again.status == InterviewStatus.CREATED

    asyncio.run(run_test())


def test_list_recent_interview_sessions() -> None:
    async def run_test() -> None:
        repository = InMemoryInterviewRepository()

        first_session = create_test_session()
        second_session = create_test_session()

        second_session.created_at = first_session.created_at + timedelta(seconds=1)

        await repository.save(first_session)
        await repository.save(second_session)

        sessions = await repository.list_recent(limit=1)

        assert len(sessions) == 1
        assert sessions[0].session_id == second_session.session_id

    asyncio.run(run_test())


def test_list_recent_supports_offset() -> None:
    async def run_test() -> None:
        repository = InMemoryInterviewRepository()

        first_session = create_test_session()
        second_session = create_test_session()
        third_session = create_test_session()

        second_session.created_at = first_session.created_at + timedelta(seconds=1)

        third_session.created_at = first_session.created_at + timedelta(seconds=2)

        await repository.save(first_session)
        await repository.save(second_session)
        await repository.save(third_session)

        sessions = await repository.list_recent(
            limit=1,
            offset=1,
        )

        assert len(sessions) == 1
        assert sessions[0].session_id == second_session.session_id

    asyncio.run(run_test())
