from app.schemas.evaluation import (
    EvaluationDecision,
    EvaluationResponse,
)
from evals.evaluator import evaluate_case_result
from evals.loader import load_evaluation_cases


def get_case(case_id: str):
    cases = load_evaluation_cases()

    return next(case for case in cases if case.case_id == case_id)


def test_strong_answer_passes() -> None:
    case = get_case("python-list-tuple-strong")

    actual = EvaluationResponse(
        score=5,
        strengths=[
            "准确说明了可变性和使用场景",
        ],
        weaknesses=[],
        suggestion="可以继续保持",
        decision=(EvaluationDecision.NEXT_TOPIC),
        decision_reason="回答已经足够完整",
        missing_points=[],
    )

    result = evaluate_case_result(
        case,
        actual,
    )

    assert result.score_passed is True
    assert result.decision_passed is True
    assert result.missing_points_passed is True
    assert result.passed is True


def test_partial_keyword_match_passes() -> None:
    case = get_case("python-list-tuple-weak")

    actual = EvaluationResponse(
        score=2,
        strengths=[
            "说明了可变性区别",
        ],
        weaknesses=[
            "缺少使用场景和性能分析",
        ],
        suggestion="补充实际使用场景",
        decision=(EvaluationDecision.FOLLOW_UP),
        decision_reason="回答存在关键遗漏",
        missing_points=[
            "缺少具体的使用场景说明",
        ],
    )

    result = evaluate_case_result(
        case,
        actual,
    )

    assert result.matched_missing_point_keywords == ["使用场景"]
    assert result.missing_points_passed is True
    assert result.passed is True


def test_wrong_decision_fails() -> None:
    case = get_case("agent-chatbot-strong")

    actual = EvaluationResponse(
        score=5,
        strengths=[
            "回答完整准确",
        ],
        weaknesses=[],
        suggestion="无需继续补充",
        decision=(EvaluationDecision.FOLLOW_UP),
        decision_reason="继续追问",
        missing_points=[],
    )

    result = evaluate_case_result(
        case,
        actual,
    )

    assert result.score_passed is True
    assert result.decision_passed is False
    assert result.passed is False
