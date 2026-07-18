import asyncio

from app.clients.llm import create_llm_client
from app.core.config import Settings


def test_create_llm_client() -> None:
    settings = Settings(
        llm_model="deepseek-v4-flash",
        llm_api_key="test-secret-key",
        llm_base_url="https://api.deepseek.com",
    )

    client = create_llm_client(settings)

    assert str(client.base_url).rstrip("/") == "https://api.deepseek.com"

    asyncio.run(client.close())
