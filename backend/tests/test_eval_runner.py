import asyncio
import pytest
from app.schemas.evaluation import (
    EvaluationDecision,
    EvaluationRequest,
    EvaluationResponse,
)
from evals.runner import (
    run_evaluation_cases,
    run_evaluation_stability,
)
from evals.schemas import EvaluationCase


def create_test_cases() -> list[EvaluationCase]:
    return [
        EvaluationCase(
            case_id="strong-answer",
            question="请回答测试问题",
            answer="完整回答",
            competency_name="测试能力",
            focus_points=[
                "核心概念",
            ],
            expected_score_min=4,
            expected_score_max=5,
            expected_decision=(EvaluationDecision.NEXT_TOPIC),
            expected_missing_point_keywords=[],
        ),
        EvaluationCase(
            case_id="weak-answer",
            question="请回答测试问题",
            answer="不完整回答",
            competency_name="测试能力",
            focus_points=[
                "状态管理",
            ],
            expected_score_min=1,
            expected_score_max=2,
            expected_decision=(EvaluationDecision.FOLLOW_UP),
            expected_missing_point_keywords=[
                "状态",
            ],
        ),
    ]


async def fake_evaluate(
    request: EvaluationRequest,
) -> EvaluationResponse:
    if request.answer == "完整回答":
        return EvaluationResponse(
            score=4,
            strengths=["覆盖核心知识点"],
            weaknesses=[],
            suggestion="继续保持",
            decision=(EvaluationDecision.NEXT_TOPIC),
            decision_reason="回答已经完整",
            missing_points=[],
        )

    return EvaluationResponse(
        score=2,
        strengths=["回答了部分内容"],
        weaknesses=["缺少状态管理"],
        suggestion="补充状态管理",
        decision=(EvaluationDecision.FOLLOW_UP),
        decision_reason="存在关键遗漏",
        missing_points=[
            "状态管理",
        ],
    )


def test_run_all_evaluation_cases() -> None:
    cases = create_test_cases()

    summary = asyncio.run(
        run_evaluation_cases(
            cases=cases,
            evaluate=fake_evaluate,
        )
    )

    assert summary.total_cases == 2
    assert summary.passed_cases == 2
    assert summary.failed_cases == 0
    assert summary.pass_rate == 1.0

    assert len(summary.results) == 2

    assert all(result.passed for result in summary.results)


def test_runner_records_failed_case() -> None:
    case = create_test_cases()[0]

    async def fake_wrong_evaluate(
        _request: EvaluationRequest,
    ) -> EvaluationResponse:
        return EvaluationResponse(
            score=2,
            strengths=[],
            weaknesses=["评价错误"],
            suggestion="测试失败情况",
            decision=(EvaluationDecision.FOLLOW_UP),
            decision_reason="错误决策",
            missing_points=[],
        )

    summary = asyncio.run(
        run_evaluation_cases(
            cases=[case],
            evaluate=(fake_wrong_evaluate),
        )
    )

    assert summary.total_cases == 1
    assert summary.passed_cases == 0
    assert summary.failed_cases == 1
    assert summary.pass_rate == 0.0

    result = summary.results[0]

    assert result.score_passed is False
    assert result.decision_passed is False
    assert result.passed is False


def test_run_evaluation_stability() -> None:
    cases = create_test_cases()

    summary = asyncio.run(
        run_evaluation_stability(
            cases=cases,
            evaluate=fake_evaluate,
            repetitions=3,
        )
    )

    assert summary.repetitions == 3
    assert summary.total_evaluations == 6
    assert summary.passed_evaluations == 6
    assert summary.pass_rate == 1.0
    assert summary.stable_cases == 2

    assert all(case.runs == 3 for case in summary.cases)

    assert all(case.consistent_decision for case in summary.cases)

    assert all(case.stable for case in summary.cases)


def test_stability_rejects_zero_repetitions() -> None:
    cases = create_test_cases()

    with pytest.raises(
        ValueError,
        match="repetitions",
    ):
        asyncio.run(
            run_evaluation_stability(
                cases=cases,
                evaluate=fake_evaluate,
                repetitions=0,
            )
        )
