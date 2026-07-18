import asyncio

from app.clients.llm import create_llm_client
from app.core.config import get_settings


async def main() -> None:
    settings = get_settings()
    client = create_llm_client(settings)

    try:
        response = await client.chat.completions.create(
            model=settings.llm_model,
            messages=[
                {
                    "role": "system",
                    "content": "你是一个简洁的中文助手。",
                },
                {
                    "role": "user",
                    "content": "只回复：DeepSeek 连接成功",
                },
            ],
            max_tokens=50,
            extra_body={
                "thinking": {
                    "type": "disabled",
                },
            },
        )

        content = response.choices[0].message.content

        if content is None:
            raise RuntimeError("DeepSeek 返回了空内容")

        print("API 调用成功")
        print(f"模型：{settings.llm_model}")
        print(f"响应：{content}")
    finally:
        await client.close()


if __name__ == "__main__":
    asyncio.run(main())
