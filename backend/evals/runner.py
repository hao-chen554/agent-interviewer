from collections.abc import (
    Awaitable,
    Callable,
)

from app.schemas.evaluation import (
    EvaluationRequest,
    EvaluationResponse,
)
from evals.evaluator import (
    evaluate_case_result,
)
from evals.schemas import (
    EvaluationCase,
    EvaluationCaseResult,
    EvaluationCaseStability,
    EvaluationRunSummary,
    EvaluationStabilitySummary,
)


EvaluationFunction = Callable[
    [EvaluationRequest],
    Awaitable[EvaluationResponse],
]


async def run_evaluation_cases(
    cases: list[EvaluationCase],
    evaluate: EvaluationFunction,
) -> EvaluationRunSummary:
    results = []

    for case in cases:
        request = EvaluationRequest(
            question=case.question,
            answer=case.answer,
            competency_name=(case.competency_name),
            focus_points=case.focus_points,
        )

        actual_evaluation = await evaluate(request)

        result = evaluate_case_result(
            case=case,
            actual=actual_evaluation,
        )

        results.append(result)

    total_cases = len(results)

    passed_cases = sum(result.passed for result in results)

    failed_cases = total_cases - passed_cases

    pass_rate = passed_cases / total_cases if total_cases > 0 else 0.0

    return EvaluationRunSummary(
        total_cases=total_cases,
        passed_cases=passed_cases,
        failed_cases=failed_cases,
        pass_rate=pass_rate,
        results=results,
    )


async def run_evaluation_stability(
    cases: list[EvaluationCase],
    evaluate: EvaluationFunction,
    repetitions: int,
) -> EvaluationStabilitySummary:
    if repetitions < 1:
        raise ValueError("repetitions 必须大于或等于 1")

    results_by_case: dict[
        str,
        list[EvaluationCaseResult],
    ] = {case.case_id: [] for case in cases}

    for _ in range(repetitions):
        run_summary = await run_evaluation_cases(
            cases=cases,
            evaluate=evaluate,
        )

        for result in run_summary.results:
            results_by_case[result.case_id].append(result)

    case_stabilities = []

    for case in cases:
        case_results = results_by_case[case.case_id]

        scores = [result.actual_score for result in case_results]

        decisions = [result.actual_decision for result in case_results]

        passed_runs = sum(result.passed for result in case_results)

        case_pass_rate = passed_runs / repetitions

        consistent_decision = len(set(decisions)) == 1

        stable = passed_runs == repetitions and consistent_decision

        case_stabilities.append(
            EvaluationCaseStability(
                case_id=case.case_id,
                runs=repetitions,
                passed_runs=passed_runs,
                pass_rate=case_pass_rate,
                scores=scores,
                decisions=decisions,
                consistent_decision=(consistent_decision),
                stable=stable,
            )
        )

    total_evaluations = len(cases) * repetitions

    passed_evaluations = sum(case.passed_runs for case in case_stabilities)

    overall_pass_rate = (
        passed_evaluations / total_evaluations if total_evaluations > 0 else 0.0
    )

    stable_cases = sum(case.stable for case in case_stabilities)

    return EvaluationStabilitySummary(
        repetitions=repetitions,
        total_evaluations=(total_evaluations),
        passed_evaluations=(passed_evaluations),
        pass_rate=overall_pass_rate,
        stable_cases=stable_cases,
        cases=case_stabilities,
    )
