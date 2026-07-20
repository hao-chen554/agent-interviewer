from app.schemas.evaluation import (
    EvaluationDecision,
    EvaluationResponse,
)
from app.schemas.planning import (
    InterviewCompetency,
    InterviewPlan,
)
from app.services.evaluation_policy_service import (
    decide_evaluation_route,
)


def create_test_plan() -> InterviewPlan:
    workflow = InterviewCompetency(
        name="Agent 工作流设计",
        description="考察工作流设计能力",
        focus_points=[
            "状态建模",
            "条件路由",
        ],
        priority=5,
        target_questions=2,
    )

    llm = InterviewCompetency(
        name="LLM 应用开发",
        description="考察模型应用能力",
        focus_points=[
            "结构化输出",
        ],
        priority=4,
        target_questions=1,
    )

    return InterviewPlan(
        strategy="优先考察 Agent 核心能力",
        competencies=[workflow, llm],
        current_competency_id=(workflow.competency_id),
    )


def create_evaluation(
    decision: EvaluationDecision,
    score: int = 3,
    missing_points: list[str] | None = None,
) -> EvaluationResponse:
    return EvaluationResponse(
        score=score,
        strengths=["回答包含相关内容"],
        weaknesses=["回答深度不足"],
        suggestion="建议补充具体实现",
        decision=decision,
        decision_reason="模型测试决策",
        missing_points=(missing_points if missing_points is not None else []),
    )


def test_question_limit_forces_completion() -> None:
    plan = create_test_plan()
    current = plan.competencies[0]

    result = decide_evaluation_route(
        evaluation=create_evaluation(
            EvaluationDecision.FOLLOW_UP,
            missing_points=["异常恢复"],
        ),
        plan=plan,
        answered_competency_id=(current.competency_id),
        completed_questions=3,
        question_count=3,
    )

    assert result.decision == EvaluationDecision.COMPLETE
    assert result.next_competency_id is None


def test_allows_valid_follow_up() -> None:
    plan = create_test_plan()
    current = plan.competencies[0]
    current.completed_questions = 1

    result = decide_evaluation_route(
        evaluation=create_evaluation(
            EvaluationDecision.FOLLOW_UP,
            score=2,
            missing_points=[
                "checkpoint 恢复",
            ],
        ),
        plan=plan,
        answered_competency_id=(current.competency_id),
        completed_questions=1,
        question_count=3,
    )

    assert result.decision == EvaluationDecision.FOLLOW_UP
    assert result.next_competency_id == current.competency_id


def test_rejects_follow_up_without_missing_points() -> None:
    plan = create_test_plan()
    current = plan.competencies[0]
    other = plan.competencies[1]

    result = decide_evaluation_route(
        evaluation=create_evaluation(
            EvaluationDecision.FOLLOW_UP,
            score=2,
            missing_points=[],
        ),
        plan=plan,
        answered_competency_id=(current.competency_id),
        completed_questions=1,
        question_count=3,
    )

    assert result.decision == EvaluationDecision.NEXT_TOPIC
    assert result.next_competency_id == other.competency_id


def test_rejects_unsafe_early_completion() -> None:
    plan = create_test_plan()
    current = plan.competencies[0]
    other = plan.competencies[1]

    result = decide_evaluation_route(
        evaluation=create_evaluation(
            EvaluationDecision.COMPLETE,
            score=5,
        ),
        plan=plan,
        answered_competency_id=(current.competency_id),
        completed_questions=1,
        question_count=5,
    )

    assert result.decision == EvaluationDecision.NEXT_TOPIC
    assert result.next_competency_id == other.competency_id


def test_accepts_safe_early_completion() -> None:
    plan = create_test_plan()

    for competency in plan.competencies:
        competency.completed_questions = 1

    current = plan.competencies[0]

    result = decide_evaluation_route(
        evaluation=create_evaluation(
            EvaluationDecision.COMPLETE,
            score=5,
        ),
        plan=plan,
        answered_competency_id=(current.competency_id),
        completed_questions=3,
        question_count=5,
    )

    assert result.decision == EvaluationDecision.COMPLETE
    assert result.next_competency_id is None


def test_does_not_skip_uncovered_low_priority_competency() -> None:
    plan = create_test_plan()

    python_competency = plan.competencies[0]
    agent_competency = plan.competencies[1]

    python_competency.name = "Python 基础"
    python_competency.priority = 5
    python_competency.target_questions = 2
    python_competency.completed_questions = 2

    agent_competency.name = "Agent 基础概念"
    agent_competency.priority = 3
    agent_competency.target_questions = 1
    agent_competency.completed_questions = 0

    plan.current_competency_id = agent_competency.competency_id

    result = decide_evaluation_route(
        evaluation=create_evaluation(
            EvaluationDecision.COMPLETE,
            score=1,
            missing_points=["Python 基本语法"],
        ),
        plan=plan,
        answered_competency_id=(python_competency.competency_id),
        completed_questions=2,
        question_count=3,
    )

    assert result.decision == EvaluationDecision.NEXT_TOPIC

    assert result.next_competency_id == agent_competency.competency_id
