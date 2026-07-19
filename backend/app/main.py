from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from app.api.routes.evaluations import router as evaluations_router
from app.core.exceptions import ModelResponseError, ModelServiceError
from app.api.routes.interviews import router as interviews_router
from app.core.lifespan import lifespan

app = FastAPI(
    title="Agent Interviewer API",
    description="AI 模拟面试后端服务",
    version="0.1.0",
    lifespan=lifespan,
)

app.include_router(evaluations_router)
app.include_router(interviews_router)


@app.exception_handler(ModelResponseError)
async def handle_model_response_error(
        _request: Request,
        exc: ModelResponseError,
) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_502_BAD_GATEWAY,
        content={
            "detail": str(exc),
        },
    )


@app.exception_handler(ModelServiceError)
async def handle_model_service_error(
        _request: Request,
        exc: ModelServiceError,
) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        content={
            "detail": str(exc),
        },
    )


@app.get("/health")
async def health_check() -> dict[str, str]:
    return {"status": "ok"}
