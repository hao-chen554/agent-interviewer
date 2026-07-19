from datetime import UTC, datetime
from uuid import uuid4

from langgraph.types import StateSnapshot

from app.schemas.interview import (
    InterviewDifficulty,
    InterviewSession,
    InterviewStatus,
)
from app.services.workflow_state_service import (
    create_checkpoint_response,
)


def test_create_checkpoint_response() -> None:
    session = InterviewSession(
        target_position="Python Agent 开发实习生",
        difficulty=InterviewDifficulty.MEDIUM,
        question_count=5,
        status=InterviewStatus.IN_PROGRESS,
    )

    checkpoint_id = str(uuid4())
    created_at = datetime.now(UTC).isoformat()

    snapshot = StateSnapshot(
        values={
            "session": session,
        },
        next=("evaluate_answer",),
        config={
            "configurable": {
                "thread_id": str(session.session_id),
                "checkpoint_id": checkpoint_id,
            }
        },
        metadata={
            "source": "loop",
            "step": 2,
        },
        created_at=created_at,
        parent_config=None,
        tasks=(),
        interrupts=(),
    )

    response = create_checkpoint_response(snapshot)

    assert response is not None
    assert response.checkpoint_id == checkpoint_id
    assert response.source == "loop"
    assert response.step == 2
    assert response.next_nodes == ["evaluate_answer"]
    assert (
        response.interview_status
        == InterviewStatus.IN_PROGRESS
    )
    assert response.completed_questions == 0


def test_checkpoint_without_id_returns_none() -> None:
    snapshot = StateSnapshot(
        values={},
        next=(),
        config={
            "configurable": {
                "thread_id": str(uuid4()),
            }
        },
        metadata=None,
        created_at=None,
        parent_config=None,
        tasks=(),
        interrupts=(),
    )

    assert create_checkpoint_response(snapshot) is None