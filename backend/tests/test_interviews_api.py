from collections.abc import Iterator
from uuid import UUID
import json
from app.api.dependencies import (
    get_interview_graph,
    get_interview_repository,
    get_llm_client,
)
from unittest.mock import AsyncMock, MagicMock
from app.core.config import Settings, get_settings
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.repositories.interview_repository import (
    InMemoryInterviewRepository,
)
from app.workflows.interview_graph import interview_graph


def create_model_response(
    payload: dict[str, object],
) -> MagicMock:
    message = MagicMock()
    message.content = json.dumps(
        payload,
        ensure_ascii=False,
    )

    choice = MagicMock()
    choice.message = message

    response = MagicMock()
    response.choices = [choice]

    return response


@pytest.fixture
def api_client() -> Iterator[TestClient]:
    repository = InMemoryInterviewRepository()
    settings = Settings(
        llm_api_key="test-secret-key",
        llm_base_url="https://api.deepseek.com",
        llm_model="deepseek-v4-flash",
    )

    question_payloads = [
        {
            "content": "请解释 Python 中的异步编程模型。",
            "topic": "Python 异步编程",
        },
        {
            "content": "请说明 Agent 中工具调用的基本流程。",
            "topic": "Agent 工具调用",
        },
    ]
    question_index = 0

    async def fake_create(**kwargs):
        nonlocal question_index

        messages = kwargs["messages"]
        system_content = messages[0]["content"]

        if '"competencies"' in system_content:
            request_payload = json.loads(messages[1]["content"])

            return create_model_response(
                {
                    "strategy": ("优先考察 Agent 核心能力"),
                    "competencies": [
                        {
                            "name": "Agent 工作流设计",
                            "description": ("考察 Agent 工作流能力"),
                            "focus_points": [
                                "状态建模",
                                "条件路由",
                            ],
                            "priority": 5,
                            "target_questions": (request_payload["question_count"]),
                        }
                    ],
                }
            )

        if '"score"' in system_content:
            return create_model_response(
                {
                    "score": 4,
                    "strengths": ["回答抓住了核心概念"],
                    "weaknesses": ["缺少更具体的案例"],
                    "suggestion": "建议补充实际项目中的使用案例",
                    "decision": "next_topic",
                    "decision_reason": ("回答已经覆盖当前问题的核心内容"),
                    "missing_points": [],
                }
            )

        payload_index = min(
            question_index,
            len(question_payloads) - 1,
        )
        payload = question_payloads[payload_index]
        question_index += 1

        return create_model_response(payload)

    fake_llm_client = MagicMock()
    fake_llm_client.chat.completions.create = AsyncMock(
        side_effect=fake_create,
    )

    app.dependency_overrides[get_interview_repository] = lambda: repository
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_llm_client] = lambda: fake_llm_client
    app.dependency_overrides[get_interview_graph] = lambda: interview_graph

    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.clear()


def test_create_interview(api_client: TestClient) -> None:
    response = api_client.post(
        "/api/v1/interviews",
        json={
            "target_position": "Python Agent 开发实习生",
            "difficulty": "medium",
            "question_count": 5,
        },
    )

    assert response.status_code == 201

    response_data = response.json()

    assert UUID(response_data["session_id"])
    assert response_data["target_position"] == "Python Agent 开发实习生"
    assert response_data["difficulty"] == "medium"
    assert response_data["question_count"] == 5
    assert response_data["status"] == "created"
    assert response_data["current_question"] is None
    assert response_data["turns"] == []


