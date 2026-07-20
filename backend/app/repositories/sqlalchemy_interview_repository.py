from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.interview import InterviewSessionModel
from app.schemas.interview import InterviewSession


class SQLAlchemyInterviewRepository:
    def __init__(
        self,
        database_session: AsyncSession,
    ) -> None:
        self._database_session = database_session

    async def save(
        self,
        session: InterviewSession,
    ) -> InterviewSession:
        record = await self._database_session.get(
            InterviewSessionModel,
            session.session_id,
        )

        current_question = (
            session.current_question.model_dump(mode="json")
            if session.current_question is not None
            else None
        )

        turns = [turn.model_dump(mode="json") for turn in session.turns]
        plan = (
            session.plan.model_dump(mode="json") if session.plan is not None else None
        )

        if record is None:
            record = InterviewSessionModel(
                session_id=session.session_id,
                target_position=session.target_position,
                difficulty=session.difficulty.value,
                question_count=session.question_count,
                status=session.status.value,
                current_question=current_question,
                turns=turns,
                created_at=session.created_at,
                plan=plan,
            )

            self._database_session.add(record)
        else:
            record.target_position = session.target_position
            record.difficulty = session.difficulty.value
            record.question_count = session.question_count
            record.status = session.status.value
            record.current_question = current_question
            record.turns = turns
            record.plan = plan

        try:
            await self._database_session.commit()
        except Exception:
            await self._database_session.rollback()
            raise

        await self._database_session.refresh(record)

        return self._to_domain(record)

    async def get(
        self,
        session_id: UUID,
    ) -> InterviewSession | None:
        record = await self._database_session.get(
            InterviewSessionModel,
            session_id,
        )

        if record is None:
            return None

        return self._to_domain(record)

    async def list_recent(
        self,
        limit: int = 20,
        offset: int = 0,
    ) -> list[InterviewSession]:
        statement = (
            select(InterviewSessionModel)
            .order_by(InterviewSessionModel.created_at.desc())
            .offset(offset)
            .limit(limit)
        )

        result = await self._database_session.execute(statement)

        records = result.scalars().all()

        return [self._to_domain(record) for record in records]

    @staticmethod
    def _to_domain(
        record: InterviewSessionModel,
    ) -> InterviewSession:
        return InterviewSession.model_validate(
            {
                "session_id": record.session_id,
                "target_position": record.target_position,
                "difficulty": record.difficulty,
                "question_count": record.question_count,
                "status": record.status,
                "current_question": record.current_question,
                "turns": record.turns,
                "plan": record.plan,
                "created_at": record.created_at,
            }
        )
