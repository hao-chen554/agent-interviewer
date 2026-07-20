import json
from pathlib import Path

from evals.reporting import (
    save_evaluation_report,
)
from evals.schemas import (
    EvaluationRunSummary,
)


def test_save_single_run_report(
    tmp_path: Path,
) -> None:
    summary = EvaluationRunSummary(
        total_cases=0,
        passed_cases=0,
        failed_cases=0,
        pass_rate=0.0,
        results=[],
    )

    report_path = save_evaluation_report(
        summary=summary,
        model="test-model",
        output_directory=tmp_path,
    )

    assert report_path.exists()

    assert report_path.name.endswith("-single_run.json")

    report_data = json.loads(
        report_path.read_text(
            encoding="utf-8",
        )
    )

    assert report_data["schema_version"] == 1

    assert report_data["report_type"] == "single_run"

    assert report_data["model"] == "test-model"

    assert report_data["summary"]["total_cases"] == 0

    assert "created_at" in report_data
