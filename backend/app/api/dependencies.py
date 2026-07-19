from collections.abc import AsyncIterator
from typing import Annotated
from langgraph.checkpoint.postgres.aio import (
    AsyncPostgresSaver,
)
from langgraph.graph.state import CompiledStateGraph
from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool

from app.core.config import Settings
from app.workflows.interview_graph import (
    build_interview_graph,
)
from fastapi import Depends, Request
from openai import AsyncOpenAI
from sqlalchemy.ext.asyncio import AsyncSession

from app.clients.llm import create_llm_client
from app.core.config import get_settings
from app.db.session import get_database_session
from app.repositories.interview_repository import InterviewRepository
from app.repositories.sqlalchemy_interview_repository import (
    SQLAlchemyInterviewRepository,
)


async def get_llm_client() -> AsyncIterator[AsyncOpenAI]:
    settings = get_settings()
    client = create_llm_client(settings)

    try:
        yield client
    finally:
        await client.close()


def get_interview_repository(
    database_session: Annotated[
        AsyncSession,
        Depends(get_database_session),
    ],
) -> InterviewRepository:
    return SQLAlchemyInterviewRepository(database_session)


async def get_interview_graph(
    request: Request,
    settings: Annotated[
        Settings,
        Depends(get_settings),
    ],
) -> CompiledStateGraph:
    graph = request.app.state.interview_graph

    if graph is not None:
        return graph

    async with request.app.state.interview_graph_lock:
        graph = request.app.state.interview_graph

        if graph is not None:
            return graph

        checkpoint_pool = AsyncConnectionPool(
            conninfo=settings.checkpoint_database_url,
            kwargs={
                "autocommit": True,
                "prepare_threshold": 0,
                "row_factory": dict_row,
            },
            min_size=1,
            max_size=10,
            open=False,
        )

        try:
            await checkpoint_pool.open(wait=True)

            checkpointer = AsyncPostgresSaver(
                checkpoint_pool,
            )
            await checkpointer.setup()

            graph = build_interview_graph(
                checkpointer=checkpointer,
            )
        except Exception:
            await checkpoint_pool.close()
            raise

        request.app.state.checkpoint_pool = checkpoint_pool
        request.app.state.interview_graph = graph

        return graph
