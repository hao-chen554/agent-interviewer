import json

from openai import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    AsyncOpenAI,
)
from app.schemas.evaluation import (
    EvaluationDecision,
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

请根据岗位、难度、当前能力规划和上一轮评价，
生成一道技术面试题。

要求：
1. 一次只生成一道题。
2. 如果提供 current_competency，问题必须考察
   该能力及其 focus_points。
3. 如果 follow_up_context 不为 null，必须针对
   missing_points 生成追问。
4. 追问应该结合候选人的 previous_answer，
   不能只是重复 original_question。
5. 如果 follow_up_context 为 null，则生成当前
   能力下的一道普通新问题。
6. 不要重复 previous_questions 中的问题。
7. 不要在问题中给出答案。
8. 问题必须符合用户指定的难度。
9. 只输出合法 JSON，不要输出 Markdown。

输出格式：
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
    current_competency = None

    if session.plan is not None and session.plan.current_competency_id is not None:
        current_competency = next(
            (
                competency
                for competency in session.plan.competencies
                if competency.competency_id == (session.plan.current_competency_id)
            ),
            None,
        )
    current_competency_payload = (
        {
            "name": current_competency.name,
            "description": (current_competency.description),
            "focus_points": (current_competency.focus_points),
            "priority": (current_competency.priority),
        }
        if current_competency is not None
        else None
    )

    follow_up_context = None

    if session.turns:
        latest_turn = session.turns[-1]

        if latest_turn.routing_decision == EvaluationDecision.FOLLOW_UP:
            follow_up_context = {
                "original_question": (latest_turn.question.content),
                "previous_answer": (latest_turn.answer),
                "missing_points": (latest_turn.evaluation.missing_points),
                "decision_reason": (latest_turn.routing_reason),
            }

    user_content = json.dumps(
        {
            "target_position": (session.target_position),
            "difficulty": (session.difficulty.value),
            "current_competency": (current_competency_payload),
            "previous_questions": [turn.question.content for turn in session.turns],
            "follow_up_context": follow_up_context,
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
        competency_id=(
            current_competency.competency_id if current_competency is not None else None
        ),
        content=generated_question.content,
        topic=generated_question.topic,
    )
