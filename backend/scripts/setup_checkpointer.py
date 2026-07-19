import asyncio
from app.core.event_loop import create_selector_event_loop

from langgraph.checkpoint.postgres.aio import (
    AsyncPostgresSaver,
)

from app.core.config import get_settings


async def setup_checkpointer() -> None:
    settings = get_settings()

    async with AsyncPostgresSaver.from_conn_string(
        settings.checkpoint_database_url,
    ) as checkpointer:
        await checkpointer.setup()

    print("LangGraph checkpoint tables are ready.")


if __name__ == "__main__":
    asyncio.run(
        setup_checkpointer(),
        loop_factory=create_selector_event_loop,
    )
