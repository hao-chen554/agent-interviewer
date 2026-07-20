import json

from openai import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    AsyncOpenAI,
)
from pydantic import ValidationError

from app.core.config import Settings
from app.core.exceptions import (
    ModelResponseError,
    ModelServiceError,
)
from app.schemas.interview import InterviewSession
from app.schemas.planning import (
    InterviewCompetency,
    InterviewPlan,
    InterviewPlanGenerationResponse,
)


SYSTEM_PROMPT = """
你是一名资深计算机技术面试官和面试规划专家。

你的任务是根据候选人的目标岗位、面试难度和题目总数，
制定一份结构化的技术面试计划。

要求：
1. 能力维度必须与目标岗位相关。
2. 高优先级能力应该分配更多题目。
3. 所有能力的 target_questions 之和，
   必须等于用户指定的 question_count。
4. 每个能力包含 1 到 5 个具体知识点。
5. 不要生成具体面试题。
6. 不要生成 competency_id、completed_questions、
   average_score 或 confidence。
7. 只输出合法 JSON，不要输出 Markdown。

输出格式：
{
  "strategy": "本场面试的整体策略",
  "competencies": [
    {
      "name": "能力名称",
      "description": "具体考察目标",
      "focus_points": ["知识点1", "知识点2"],
      "priority": 1到5之间的整数,
      "target_questions": 正整数
    }
  ]
}
""".strip()


async def generate_interview_plan(
    session: InterviewSession,
    client: AsyncOpenAI,
    settings: Settings,
) -> InterviewPlan:
    user_content = json.dumps(
        {
            "target_position": (session.target_position),
            "difficulty": (session.difficulty.value),
            "question_count": (session.question_count),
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
            max_tokens=1200,
            extra_body={
                "thinking": {
                    "type": "disabled",
                },
            },
        )
    except APITimeoutError as exc:
        raise ModelServiceError("生成面试计划时模型请求超时") from exc
    except APIConnectionError as exc:
        raise ModelServiceError("生成面试计划时无法连接模型服务") from exc
    except APIStatusError as exc:
        raise ModelServiceError(
            f"生成面试计划失败，状态码为 {exc.status_code}"
        ) from exc

    if not response.choices:
        raise ModelResponseError("模型没有返回面试计划")

    content = response.choices[0].message.content

    if not content:
        raise ModelResponseError("模型返回了空的面试计划")

    try:
        generated_plan = InterviewPlanGenerationResponse.model_validate_json(content)
    except ValidationError as exc:
        raise ModelResponseError("模型返回了无法解析的面试计划") from exc

    planned_question_count = sum(
        competency.target_questions for competency in generated_plan.competencies
    )

    if planned_question_count != session.question_count:
        raise ModelResponseError("面试计划的题目总数与用户设置不一致")

    competencies = [
        InterviewCompetency.model_validate(competency.model_dump())
        for competency in generated_plan.competencies
    ]

    current_competency = max(
        competencies,
        key=lambda competency: competency.priority,
    )

    return InterviewPlan(
        strategy=generated_plan.strategy,
        competencies=competencies,
        current_competency_id=(current_competency.competency_id),
    )
