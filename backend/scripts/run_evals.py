import argparse
import asyncio
from evals.reporting import (
    save_evaluation_report,
)
from app.clients.llm import create_llm_client
from app.core.config import (
    get_settings,
)
from app.schemas.evaluation import (
    EvaluationRequest,
    EvaluationResponse,
)
from app.services.evaluation_service import (
    evaluate_answer_with_llm,
)
from evals.loader import (
    load_evaluation_cases,
)
from evals.runner import (
    run_evaluation_cases,
    run_evaluation_stability,
)
from evals.schemas import (
    EvaluationRunSummary,
    EvaluationStabilitySummary,
)


def positive_integer(value: str) -> int:
    try:
        parsed_value = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("必须输入整数") from exc

    if parsed_value < 1:
        raise argparse.ArgumentTypeError("必须大于或等于 1")

    return parsed_value


def pass_rate_value(
    value: str,
) -> float:
    try:
        parsed_value = float(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("通过率必须是数字") from exc

    if not 0 <= parsed_value <= 1:
        raise argparse.ArgumentTypeError("通过率必须在 0 到 1 之间")

    return parsed_value


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=("运行 Agent 评价能力离线评测"),
    )

    parser.add_argument(
        "--repeat",
        type=positive_integer,
        default=1,
        help=(
            "每条评测用例重复运行次数，"
            "默认值为 1"
        ),
    )

    parser.add_argument(
        "--min-pass-rate",
        type=pass_rate_value,
        default=None,
        help=(
            "最低允许通过率，例如 0.9；"
            "不设置时不启用质量门禁"
        ),
    )

    return parser.parse_args()


def meets_quality_threshold(
    actual_pass_rate: float,
    minimum_pass_rate: float,
) -> bool:
    return actual_pass_rate >= minimum_pass_rate


def print_summary(
    summary: EvaluationRunSummary,
) -> None:
    print()
    print("=" * 60)
    print("Agent 评价能力离线评测报告")
    print("=" * 60)

    for result in summary.results:
        status = "PASS" if result.passed else "FAIL"

        print()
        print(f"[{status}] {result.case_id}")

        print(
            "  分数："
            f"{result.actual_score} "
            "（预期 "
            f"{result.expected_score_min}"
            "-"
            f"{result.expected_score_max}）"
        )

        print(
            "  决策："
            f"{result.actual_decision.value} "
            "（预期 "
            f"{result.expected_decision.value}）"
        )

        print(f"  决策原因：{result.actual_decision_reason}")

        print(f"  实际遗漏点：{result.actual_missing_points}")

        print(f"  预期关键词：{result.expected_missing_point_keywords}")

        print(f"  命中关键词：{result.matched_missing_point_keywords}")

        failed_checks = []

        if not result.score_passed:
            failed_checks.append("分数")

        if not result.decision_passed:
            failed_checks.append("决策")

        if not result.missing_points_passed:
            failed_checks.append("遗漏点")

        if failed_checks:
            print(f"  未通过检查：{', '.join(failed_checks)}")

    print()
    print("-" * 60)
    print(f"总用例数：{summary.total_cases}")
    print(f"通过：{summary.passed_cases}")
    print(f"失败：{summary.failed_cases}")
    print(f"通过率：{summary.pass_rate:.1%}")
    print("-" * 60)


def print_stability_summary(
    summary: EvaluationStabilitySummary,
) -> None:
    print()
    print("=" * 60)
    print("Agent 评价能力稳定性报告")
    print("=" * 60)

    for case in summary.cases:
        status = "STABLE" if case.stable else "UNSTABLE"

        score_text = ", ".join(str(score) for score in case.scores)

        decision_text = ", ".join(decision.value for decision in case.decisions)

        print()
        print(f"[{status}] {case.case_id}")

        print(f"  通过次数：{case.passed_runs}/{case.runs}")

        print(f"  用例通过率：{case.pass_rate:.1%}")

        print(f"  分数序列：[{score_text}]")

        print(f"  决策序列：[{decision_text}]")

        consistency_text = "一致" if case.consistent_decision else "不一致"

        print(f"  决策一致性：{consistency_text}")

    print()
    print("-" * 60)

    print(f"重复轮数：{summary.repetitions}")

    print(f"总评价次数：{summary.total_evaluations}")

    print(f"通过评价数：{summary.passed_evaluations}")

    print(f"整体通过率：{summary.pass_rate:.1%}")

    print(f"稳定用例数：{summary.stable_cases}/{len(summary.cases)}")

    print("-" * 60)


async def main(
    repetitions: int,
    minimum_pass_rate: float | None = None,
) -> bool:
    cases = load_evaluation_cases()
    settings = get_settings()
    client = create_llm_client(settings)

    total_requests = len(cases) * repetitions

    print(
        f"即将使用模型 {settings.llm_model} "
        f"运行 {len(cases)} 条评测用例，"
        f"重复 {repetitions} 轮，"
        f"共 {total_requests} 次模型请求……"
    )

    async def evaluate(
        request: EvaluationRequest,
    ) -> EvaluationResponse:
        return await evaluate_answer_with_llm(
            request=request,
            client=client,
            settings=settings,
        )

    try:
        if repetitions == 1:
            summary = await run_evaluation_cases(
                cases=cases,
                evaluate=evaluate,
            )

            print_summary(summary)

            report_path = save_evaluation_report(
                summary=summary,
                model=settings.llm_model,
            )

            actual_pass_rate = summary.pass_rate
        else:
            stability_summary = await run_evaluation_stability(
                cases=cases,
                evaluate=evaluate,
                repetitions=repetitions,
            )

            print_stability_summary(stability_summary)

            report_path = save_evaluation_report(
                summary=stability_summary,
                model=settings.llm_model,
            )

            actual_pass_rate = stability_summary.pass_rate
    finally:
        await client.close()

    print(f"\nJSON 报告已保存：{report_path}")

    if minimum_pass_rate is None:
        return True

    quality_gate_passed = meets_quality_threshold(
        actual_pass_rate=(actual_pass_rate),
        minimum_pass_rate=(minimum_pass_rate),
    )

    print()
    print("=" * 60)
    print("质量门禁")

    print(f"实际通过率：{actual_pass_rate:.1%}")

    print(f"最低要求：{minimum_pass_rate:.1%}")

    if quality_gate_passed:
        print("结果：PASS")
    else:
        print("结果：FAIL")

    print("=" * 60)

    return quality_gate_passed


if __name__ == "__main__":
    arguments = parse_args()

    quality_gate_passed = asyncio.run(
        main(
            repetitions=arguments.repeat,
            minimum_pass_rate=(arguments.min_pass_rate),
        )
    )

    if not quality_gate_passed:
        raise SystemExit(1)
