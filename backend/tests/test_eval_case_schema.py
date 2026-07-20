import pytest
from pydantic import ValidationError

from app.schemas.evaluation import EvaluationDecision
from evals.schemas import EvaluationCase


def test_create_valid_evaluation_case() -> None:
    case = EvaluationCase(
        case_id="python-list-tuple-weak-answer",
        question="Python 中列表和元组有什么区别？",
        answer="列表可以修改，元组不能修改。",
        competency_name="Python 基础",
        focus_points=[
            "可变性",
            "使用场景",
            "性能差异",
        ],
        expected_score_min=2,
        expected_score_max=3,
        expected_decision=(EvaluationDecision.FOLLOW_UP),
        expected_missing_point_keywords=[
            "使用场景",
            "性能",
        ],
    )

    assert case.case_id == ("python-list-tuple-weak-answer")
    assert case.expected_score_min == 2
    assert case.expected_score_max == 3
    assert case.expected_decision == EvaluationDecision.FOLLOW_UP


def test_rejects_invalid_expected_score_range() -> None:
    with pytest.raises(
        ValidationError,
        match="expected_score_min",
    ):
        EvaluationCase(
            case_id="invalid-score-range",
            question="什么是 Agent？",
            answer="Agent 是一种智能程序。",
            competency_name="Agent 基础",
            expected_score_min=5,
            expected_score_max=2,
            expected_decision=(EvaluationDecision.FOLLOW_UP),
        )
