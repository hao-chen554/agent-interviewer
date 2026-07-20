from app.schemas.evaluation import (
    EvaluationResponse,
)
from evals.schemas import (
    EvaluationCase,
    EvaluationCaseResult,
)


def evaluate_case_result(
    case: EvaluationCase,
    actual: EvaluationResponse,
) -> EvaluationCaseResult:
    score_passed = case.expected_score_min <= actual.score <= case.expected_score_max

    decision_passed = actual.decision == case.expected_decision

    actual_missing_points_text = " ".join(actual.missing_points).casefold()

    matched_keywords = [
        keyword
        for keyword in (case.expected_missing_point_keywords)
        if keyword.casefold() in actual_missing_points_text
    ]

    expected_keyword_count = len(case.expected_missing_point_keywords)

    if expected_keyword_count == 0:
        missing_points_passed = len(actual.missing_points) == 0
    else:
        keyword_match_rate = len(matched_keywords) / expected_keyword_count

        missing_points_passed = keyword_match_rate >= 0.5

    passed = score_passed and decision_passed and missing_points_passed

    return EvaluationCaseResult(
        case_id=case.case_id,
        actual_score=actual.score,
        expected_score_min=(case.expected_score_min),
        expected_score_max=(case.expected_score_max),
        score_passed=score_passed,
        actual_decision=actual.decision,
        expected_decision=(case.expected_decision),
        decision_passed=decision_passed,
        actual_decision_reason=(actual.decision_reason),
        actual_missing_points=(actual.missing_points),
        expected_missing_point_keywords=(case.expected_missing_point_keywords),
        matched_missing_point_keywords=(matched_keywords),
        missing_points_passed=(missing_points_passed),
        passed=passed,
    )
