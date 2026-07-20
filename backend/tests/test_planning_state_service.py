from app.schemas.planning import (
    InterviewCompetency,
    InterviewPlan,
)
from app.services.planning_state_service import (
    record_competency_evaluation,
)


def create_test_plan() -> InterviewPlan:
    workflow_competency = InterviewCompetency(
        name="Agent 工作流设计",
        description="考察工作流设计能力",
        focus_points=[
            "状态建模",
            "条件路由",
        ],
        priority=5,
        target_questions=2,
    )

    llm_competency = InterviewCompetency(
        name="LLM 应用开发",
        description="考察模型应用开发能力",
        focus_points=[
            "结构化输出",
            "异常处理",
        ],
        priority=4,
        target_questions=1,
    )

    return InterviewPlan(
        strategy="优先考察 Agent 核心能力",
        competencies=[
            workflow_competency,
            llm_competency,
        ],
        current_competency_id=(workflow_competency.competency_id),
    )


def test_records_competency_evaluation() -> None:
    plan = create_test_plan()
    competency = plan.competencies[0]

    updated_plan = record_competency_evaluation(
        plan=plan,
        competency_id=(competency.competency_id),
        score=4,
    )

    updated_competency = updated_plan.competencies[0]

    assert updated_competency.completed_questions == 1
    assert updated_competency.average_score == 4
    assert updated_competency.confidence == 0.5

    assert updated_plan.current_competency_id == competency.competency_id

    # 原始计划不能被直接修改。
    assert competency.completed_questions == 0
    assert competency.average_score is None


def test_switches_to_next_competency() -> None:
    plan = create_test_plan()
    first_competency = plan.competencies[0]
    second_competency = plan.competencies[1]

    after_first_answer = record_competency_evaluation(
        plan=plan,
        competency_id=(first_competency.competency_id),
        score=4,
    )

    after_second_answer = record_competency_evaluation(
        plan=after_first_answer,
        competency_id=(first_competency.competency_id),
        score=2,
    )

    updated_first = after_second_answer.competencies[0]

    assert updated_first.completed_questions == 2
    assert updated_first.average_score == 3
    assert updated_first.confidence == 1

    assert after_second_answer.current_competency_id == second_competency.competency_id


def test_clears_current_competency_when_done() -> None:
    plan = create_test_plan()
    first_competency = plan.competencies[0]
    second_competency = plan.competencies[1]

    plan = record_competency_evaluation(
        plan,
        first_competency.competency_id,
        4,
    )
    plan = record_competency_evaluation(
        plan,
        first_competency.competency_id,
        4,
    )
    plan = record_competency_evaluation(
        plan,
        second_competency.competency_id,
        5,
    )

    assert plan.current_competency_id is None
