from collections.abc import Iterator
from uuid import UUID

import pytest
from fastapi.testclient import TestClient

from app.api.dependencies import get_interview_repository
from app.main import app
from app.repositories.interview_repository import (
    InMemoryInterviewRepository,
)


@pytest.fixture
def api_client() -> Iterator[TestClient]:
    repository = InMemoryInterviewRepository()

    app.dependency_overrides[get_interview_repository] = lambda: repository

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
