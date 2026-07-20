from collections.abc import Iterable

from app.schemas.interview import InterviewSession
from app.schemas.report import InterviewReport, InterviewTurnReport


def unique_items(items: Iterable[str]) -> list[str]:
    return list(dict.fromkeys(items))


def generate_interview_report(
    session: InterviewSession,
) -> InterviewReport:
    if not session.turns:
        raise ValueError("无法为没有回答记录的面试生成报告")

    turn_reports = [
        InterviewTurnReport(
            question_id=(turn.question.question_id),
            competency_id=(turn.question.competency_id),
            question=turn.question.content,
            topic=turn.question.topic,
            answer=turn.answer,
            score=turn.evaluation.score,
            strengths=(turn.evaluation.strengths),
            weaknesses=(turn.evaluation.weaknesses),
            suggestion=(turn.evaluation.suggestion),
            model_decision=(turn.evaluation.decision),
            model_decision_reason=(turn.evaluation.decision_reason),
            routing_decision=(turn.routing_decision),
            routing_reason=(turn.routing_reason),
            missing_points=(turn.evaluation.missing_points),
        )
        for turn in session.turns
    ]

    overall_score = round(
        sum(turn.evaluation.score for turn in session.turns) / len(session.turns),
        2,
    )

    strengths = unique_items(
        strength for turn in session.turns for strength in turn.evaluation.strengths
    )
    weaknesses = unique_items(
        weakness for turn in session.turns for weakness in turn.evaluation.weaknesses
    )
    suggestions = unique_items(turn.evaluation.suggestion for turn in session.turns)

    return InterviewReport(
        session_id=session.session_id,
        target_position=session.target_position,
        difficulty=session.difficulty,
        overall_score=overall_score,
        planned_questions=session.question_count,
        completed_questions=len(session.turns),
        strengths=strengths,
        weaknesses=weaknesses,
        suggestions=suggestions,
        turns=turn_reports,
    )
