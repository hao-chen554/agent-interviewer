import pytest
from pydantic import ValidationError

from app.schemas.evaluation import EvaluationRequest, EvaluationResponse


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
