from fastapi import FastAPI
from app.api.routes.evaluations import router as evaluations_router

app = FastAPI(
    title="Agent Interviewer API", description="AI 模拟面试后端服务", version="0.1.0"
)

app.include_router(evaluations_router)


@app.get("/health")
async def health_check() -> dict[str, str]:
    return {"status": "ok"}
