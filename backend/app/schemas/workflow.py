from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.schemas.interview import InterviewStatus


class WorkflowCheckpointResponse(BaseModel):
    checkpoint_id: str
    created_at: datetime | None = None
    source: str | None = None
    step: int | None = None
    next_nodes: list[str] = Field(default_factory=list)
    interview_status: InterviewStatus | None = None
    completed_questions: int = 0


class InterviewWorkflowStateResponse(BaseModel):
    session_id: UUID
    latest: WorkflowCheckpointResponse | None = None
    history: list[WorkflowCheckpointResponse] = Field(
        default_factory=list,
    )
