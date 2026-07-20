import asyncio
from pathlib import Path
from unittest.mock import (
    AsyncMock,
    MagicMock,
    patch,
)

from evals.schemas import (
    EvaluationRunSummary,
    EvaluationStabilitySummary,
)
from scripts.run_evals import (
    main,
    meets_quality_threshold,
    parse_args,
)


def create_fake_client() -> MagicMock:
    client = MagicMock()

    client.close = AsyncMock()

    return client


def test_single_run_saves_report() -> None:
    settings = MagicMock()
    settings.llm_model = "test-model"

    client = create_fake_client()

    summary = EvaluationRunSummary(
        total_cases=0,
        passed_cases=0,
        failed_cases=0,
        pass_rate=0.0,
        results=[],
    )

    with (
        patch(
            "scripts.run_evals.load_evaluation_cases",
            return_value=[],
        ),
        patch(
            "scripts.run_evals.get_settings",
            return_value=settings,
        ),
        patch(
            "scripts.run_evals.create_llm_client",
            return_value=client,
        ),
        patch(
            "scripts.run_evals.run_evaluation_cases",
            new=AsyncMock(
                return_value=summary,
            ),
        ) as run_mock,
        patch(
            "scripts.run_evals.save_evaluation_report",
            return_value=Path("single-report.json"),
        ) as save_mock,
    ):
        asyncio.run(main(repetitions=1))

    run_mock.assert_awaited_once()

    save_mock.assert_called_once_with(
        summary=summary,
        model="test-model",
    )

    client.close.assert_awaited_once()


def test_stability_run_saves_report() -> None:
    settings = MagicMock()
    settings.llm_model = "test-model"

    client = create_fake_client()

    summary = EvaluationStabilitySummary(
        repetitions=3,
        total_evaluations=0,
        passed_evaluations=0,
        pass_rate=0.0,
        stable_cases=0,
        cases=[],
    )

    with (
        patch(
            "scripts.run_evals.load_evaluation_cases",
            return_value=[],
        ),
        patch(
            "scripts.run_evals.get_settings",
            return_value=settings,
        ),
        patch(
            "scripts.run_evals.create_llm_client",
            return_value=client,
        ),
        patch(
            "scripts.run_evals.run_evaluation_stability",
            new=AsyncMock(
                return_value=summary,
            ),
        ) as stability_mock,
        patch(
            "scripts.run_evals.save_evaluation_report",
            return_value=Path("stability-report.json"),
        ) as save_mock,
    ):
        asyncio.run(main(repetitions=3))

    stability_mock.assert_awaited_once()

    save_mock.assert_called_once_with(
        summary=summary,
        model="test-model",
    )

    client.close.assert_awaited_once()


def test_quality_gate_passes() -> None:
    result = meets_quality_threshold(
        actual_pass_rate=0.9,
        minimum_pass_rate=0.9,
    )

    assert result is True


def test_quality_gate_fails() -> None:
    result = meets_quality_threshold(
        actual_pass_rate=0.75,
        minimum_pass_rate=0.9,
    )

    assert result is False


def test_failed_quality_gate_still_saves_report() -> None:
    settings = MagicMock()
    settings.llm_model = "test-model"

    client = create_fake_client()

    summary = EvaluationRunSummary(
        total_cases=2,
        passed_cases=1,
        failed_cases=1,
        pass_rate=0.5,
        results=[],
    )

    with (
        patch(
            "scripts.run_evals.load_evaluation_cases",
            return_value=[],
        ),
        patch(
            "scripts.run_evals.get_settings",
            return_value=settings,
        ),
        patch(
            "scripts.run_evals.create_llm_client",
            return_value=client,
        ),
        patch(
            "scripts.run_evals.run_evaluation_cases",
            new=AsyncMock(
                return_value=summary,
            ),
        ) as run_mock,
        patch(
            "scripts.run_evals.save_evaluation_report",
            return_value=Path("failed-report.json"),
        ) as save_mock,
    ):
        quality_gate_passed = asyncio.run(
            main(
                repetitions=1,
                minimum_pass_rate=0.9,
            )
        )

    assert quality_gate_passed is False

    run_mock.assert_awaited_once()

    save_mock.assert_called_once_with(
        summary=summary,
        model="test-model",
    )

    client.close.assert_awaited_once()


def test_parse_args_uses_defaults() -> None:
    with patch(
        "sys.argv",
        ["run_evals"],
    ):
        arguments = parse_args()

    assert arguments.repeat == 1
    assert arguments.min_pass_rate is None


def test_parse_args_accepts_repeat_and_gate() -> None:
    with patch(
        "sys.argv",
        [
            "run_evals",
            "--repeat",
            "3",
            "--min-pass-rate",
            "0.9",
        ],
    ):
        arguments = parse_args()

    assert arguments.repeat == 3
    assert arguments.min_pass_rate == 0.9
