import asyncio
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.interview import InterviewSessionModel
from app.repositories.sqlalchemy_interview_repository import (
    SQLAlchemyInterviewRepository,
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


def create_database_session_mock() -> MagicMock:
    database_session = MagicMock(spec=AsyncSession)
    database_session.get = AsyncMock()
    database_session.commit = AsyncMock()
    database_session.rollback = AsyncMock()
    database_session.refresh = AsyncMock()

    return database_session


def test_save_new_interview_session() -> None:
    async def run_test() -> None:
        database_session = create_database_session_mock()
        database_session.get.return_value = None

        repository = SQLAlchemyInterviewRepository(
            database_session,
        )
        session = create_test_session()

        saved_session = await repository.save(session)

        database_session.add.assert_called_once()
        database_session.commit.assert_awaited_once()
        database_session.refresh.assert_awaited_once()

        record = database_session.add.call_args.args[0]

        assert isinstance(record, InterviewSessionModel)
        assert record.session_id == session.session_id
        assert record.status == InterviewStatus.CREATED.value
        assert record.current_question is None
        assert record.turns == []
        assert saved_session == session

    asyncio.run(run_test())


def test_get_existing_interview_session() -> None:
    async def run_test() -> None:
        database_session = create_database_session_mock()
        session = create_test_session()

        database_session.get.return_value = InterviewSessionModel(
            session_id=session.session_id,
            target_position=session.target_position,
            difficulty=session.difficulty.value,
            question_count=session.question_count,
            status=session.status.value,
            current_question=None,
            turns=[],
            created_at=session.created_at,
        )

        repository = SQLAlchemyInterviewRepository(
            database_session,
        )

        loaded_session = await repository.get(
            session.session_id,
        )

        assert loaded_session == session

    asyncio.run(run_test())


def test_get_missing_interview_session_returns_none() -> None:
    async def run_test() -> None:
        database_session = create_database_session_mock()
        database_session.get.return_value = None

        repository = SQLAlchemyInterviewRepository(
            database_session,
        )

        loaded_session = await repository.get(uuid4())

        assert loaded_session is None

    asyncio.run(run_test())