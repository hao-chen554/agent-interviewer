from app.schemas.evaluation import (
    EvaluationDecision,
)
from evals.loader import load_evaluation_cases


def test_load_default_evaluation_cases() -> None:
    cases = load_evaluation_cases()

    assert len(cases) >= 8

    case_ids = {case.case_id for case in cases}

    assert len(case_ids) == len(cases)


def test_cases_cover_different_answer_quality() -> None:
    cases = load_evaluation_cases()

    assert any(case.expected_score_min >= 4 for case in cases)

    assert any(case.expected_score_max <= 2 for case in cases)


def test_cases_cover_required_decisions() -> None:
    cases = load_evaluation_cases()

    decisions = {case.expected_decision for case in cases}

    assert EvaluationDecision.FOLLOW_UP in decisions
    assert EvaluationDecision.NEXT_TOPIC in decisions


def test_cases_cover_agent_engineering_topics() -> None:
    cases = load_evaluation_cases()

    competency_names = {case.competency_name for case in cases}

    expected_competencies = {
        "Python 异步编程",
        "Agent 工具调用",
        "Agent 记忆",
        "Agent 安全",
    }

    assert expected_competencies <= competency_names
