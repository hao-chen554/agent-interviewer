from fastapi import APIRouter

from app.schemas.evaluation import EvaluationRequest, EvaluationResponse


router = APIRouter(
    prefix="/api/v1/evaluations",
    tags=["evaluations"],
)


@router.post("", response_model=EvaluationResponse)
async def evaluate_answer(
    request: EvaluationRequest,
) -> EvaluationResponse:
    return EvaluationResponse(
        score=3,
        strengths=["回答抓住了问题的核心概念"],
        weaknesses=["回答缺少具体示例和更深入的解释"],
        suggestion="建议补充实际使用场景，并通过示例说明区别。",
    )