def test_list_interviews(
    api_client: TestClient,
) -> None:
    first_response = api_client.post(
        "/api/v1/interviews",
        json={
            "target_position": "Python Agent 开发实习生",
            "difficulty": "medium",
            "question_count": 5,
        },
    )

    second_response = api_client.post(
        "/api/v1/interviews",
        json={
            "target_position": "LLM 应用开发实习生",
            "difficulty": "hard",
            "question_count": 3,
        },
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 201

    response = api_client.get(
        "/api/v1/interviews",
        params={"limit": 1},
    )

    assert response.status_code == 200

    response_data = response.json()

    assert len(response_data) == 1
    assert response_data[0]["session_id"] in {
        first_response.json()["session_id"],
        second_response.json()["session_id"],
    }


def test_list_interviews_rejects_invalid_limit(
    api_client: TestClient,
) -> None:
    response = api_client.get(
        "/api/v1/interviews",
        params={"limit": 0},
    )

    assert response.status_code == 422


def test_create_interview_rejects_invalid_question_count(
    api_client: TestClient,
) -> None:
    response = api_client.post(
        "/api/v1/interviews",
        json={
            "target_position": "Python Agent 开发实习生",
            "difficulty": "medium",
            "question_count": 0,
        },
    )

    assert response.status_code == 422


def test_list_interviews_supports_offset(
    api_client: TestClient,
) -> None:
    for position in [
        "Python Agent 开发实习生",
        "LLM 应用开发实习生",
        "AI 平台开发实习生",
    ]:
        create_response = api_client.post(
            "/api/v1/interviews",
            json={
                "target_position": position,
                "difficulty": "medium",
                "question_count": 5,
            },
        )

        assert create_response.status_code == 201

    all_response = api_client.get(
        "/api/v1/interviews",
        params={
            "limit": 3,
            "offset": 0,
        },
    )

    page_response = api_client.get(
        "/api/v1/interviews",
        params={
            "limit": 1,
            "offset": 1,
        },
    )

    assert all_response.status_code == 200
    assert page_response.status_code == 200

    all_sessions = all_response.json()
    page_sessions = page_response.json()

    assert len(all_sessions) == 3
    assert len(page_sessions) == 1
    assert page_sessions[0] == all_sessions[1]


def test_list_interviews_rejects_invalid_offset(
    api_client: TestClient,
) -> None:
    response = api_client.get(
        "/api/v1/interviews",
        params={
            "limit": 10,
            "offset": -1,
        },
    )

    assert response.status_code == 422


def test_get_interview(api_client: TestClient) -> None:
    create_response = api_client.post(
        "/api/v1/interviews",
        json={
            "target_position": "Python Agent 开发实习生",
            "difficulty": "medium",
            "question_count": 5,
        },
    )

    assert create_response.status_code == 201

    created_session = create_response.json()
    session_id = created_session["session_id"]

    get_response = api_client.get(f"/api/v1/interviews/{session_id}")

    assert get_response.status_code == 200
    assert get_response.json() == created_session


def test_get_missing_interview_returns_404(
    api_client: TestClient,
) -> None:
    missing_session_id = "550e8400-e29b-41d4-a716-446655440000"

    response = api_client.get(f"/api/v1/interviews/{missing_session_id}")

    assert response.status_code == 404
    assert response.json() == {"detail": "面试会话不存在"}


def test_get_interview_rejects_invalid_session_id(
    api_client: TestClient,
) -> None:
    response = api_client.get("/api/v1/interviews/not-a-valid-uuid")

    assert response.status_code == 422


def test_start_interview_generates_first_question(
    api_client: TestClient,
) -> None:
    create_response = api_client.post(
        "/api/v1/interviews",
        json={
            "target_position": "Python Agent 开发实习生",
            "difficulty": "medium",
            "question_count": 5,
        },
    )

    session_id = create_response.json()["session_id"]

    start_response = api_client.post(f"/api/v1/interviews/{session_id}/start")

    assert start_response.status_code == 200

    response_data = start_response.json()

    assert response_data["status"] == "in_progress"
    assert response_data["current_question"] is not None
    assert (
        response_data["current_question"]["content"]
        == "请解释 Python 中的异步编程模型。"
    )
    assert response_data["current_question"]["topic"] == "Python 异步编程"
    assert response_data["turns"] == []


def test_start_missing_interview_returns_404(
    api_client: TestClient,
) -> None:
    missing_session_id = "550e8400-e29b-41d4-a716-446655440000"

    response = api_client.post(f"/api/v1/interviews/{missing_session_id}/start")

    assert response.status_code == 404


def test_start_interview_twice_returns_409(
    api_client: TestClient,
) -> None:
    create_response = api_client.post(
        "/api/v1/interviews",
        json={
            "target_position": "Python Agent 开发实习生",
        },
    )

    session_id = create_response.json()["session_id"]

    first_response = api_client.post(f"/api/v1/interviews/{session_id}/start")
    second_response = api_client.post(f"/api/v1/interviews/{session_id}/start")

    assert first_response.status_code == 200
    assert second_response.status_code == 409
    assert second_response.json() == {"detail": "面试已经开始或完成"}


def test_submit_answer_saves_turn_and_generates_next_question(
    api_client: TestClient,
) -> None:
    create_response = api_client.post(
        "/api/v1/interviews",
        json={
            "target_position": "Python Agent 开发实习生",
            "question_count": 2,
        },
    )
    session_id = create_response.json()["session_id"]

    api_client.post(f"/api/v1/interviews/{session_id}/start")

    answer_response = api_client.post(
        f"/api/v1/interviews/{session_id}/answers",
        json={
            "answer": "异步编程允许程序等待 IO 时执行其他任务。",
        },
    )

    assert answer_response.status_code == 200

    response_data = answer_response.json()

    assert response_data["status"] == "in_progress"
    assert len(response_data["turns"]) == 1
    assert (
        response_data["turns"][0]["answer"]
        == "异步编程允许程序等待 IO 时执行其他任务。"
    )
    assert response_data["turns"][0]["evaluation"]["score"] == 4
    assert response_data["current_question"] is not None
    assert (
        response_data["current_question"]["content"]
        == "请说明 Agent 中工具调用的基本流程。"
    )


def test_submit_final_answer_completes_interview(
    api_client: TestClient,
) -> None:
    create_response = api_client.post(
        "/api/v1/interviews",
        json={
            "target_position": "Python Agent 开发实习生",
            "question_count": 1,
        },
    )
    session_id = create_response.json()["session_id"]

    api_client.post(f"/api/v1/interviews/{session_id}/start")

    answer_response = api_client.post(
        f"/api/v1/interviews/{session_id}/answers",
        json={
            "answer": "异步编程适合处理大量 IO 等待任务。",
        },
    )

    assert answer_response.status_code == 200

    response_data = answer_response.json()

    assert response_data["status"] == "completed"
    assert response_data["current_question"] is None
    assert len(response_data["turns"]) == 1


def test_submit_answer_before_start_returns_409(
    api_client: TestClient,
) -> None:
    create_response = api_client.post(
        "/api/v1/interviews",
        json={
            "target_position": "Python Agent 开发实习生",
        },
    )
    session_id = create_response.json()["session_id"]

    response = api_client.post(
        f"/api/v1/interviews/{session_id}/answers",
        json={
            "answer": "这是一个尚未开始的面试。",
        },
    )

    assert response.status_code == 409
    assert response.json() == {"detail": "面试尚未开始或已经完成"}


def test_submit_empty_answer_returns_422(
    api_client: TestClient,
) -> None:
    create_response = api_client.post(
        "/api/v1/interviews",
        json={
            "target_position": "Python Agent 开发实习生",
        },
    )
    session_id = create_response.json()["session_id"]

    api_client.post(f"/api/v1/interviews/{session_id}/start")

    response = api_client.post(
        f"/api/v1/interviews/{session_id}/answers",
        json={
            "answer": "",
        },
    )

    assert response.status_code == 422


def test_get_completed_interview_report(
    api_client: TestClient,
) -> None:
    create_response = api_client.post(
        "/api/v1/interviews",
        json={
            "target_position": "Python Agent 开发实习生",
            "difficulty": "medium",
            "question_count": 1,
        },
    )
    session_id = create_response.json()["session_id"]

    api_client.post(f"/api/v1/interviews/{session_id}/start")

    api_client.post(
        f"/api/v1/interviews/{session_id}/answers",
        json={
            "answer": "异步编程允许程序在等待 IO 时执行其他任务。",
        },
    )

    report_response = api_client.get(f"/api/v1/interviews/{session_id}/report")

    assert report_response.status_code == 200

    report = report_response.json()

    assert report["session_id"] == session_id
    assert report["target_position"] == "Python Agent 开发实习生"
    assert report["difficulty"] == "medium"
    assert report["overall_score"] == 4.0
    assert report["planned_questions"] == 1
    assert report["completed_questions"] == 1
    assert report["strengths"] == ["回答抓住了核心概念"]
    assert report["weaknesses"] == ["缺少更具体的案例"]
    assert report["suggestions"] == ["建议补充实际项目中的使用案例"]
    assert len(report["turns"]) == 1

    turn_report = report["turns"][0]

    assert turn_report["model_decision"] == "next_topic"

    assert isinstance(
        turn_report["model_decision_reason"],
        str,
    )

    assert turn_report["routing_decision"] == "complete"

    assert turn_report["routing_reason"]

    assert turn_report["missing_points"] == []

    assert turn_report["competency_id"] is not None


def test_get_report_before_completion_returns_409(
    api_client: TestClient,
) -> None:
    create_response = api_client.post(
        "/api/v1/interviews",
        json={
            "target_position": "Python Agent 开发实习生",
            "question_count": 2,
        },
    )
    session_id = create_response.json()["session_id"]

    api_client.post(f"/api/v1/interviews/{session_id}/start")

    response = api_client.get(f"/api/v1/interviews/{session_id}/report")

    assert response.status_code == 409
    assert response.json() == {"detail": "面试尚未完成"}


def test_get_missing_interview_report_returns_404(
    api_client: TestClient,
) -> None:
    missing_session_id = "550e8400-e29b-41d4-a716-446655440000"

    response = api_client.get(f"/api/v1/interviews/{missing_session_id}/report")

    assert response.status_code == 404


def test_get_workflow_state_before_start(
    api_client: TestClient,
) -> None:
    create_response = api_client.post(
        "/api/v1/interviews",
        json={
            "target_position": "Python Agent 开发实习生",
        },
    )

    session_id = create_response.json()["session_id"]

    response = api_client.get(f"/api/v1/interviews/{session_id}/workflow-state")

    assert response.status_code == 200

    response_data = response.json()

    assert response_data["session_id"] == session_id
    assert response_data["latest"] is None
    assert response_data["history"] == []


def test_get_workflow_state_after_start(
    api_client: TestClient,
) -> None:
    create_response = api_client.post(
        "/api/v1/interviews",
        json={
            "target_position": "Python Agent 开发实习生",
        },
    )

    session_id = create_response.json()["session_id"]

    start_response = api_client.post(f"/api/v1/interviews/{session_id}/start")

    assert start_response.status_code == 200

    response = api_client.get(f"/api/v1/interviews/{session_id}/workflow-state")

    assert response.status_code == 200

    response_data = response.json()

    assert response_data["latest"] is not None
    assert len(response_data["history"]) > 0
    assert (
        response_data["latest"]["checkpoint_id"]
        == response_data["history"][0]["checkpoint_id"]
    )
    assert response_data["latest"]["interview_status"] == "in_progress"


def test_get_missing_workflow_state_returns_404(
    api_client: TestClient,
) -> None:
    missing_session_id = "550e8400-e29b-41d4-a716-446655440000"

    response = api_client.get(
        (f"/api/v1/interviews/{missing_session_id}/workflow-state")
    )

    assert response.status_code == 404


def test_workflow_state_rejects_invalid_limit(
    api_client: TestClient,
) -> None:
    create_response = api_client.post(
        "/api/v1/interviews",
        json={
            "target_position": "Python Agent 开发实习生",
        },
    )

    session_id = create_response.json()["session_id"]

    response = api_client.get(
        (f"/api/v1/interviews/{session_id}/workflow-state?history_limit=0")
    )

    assert response.status_code == 422


def test_stream_answer_emits_workflow_events(
    api_client: TestClient,
) -> None:
    create_response = api_client.post(
        "/api/v1/interviews",
        json={
            "target_position": "Python Agent 开发实习生",
            "question_count": 2,
        },
    )

    session_id = create_response.json()["session_id"]

    start_response = api_client.post(f"/api/v1/interviews/{session_id}/start")

    assert start_response.status_code == 200

    with api_client.stream(
        "POST",
        f"/api/v1/interviews/{session_id}/answers/stream",
        json={
            "answer": "异步编程允许程序在等待 IO 时执行其他任务。",
        },
    ) as response:
        response_body = "".join(response.iter_text())

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    assert "event: workflow_started" in response_body
    assert "event: node_completed" in response_body
    assert "event: workflow_completed" in response_body
    assert "event: workflow_error" not in response_body

    get_response = api_client.get(f"/api/v1/interviews/{session_id}")

    assert get_response.status_code == 200
    assert len(get_response.json()["turns"]) == 1


def test_stream_answer_before_start_returns_409(
    api_client: TestClient,
) -> None:
    create_response = api_client.post(
        "/api/v1/interviews",
        json={
            "target_position": "Python Agent 开发实习生",
        },
    )

    session_id = create_response.json()["session_id"]

    response = api_client.post(
        f"/api/v1/interviews/{session_id}/answers/stream",
        json={
            "answer": "这是尚未开始的回答。",
        },
    )

    assert response.status_code == 409


def test_stream_answer_for_missing_session_returns_404(
    api_client: TestClient,
) -> None:
    missing_session_id = "550e8400-e29b-41d4-a716-446655440000"

    response = api_client.post(
        (f"/api/v1/interviews/{missing_session_id}/answers/stream"),
        json={
            "answer": "这是一个回答。",
        },
    )

    assert response.status_code == 404
