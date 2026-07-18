from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_evaluate_answer_returns_structured_response() -> None:
    response = client.post(
        "/api/v1/evaluations",
        json={
            "question": "请解释 Python 中列表和元组的区别",
            "answer": "列表可以修改，元组不能修改。",
        },
    )

    assert response.status_code == 200

    response_data = response.json()

    assert response_data["score"] == 3
    assert isinstance(response_data["strengths"], list)
    assert isinstance(response_data["weaknesses"], list)
    assert isinstance(response_data["suggestion"], str)


def test_evaluate_answer_rejects_empty_answer() -> None:
    response = client.post(
        "/api/v1/evaluations",
        json={
            "question": "请解释 Python 中列表和元组的区别",
            "answer": "",
        },
    )

    assert response.status_code == 422
