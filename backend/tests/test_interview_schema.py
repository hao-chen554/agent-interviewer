from datetime import datetime
from uuid import UUID

import pytest
from pydantic import ValidationError

from app.schemas.interview import (
    InterviewCreateRequest,
    InterviewDifficulty,
    InterviewSession,
    InterviewStatus,
)


def test_create_request_uses_default_values() -> None:
    request = InterviewCreateRequest(target_position="Python Agent 开发实习生")

    assert request.difficulty == InterviewDifficulty.MEDIUM
    assert request.question_count == 5


def test_create_request_rejects_invalid_question_count() -> None:
    with pytest.raises(ValidationError):
        InterviewCreateRequest(
            target_position="Python Agent 开发实习生",
            question_count=0,
        )


def test_new_interview_session_has_initial_state() -> None:
    session = InterviewSession(
        target_position="Python Agent 开发实习生",
        difficulty=InterviewDifficulty.MEDIUM,
        question_count=5,
    )

    assert isinstance(session.session_id, UUID)
    assert isinstance(session.created_at, datetime)
    assert session.status == InterviewStatus.CREATED
    assert session.current_question is None
    assert session.turns == []
