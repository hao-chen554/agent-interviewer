import asyncio
import os

import pytest
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import (
    async_sessionmaker,
    create_async_engine,
)

from app.db.base import Base
from app.models.interview import InterviewSessionModel
from app.repositories.sqlalchemy_interview_repository import (
    SQLAlchemyInterviewRepository,
)
from app.schemas.evaluation import EvaluationResponse
from app.schemas.interview import (
    InterviewDifficulty,
    InterviewQuestion,
    InterviewSession,
    InterviewStatus,
    InterviewTurn,
)

TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL",
    (
        "postgresql+asyncpg://postgres:postgres"
        "@localhost:5433/agent_interviewer_test"
    ),
)

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        os.getenv("RUN_INTEGRATION_TESTS") != "1",
        reason="integration tests are disabled",
    ),
]


def create_completed_interview() -> InterviewSession:
    question = InterviewQuestion(
        content="请解释 Agent 中的工具调用流程。",
        topic="Agent 工具调用",
    )

    turn = InterviewTurn(
        question=question,
        answer="模型决定调用工具，系统执行工具，再把结果返回给模型。",
        evaluation=EvaluationResponse(
            score=4,
            strengths=["回答覆盖了主要流程"],
            weaknesses=["缺少异常处理的说明"],
            suggestion="可以补充工具调用失败后的重试策略",
        ),
    )

    return InterviewSession(
        target_position="Python Agent 开发实习生",
        difficulty=InterviewDifficulty.MEDIUM,
        question_count=1,
        status=InterviewStatus.COMPLETED,
        current_question=None,
        turns=[turn],
    )


def test_repository_round_trip_with_postgresql() -> None:
    async def run_test() -> None:
        engine = create_async_engine(TEST_DATABASE_URL)
        session_factory = async_sessionmaker(
            bind=engine,
            expire_on_commit=False,
        )
        interview = create_completed_interview()

        try:
            async with engine.begin() as connection:
                await connection.run_sync(
                    Base.metadata.create_all,
                )

            async with session_factory() as database_session:
                repository = SQLAlchemyInterviewRepository(
                    database_session,
                )

                saved_interview = await repository.save(
                    interview,
                )

            async with session_factory() as database_session:
                repository = SQLAlchemyInterviewRepository(
                    database_session,
                )

                loaded_interview = await repository.get(
                    interview.session_id,
                )

            assert saved_interview == interview
            assert loaded_interview == interview
            assert loaded_interview is not None
            assert len(loaded_interview.turns) == 1
            assert loaded_interview.turns[0].evaluation.score == 4
            assert (
                loaded_interview.turns[0].question.question_id
                == interview.turns[0].question.question_id
            )
        finally:
            async with session_factory() as database_session:
                await database_session.execute(
                    delete(InterviewSessionModel).where(
                        InterviewSessionModel.session_id
                        == interview.session_id
                    )
                )
                await database_session.commit()

            await engine.dispose()

    asyncio.run(run_test())