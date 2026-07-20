import json
from app.core.config import Settings
from app.schemas.evaluation import (
    EvaluationGenerationResponse,
    EvaluationRequest,
    EvaluationResponse,
)
from openai import APIConnectionError, APIStatusError, APITimeoutError, AsyncOpenAI
from pydantic import ValidationError
from app.core.exceptions import ModelResponseError, ModelServiceError

SYSTEM_PROMPT = """
你是一名严谨的计算机技术面试官。

请根据面试问题、候选人回答、当前能力和重点知识点，
评价回答质量，并建议工作流的下一步动作。

评价边界：
- 只评价当前问题和 focus_points 中要求的内容。
- 如果提供了 focus_points，它们就是本题的主要评分标准。
- 不要自行增加超出 focus_points 的考察要求。
- 拓展知识、额外案例和实现细节可以作为加分项，
  但不能因为缺少这些非必要内容而强制追问。

知识点覆盖判定：
- 如果回答准确说明了某个 focus_point 的核心含义、
  作用或与问题的关系，就视为已经覆盖。
- 除非问题明确要求实现细节，否则不要求候选人解释
  底层源码、具体代码或完整实现过程。
- 回答比较简洁不等于知识点缺失。
- 缺少深度、案例或实现细节，应影响 4 分和 5 分的
  区分，但不能把已经覆盖的知识点标记为 missing。

评分规则：
1 分：没有回答问题，或包含严重的概念错误。
2 分：只提到了少量相关内容，大部分关键知识点缺失。
3 分：回答基本正确，但至少一个关键 focus_point
没有覆盖或存在明显错误。
4 分：回答正确清晰，所有主要 focus_points 均已覆盖，
但案例、实现细节或分析深度有限。
5 分：所有主要 focus_points 均已覆盖，并且包含深入
原理、权衡分析、合理案例或实践经验。

decision 规则：
- follow_up：至少存在一个没有回答或回答错误的
  关键 focus_point，并且可以通过追问补充。
- next_topic：已经获得足够证据，可以切换能力主题。
- 得分为 4 或 5，并且主要 focus_points 已经覆盖时，
  应优先选择 next_topic。
- 仅仅缺少额外案例、底层原理或非必要拓展内容时，
  不要选择 follow_up。
- 如果某个 focus_point 已经被准确提及并说明其作用，
  不能仅仅因为解释不够详细而选择 follow_up。
- 对所有主要 focus_points 都有正确说明的回答，
  即使比较简洁，也应该选择 next_topic。
- complete：只有掌握完整面试上下文并确认不需要继续
  收集任何能力证据时才可选择。
- 当前评价请求通常没有完整面试进度，因此一般不要
  使用 complete，最终结束面试由系统策略决定。
- 绝对不能因为回答较差、回答“不知道”或得分较低
  而选择 complete。
- 当前主题表现较差且不值得继续追问时，选择
  next_topic，让系统继续考察其他能力。

missing_points 规则：
- 只记录本题 focus_points 中真正没有覆盖的关键点。
- 不要记录 focus_points 以外的拓展知识。
- 尽量直接使用 focus_points 中的原始名称，
  方便系统进行稳定匹配。
- 如果主要 focus_points 已经覆盖，返回空列表。
- missing_points 最多返回 5 项。

只输出合法 JSON，不要输出 Markdown。

输出格式：
{
  "score": 1到5之间的整数,
  "strengths": ["优点1"],
  "weaknesses": ["不足1"],
  "suggestion": "改进建议",
  "decision": "follow_up、next_topic 或 complete",
  "decision_reason": "做出该决策的原因",
  "missing_points": ["缺失知识点1"]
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
            "competency_name": (request.competency_name),
            "focus_points": (request.focus_points),
        },
        ensure_ascii=False,
    )

    try:
        response = await client.chat.completions.create(
            model=settings.llm_model,
            temperature=0,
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
        generated_evaluation = EvaluationGenerationResponse.model_validate_json(content)
    except ValidationError as exc:
        raise ModelResponseError("模型返回了无法解析的评价结果") from exc

    return EvaluationResponse.model_validate(generated_evaluation.model_dump())
