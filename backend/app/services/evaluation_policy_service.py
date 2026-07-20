from dataclasses import dataclass
from math import ceil
from uuid import UUID

from app.schemas.evaluation import (
    EvaluationDecision,
    EvaluationResponse,
)
from app.schemas.planning import InterviewPlan


@dataclass(frozen=True)
class EvaluationPolicyResult:
    decision: EvaluationDecision
    reason: str
    next_competency_id: UUID | None


def decide_evaluation_route(
    evaluation: EvaluationResponse,
    plan: InterviewPlan | None,
    answered_competency_id: UUID | None,
    completed_questions: int,
    question_count: int,
) -> EvaluationPolicyResult:
    if completed_questions >= question_count:
        return EvaluationPolicyResult(
            decision=(EvaluationDecision.COMPLETE),
            reason="已经达到用户设置的题目总数",
            next_competency_id=None,
        )

    if plan is None:
        return EvaluationPolicyResult(
            decision=(EvaluationDecision.NEXT_TOPIC),
            reason=("当前会话没有能力计划，继续生成普通问题"),
            next_competency_id=None,
        )

    if evaluation.decision == EvaluationDecision.COMPLETE:
        minimum_questions = max(
            1,
            ceil(question_count * 0.6),
        )

        all_competencies_covered = all(
            competency.completed_questions > 0 for competency in plan.competencies
        )

        answer_supports_early_completion = evaluation.score >= 4

        if (
            completed_questions >= minimum_questions
            and all_competencies_covered
            and answer_supports_early_completion
        ):
            return EvaluationPolicyResult(
                decision=EvaluationDecision.COMPLETE,
                reason=(
                    "模型建议结束，且所有能力均已覆盖，当前回答质量足以支持提前结束"
                ),
                next_competency_id=None,
            )

    follow_up_allowed = (
        evaluation.decision == EvaluationDecision.FOLLOW_UP
        and evaluation.score <= 3
        and len(evaluation.missing_points) > 0
        and answered_competency_id is not None
        and plan.current_competency_id == answered_competency_id
    )

    if follow_up_allowed:
        return EvaluationPolicyResult(
            decision=(EvaluationDecision.FOLLOW_UP),
            reason=("回答存在关键遗漏，且当前能力仍有剩余题目，可以继续追问"),
            next_competency_id=(answered_competency_id),
        )

    remaining_other_competencies = [
        competency
        for competency in plan.competencies
        if (
            competency.completed_questions < competency.target_questions
            and competency.competency_id != answered_competency_id
        )
    ]

    if remaining_other_competencies:
        next_competency = max(
            remaining_other_competencies,
            key=lambda competency: competency.priority,
        )

        return EvaluationPolicyResult(
            decision=(EvaluationDecision.NEXT_TOPIC),
            reason=("切换到优先级最高的未完成能力"),
            next_competency_id=(next_competency.competency_id),
        )

    return EvaluationPolicyResult(
        decision=EvaluationDecision.NEXT_TOPIC,
        reason=("没有其他可切换的能力，继续当前未完成能力"),
        next_competency_id=(plan.current_competency_id),
    )
