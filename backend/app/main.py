from fastapi import FastAPI

app = FastAPI(
    title="Agent Interviewer API",
    description="AI 模拟面试后端服务",
    version="0.1.0"
)

@app.get("/health")
async def health_check() -> dict[str,str]:
    return {"status":"ok"}