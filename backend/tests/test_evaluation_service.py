import asyncio
from unittest.mock import AsyncMock, MagicMock

from app.core.config import Settings
from app.schemas.evaluation import EvaluationRequest
from app.services.evaluation_service import evaluate_answer_with_llm


def test_evaluate_answer_with_llm_returns_valid_evaluation() -> None:
    settings = Settings(
        llm_api_key="test-secret-key",
        llm_base_url="https://api.deepseek.com",
        llm_model="deepseek-v4-flash",
    )

    request = EvaluationRequest(
        question="请解释 Python 中列表和元组的区别",
        answer="列表可以修改，元组不能修改。",
    )

    message = MagicMock()
    message.content = """
    {
      "score": 3,
      "strengths": ["指出了列表和元组在可变性上的区别"],
      "weaknesses": ["没有说明性能和使用场景"],
      "suggestion": "建议补充两者的性能差异和适用场景",
      "decision": "follow_up",
        "decision_reason": "回答缺少具体使用场景",
        "missing_points": ["性能差异", "适用场景"]
    }
    """

    choice = MagicMock()
    choice.message = message

    model_response = MagicMock()
    model_response.choices = [choice]

    client = MagicMock()
    client.chat.completions.create = AsyncMock(
        return_value=model_response,
    )

    result = asyncio.run(
        evaluate_answer_with_llm(
            request=request,
            client=client,
            settings=settings,
        )
    )

    assert result.score == 3
    assert result.strengths == ["指出了列表和元组在可变性上的区别"]
    assert result.weaknesses == ["没有说明性能和使用场景"]
    assert result.suggestion == "建议补充两者的性能差异和适用场景"
    assert result.decision.value == "follow_up"
    assert result.decision_reason == ("回答缺少具体使用场景")
    assert result.missing_points == [
        "性能差异",
        "适用场景",
    ]

    client.chat.completions.create.assert_awaited_once()

    request_arguments = client.chat.completions.create.await_args.kwargs

    assert request_arguments["temperature"] == 0
