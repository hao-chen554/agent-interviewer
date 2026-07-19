import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from psycopg_pool import AsyncConnectionPool


@asynccontextmanager
async def lifespan(
    app: FastAPI,
) -> AsyncIterator[None]:
    app.state.interview_graph = None
    app.state.checkpoint_pool = None
    app.state.interview_graph_lock = asyncio.Lock()

    try:
        yield
    finally:
        checkpoint_pool: AsyncConnectionPool | None = (
            app.state.checkpoint_pool
        )

        if checkpoint_pool is not None:
            await checkpoint_pool.close()