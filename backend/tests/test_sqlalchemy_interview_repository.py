import asyncio
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4
from app.schemas.planning import (
    InterviewCompetency,
    InterviewPlan,
)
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
    database_session.execute = AsyncMock()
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
        competency = InterviewCompetency(
            name="Agent 工作流设计",
            description="考察有状态工作流设计能力",
            focus_points=[
                "状态建模",
                "条件路由",
            ],
            priority=5,
            target_questions=2,
        )

        session.plan = InterviewPlan(
            strategy="优先考察 Agent 核心能力",
            competencies=[competency],
            current_competency_id=(competency.competency_id),
        )

        saved_session = await repository.save(session)

        database_session.add.assert_called_once()
        database_session.commit.assert_awaited_once()
        database_session.refresh.assert_awaited_once()

        record = database_session.add.call_args.args[0]
        assert record.plan is not None
        assert record.plan["strategy"] == ("优先考察 Agent 核心能力")
        assert len(record.plan["competencies"]) == 1
        assert record.plan["competencies"][0]["name"] == "Agent 工作流设计"
        assert saved_session.plan == session.plan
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


def test_list_recent_interview_sessions() -> None:
    async def run_test() -> None:
        database_session = create_database_session_mock()

        first_session = create_test_session()
        second_session = create_test_session()

        first_record = InterviewSessionModel(
            session_id=first_session.session_id,
            target_position=first_session.target_position,
            difficulty=first_session.difficulty.value,
            question_count=first_session.question_count,
            status=first_session.status.value,
            current_question=None,
            turns=[],
            created_at=first_session.created_at,
        )

        second_record = InterviewSessionModel(
            session_id=second_session.session_id,
            target_position=second_session.target_position,
            difficulty=second_session.difficulty.value,
            question_count=second_session.question_count,
            status=second_session.status.value,
            current_question=None,
            turns=[],
            created_at=second_session.created_at,
        )

        result = MagicMock()
        result.scalars.return_value.all.return_value = [
            second_record,
            first_record,
        ]

        database_session.execute.return_value = result

        repository = SQLAlchemyInterviewRepository(
            database_session,
        )

        sessions = await repository.list_recent(limit=2)

        database_session.execute.assert_awaited_once()

        assert len(sessions) == 2
        assert sessions[0].session_id == second_session.session_id
        assert sessions[1].session_id == first_session.session_id

    asyncio.run(run_test())
