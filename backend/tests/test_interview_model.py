from app.models.interview import InterviewSessionModel
from sqlalchemy.dialects.postgresql import JSONB


def test_interview_session_model_table_definition() -> None:
    table = InterviewSessionModel.__table__

    assert table.name == "interview_sessions"

    assert set(table.columns.keys()) == {
        "session_id",
        "target_position",
        "difficulty",
        "question_count",
        "status",
        "current_question",
        "turns",
        "created_at",
        "updated_at",
        "plan",
    }

    assert table.c.session_id.primary_key is True
    assert table.c.target_position.nullable is False
    assert table.c.question_count.nullable is False
    assert table.c.status.nullable is False
    assert table.c.current_question.nullable is True
    assert table.c.turns.nullable is False
    assert isinstance(table.c.current_question.type, JSONB)
    assert isinstance(table.c.turns.type, JSONB)
    assert table.c.plan.nullable is True
    assert isinstance(table.c.plan.type, JSONB)
