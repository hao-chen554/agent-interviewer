import json
from collections.abc import Iterator
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi.testclient import TestClient

from app.api.dependencies import get_llm_client
from app.core.config import Settings, get_settings
from app.main import app


@pytest.fixture
def api_client() -> Iterator[tuple[TestClient, MagicMock]]:
    settings = Settings(
        llm_api_key="test-secret-key",
        llm_base_url="https://api.deepseek.com",
        llm_model="deepseek-v4-flash",
    )

    message = MagicMock()
    message.content = json.dumps(
        {
            "score": 4,
            "strengths": ["准确说明了列表和元组的可变性差异"],
            "weaknesses": ["没有说明两者的适用场景"],
            "suggestion": ("可以补充性能特点和实际使用场景"),
            "decision": "next_topic",
            "decision_reason": ("回答已经覆盖当前问题的核心内容"),
            "missing_points": [],
        },
        ensure_ascii=False,
    )

    choice = MagicMock()
    choice.message = message

    model_response = MagicMock()
    model_response.choices = [choice]

    fake_llm_client = MagicMock()
    fake_llm_client.chat.completions.create = AsyncMock(
        return_value=model_response,
    )

    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_llm_client] = lambda: fake_llm_client

    try:
        with TestClient(app) as client:
            yield client, message
    finally:
        app.dependency_overrides.clear()


def test_evaluate_answer_returns_structured_response(
    api_client: TestClient,
) -> None:
    client, _message = api_client
    response = client.post(
        "/api/v1/evaluations",
        json={
            "question": "请解释 Python 中列表和元组的区别",
            "answer": "列表可以修改，元组不能修改。",
        },
    )

    assert response.status_code == 200

    response_data = response.json()

    assert response_data["score"] == 4
    assert isinstance(response_data["strengths"], list)
    assert isinstance(response_data["weaknesses"], list)
    assert isinstance(response_data["suggestion"], str)
    assert response_data["decision"] == "next_topic"
    assert isinstance(
        response_data["decision_reason"],
        str,
    )
    assert response_data["missing_points"] == []


def test_evaluate_answer_rejects_empty_answer(
    api_client: TestClient,
) -> None:
    client, _message = api_client
    response = client.post(
        "/api/v1/evaluations",
        json={
            "question": "请解释 Python 中列表和元组的区别",
            "answer": "",
        },
    )

    assert response.status_code == 422


def test_evaluate_answer_handles_invalid_model_response(
    api_client: tuple[TestClient, MagicMock],
) -> None:
    client, message = api_client
    message.content = "这不是合法的 JSON"

    response = client.post(
        "/api/v1/evaluations",
        json={
            "question": "请解释 Python 中列表和元组的区别",
            "answer": "列表可以修改，元组不能修改。",
        },
    )

    assert response.status_code == 502
    assert response.json() == {"detail": "模型返回了无法解析的评价结果"}
