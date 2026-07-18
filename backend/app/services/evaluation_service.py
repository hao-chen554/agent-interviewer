import json
from app.core.config import Settings
from app.schemas.evaluation import EvaluationRequest, EvaluationResponse
from openai import APIConnectionError, APIStatusError, APITimeoutError, AsyncOpenAI
from pydantic import ValidationError
from app.core.exceptions import ModelResponseError, ModelServiceError

SYSTEM_PROMPT = """
你是一名严谨的计算机技术面试官

你的任务是根据面试问题和候选人的回答，对回答质量进行评价。

评分规则：
1 分：几乎没有回答问题，或者包含严重错误。
2 分：提到少量相关内容，但存在明显遗漏或错误。
3 分：回答基本正确，但深度、示例或表达有所不足。
4 分：回答正确，清晰，并且具有一定深度。
5 分：回答准确，深入，包含合理示例或实践经验。

score必须是1到5之间的整数。

你必须只输出一个合法的JSON对象，不要输出MarkDown，不要添加额外说明。

JSON格式必须为：
{
    ""score": 1到5之间的整数,
    "strengths": ["优点1", "优点2"],
    "weaknesses": ["不足1", "不足2"],
    "suggestion": "具体的改进建议"
}
""".strip()


async def evaluate_answer_with_llm(
    request: EvaluationRequest,
    client: AsyncOpenAI,
    settings: Settings,
) -> EvaluationResponse:
    user_content = json.dumps(
        {
            "question": request.question,
            "answer": request.answer,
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
            max_tokens=800,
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
        raise ModelServiceError(f"模型服务请求失败，状态码为{exc.status_code}") from exc

    if not response.choices:
        raise ModelResponseError("模型没有返回任何候选结果")

    content = response.choices[0].message.content

    if content is None:
        raise RuntimeError("DeepSeek返回了空内容")
    try:
        return EvaluationResponse.model_validate_json(content)
    except ValidationError as exc:
        raise ModelResponseError("模型返回了无法解析的评价结果") from exc
