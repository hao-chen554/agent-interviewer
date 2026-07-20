from uuid import UUID

from app.schemas.planning import (
    InterviewPlan,
)


def record_competency_evaluation(
    plan: InterviewPlan,
    competency_id: UUID,
    score: int,
) -> InterviewPlan:
    if not 1 <= score <= 5:
        raise ValueError("能力评分必须在 1 到 5 之间")

    updated_plan = plan.model_copy(deep=True)

    competency = next(
        (
            item
            for item in updated_plan.competencies
            if item.competency_id == competency_id
        ),
        None,
    )

    if competency is None:
        raise ValueError("面试计划中不存在对应的能力")

    previous_completed = competency.completed_questions

    if previous_completed >= competency.target_questions:
        raise ValueError("该能力已经完成计划题目数量")

    previous_score_total = (competency.average_score or 0) * previous_completed

    competency.completed_questions += 1

    competency.average_score = round(
        (previous_score_total + score) / competency.completed_questions,
        2,
    )

    competency.confidence = round(
        min(
            competency.completed_questions / competency.target_questions,
            1,
        ),
        2,
    )

    if competency.completed_questions >= competency.target_questions:
        remaining_competencies = [
            item
            for item in updated_plan.competencies
            if (item.completed_questions < item.target_questions)
        ]

        if remaining_competencies:
            next_competency = max(
                remaining_competencies,
                key=lambda item: item.priority,
            )

            updated_plan.current_competency_id = next_competency.competency_id
        else:
            updated_plan.current_competency_id = None

    return updated_plan
