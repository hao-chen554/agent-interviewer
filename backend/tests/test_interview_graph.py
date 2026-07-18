from app.schemas.interview import (
    InterviewDifficulty,
    InterviewSession,
    InterviewStatus,
)
from app.workflows.interview_graph import interview_graph


def create_session(
    status: InterviewStatus,
) -> InterviewSession:
    return InterviewSession(
        target_position="Python Agent 开发实习生",
        difficulty=InterviewDifficulty.MEDIUM,
        question_count=5,
        status=status,
    )


def test_created_session_routes_to_generate_question() -> None:
    session = create_session(InterviewStatus.CREATED)

    result = interview_graph.invoke(
        {
            "session": session,
        }
    )

    assert result["next_action"] == "generate_question"


def test_in_progress_session_waits_without_answer() -> None:
    session = create_session(InterviewStatus.IN_PROGRESS)

    result = interview_graph.invoke(
        {
            "session": session,
        }
    )

    assert result["next_action"] == "wait_for_answer"


def test_in_progress_session_routes_to_evaluation() -> None:
    session = create_session(InterviewStatus.IN_PROGRESS)

    result = interview_graph.invoke(
        {
            "session": session,
            "answer": "异步编程适合处理 IO 密集型任务。",
        }
    )

    assert result["next_action"] == "evaluate_answer"


def test_completed_session_routes_to_complete() -> None:
    session = create_session(InterviewStatus.COMPLETED)

    result = interview_graph.invoke(
        {
            "session": session,
        }
    )

    assert result["next_action"] == "complete"
