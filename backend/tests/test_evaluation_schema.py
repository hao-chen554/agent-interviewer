import pytest
from pydantic import ValidationError
from app.schemas.evaluation import (
    EvaluationGenerationResponse,
    EvaluationRequest,
    EvaluationResponse,
)


def test_create_valid_evaluation_request() -> None:
    request = EvaluationRequest(
        question="请解释 Python 中列表和元组的区别",
        answer="列表可以修改，元组不能修改。",
    )

    assert request.question == "请解释 Python 中列表和元组的区别"
    assert request.answer == "列表可以修改，元组不能修改。"


def test_empty_answer_is_rejected() -> None:
    with pytest.raises(ValidationError):
        EvaluationRequest(
            question="请解释 Python 中列表和元组的区别",
            answer="",
        )


def test_score_out_of_range_is_rejected() -> None:
    with pytest.raises(ValidationError):
        EvaluationResponse(
            score=6,
            strengths=[],
            weaknesses=[],
            suggestion="需要继续改进",
        )


def test_rejects_invalid_evaluation_decision() -> None:
    with pytest.raises(ValidationError):
        EvaluationGenerationResponse(
            score=3,
            strengths=["基本正确"],
            weaknesses=["深度不足"],
            suggestion="补充实际案例",
            decision="unknown",
            decision_reason="测试原因",
            missing_points=[],
        )
