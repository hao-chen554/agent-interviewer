from pathlib import Path

from pydantic import TypeAdapter

from evals.schemas import EvaluationCase


DEFAULT_CASES_PATH = Path(__file__).parent / "data" / "evaluation_cases.json"

evaluation_cases_adapter = TypeAdapter(list[EvaluationCase])


def load_evaluation_cases(
    path: Path = DEFAULT_CASES_PATH,
) -> list[EvaluationCase]:
    file_content = path.read_text(
        encoding="utf-8",
    )

    cases = evaluation_cases_adapter.validate_json(
        file_content,
    )

    case_ids = [case.case_id for case in cases]

    if len(case_ids) != len(set(case_ids)):
        raise ValueError("评测数据中存在重复的 case_id")

    return cases
