import json

from openai import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    AsyncOpenAI,
)
from pydantic import ValidationError

from app.core.config import Settings
from app.core.exceptions import ModelResponseError, ModelServiceError
from app.schemas.interview import (
    InterviewQuestion,
    InterviewSession,
    QuestionGenerationResponse,
)


SYSTEM_PROMPT = """
你是一名严谨的计算机技术面试官。

请根据候选人的目标岗位和面试难度生成一道技术面试题。

要求：
1. 一次只生成一道题。
2. 问题必须与目标岗位相关。
3. 问题难度必须符合用户指定的难度。
4. 不要重复已经问过的问题。
5. 不要在问题中给出答案。
6. 只输出合法的 JSON，不要输出 Markdown 或额外说明。

请严格按照下面的 JSON 格式输出：
{
  "content": "面试问题正文",
  "topic": "问题考察的技术主题"
}
""".strip()


async def generate_interview_question(
    session: InterviewSession,
    client: AsyncOpenAI,
    settings: Settings,
) -> InterviewQuestion:
    user_content = json.dumps(
        {
            "target_position": session.target_position,
            "difficulty": session.difficulty.value,
            "previous_questions": [turn.question.content for turn in session.turns],
        },
        ensure_ascii=False,
    )

    try:
        response = await client.chat.completions.create(
            model=settings.llm_model,
            messages=[
                {
                    "role": "system",
                    "content": SYSTEM_PROMPT,
                },
                {
                    "role": "user",
                    "content": user_content,
                },
            ],
            response_format={
                "type": "json_object",
            },
            max_tokens=500,
            extra_body={
                "thinking": {
                    "type": "disabled",
                },
            },
        )
    except APITimeoutError as exc:
        raise ModelServiceError("模型服务请求超时") from exc
    except APIConnectionError as exc:
        raise ModelServiceError("无法连接到模型服务") from exc
    except APIStatusError as exc:
        raise ModelServiceError(
            f"模型服务请求失败，状态码为 {exc.status_code}"
        ) from exc

    if not response.choices:
        raise ModelResponseError("模型没有返回任何候选结果")

    content = response.choices[0].message.content

    if not content:
        raise ModelResponseError("模型返回了空内容")

    try:
        generated_question = QuestionGenerationResponse.model_validate_json(content)
    except ValidationError as exc:
        raise ModelResponseError("模型返回了无法解析的面试问题") from exc

    return InterviewQuestion(
        content=generated_question.content,
        topic=generated_question.topic,
    )
