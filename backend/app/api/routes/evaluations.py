from fastapi import APIRouter
from fastapi.params import Depends
from typing import Annotated
from openai import AsyncOpenAI
from app.schemas.evaluation import EvaluationRequest, EvaluationResponse
from app.services.evaluation_service import evaluate_answer_with_llm
from app.api.dependencies import get_llm_client
from app.core.config import Settings, get_settings

router = APIRouter(
    prefix="/api/v1/evaluations",
    tags=["evaluations"],
)


@router.post("", response_model=EvaluationResponse)
async def evaluate_answer(
    request: EvaluationRequest,
    client: Annotated[AsyncOpenAI, Depends(get_llm_client)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> EvaluationResponse:
    return await evaluate_answer_with_llm(
        request=request,
        client=client,
        settings=settings,
    )
