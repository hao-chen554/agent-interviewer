from typing import Any

from langgraph.types import StateSnapshot

from app.schemas.interview import InterviewSession
from app.schemas.workflow import WorkflowCheckpointResponse


def _read_interview_session(
    values: Any,
) -> InterviewSession | None:
    if not isinstance(values, dict):
        return None

    session_value = values.get("session")

    if isinstance(session_value, InterviewSession):
        return session_value

    if isinstance(session_value, dict):
        try:
            return InterviewSession.model_validate(
                session_value,
            )
        except ValueError:
            return None

    return None


def create_checkpoint_response(
    snapshot: StateSnapshot,
) -> WorkflowCheckpointResponse | None:
    configurable = snapshot.config.get(
        "configurable",
        {},
    )
    checkpoint_id = configurable.get("checkpoint_id")

    if not isinstance(checkpoint_id, str):
        return None

    metadata = snapshot.metadata or {}
    source = metadata.get("source")
    step = metadata.get("step")

    interview_session = _read_interview_session(
        snapshot.values,
    )

    return WorkflowCheckpointResponse(
        checkpoint_id=checkpoint_id,
        created_at=snapshot.created_at,
        source=source if isinstance(source, str) else None,
        step=step if isinstance(step, int) else None,
        next_nodes=list(snapshot.next),
        interview_status=(
            interview_session.status
            if interview_session is not None
            else None
        ),
        completed_questions=(
            len(interview_session.turns)
            if interview_session is not None
            else 0
        ),
    )