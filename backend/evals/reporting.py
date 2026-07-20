import json
from datetime import datetime, timezone
from pathlib import Path

from evals.schemas import (
    EvaluationRunSummary,
    EvaluationStabilitySummary,
)


DEFAULT_RESULTS_DIRECTORY = Path(__file__).parent / "results"

ReportSummary = EvaluationRunSummary | EvaluationStabilitySummary


def save_evaluation_report(
    summary: ReportSummary,
    model: str,
    output_directory: Path = (DEFAULT_RESULTS_DIRECTORY),
) -> Path:
    created_at = datetime.now(timezone.utc)

    if isinstance(
        summary,
        EvaluationStabilitySummary,
    ):
        report_type = "stability"
    else:
        report_type = "single_run"

    timestamp = created_at.strftime("%Y%m%dT%H%M%S%fZ")

    output_directory.mkdir(
        parents=True,
        exist_ok=True,
    )

    report_path = output_directory / f"{timestamp}-{report_type}.json"

    report_data = {
        "schema_version": 1,
        "report_type": report_type,
        "created_at": (created_at.isoformat()),
        "model": model,
        "summary": summary.model_dump(
            mode="json",
        ),
    }

    report_path.write_text(
        json.dumps(
            report_data,
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    return report_path
