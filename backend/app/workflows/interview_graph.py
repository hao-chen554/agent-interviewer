from dataclasses import dataclass
from typing import Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.runtime import Runtime
from openai import AsyncOpenAI
from langgraph.checkpoint.memory import InMemorySaver
from app.core.config import Settings
from app.schemas.evaluation import EvaluationRequest
from app.schemas.interview import (
    InterviewSession,
    InterviewStatus,
    InterviewTurn,
)
from app.services.evaluation_service import evaluate_answer_with_llm
from app.services.question_service import generate_interview_question
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph.state import CompiledStateGraph

NextAction = Literal[
    "generate_question",
    "wait_for_answer",
    "evaluate_answer",
    "complete",
]

AfterEvaluationAction = Literal[
    "generate_question",
    "complete",
]


class InterviewGraphState(TypedDict, total=False):
    session: InterviewSession
    answer: str
    next_action: NextAction


@dataclass
class InterviewGraphContext:
    client: AsyncOpenAI
    settings: Settings


def decide_next_action(
    state: InterviewGraphState,
) -> dict[str, NextAction]:
    session = state["session"]

    if session.status == InterviewStatus.CREATED:
        return {
            "next_action": "generate_question",
        }

    if session.status == InterviewStatus.COMPLETED:
        return {
            "next_action": "complete",
        }

    if state.get("answer"):
        return {
            "next_action": "evaluate_answer",
        }

    return {
        "next_action": "wait_for_answer",
    }


def route_next_action(
    state: InterviewGraphState,
) -> NextAction:
    return state["next_action"]


async def generate_question_node(
    state: InterviewGraphState,
    runtime: Runtime[InterviewGraphContext],
) -> dict[str, InterviewSession]:
    session = state["session"].model_copy(deep=True)

    question = await generate_interview_question(
        session=session,
        client=runtime.context.client,
        settings=runtime.context.settings,
    )

    session.current_question = question
    session.status = InterviewStatus.IN_PROGRESS

    return {
        "session": session,
    }


async def evaluate_answer_node(
    state: InterviewGraphState,
    runtime: Runtime[InterviewGraphContext],
) -> dict[str, InterviewSession]:
    session = state["session"].model_copy(deep=True)
    answer = state.get("answer")

    if not answer:
        raise ValueError("评价回答时缺少候选人答案")

    if session.current_question is None:
        raise ValueError("评价回答时没有当前问题")

    current_question = session.current_question

    evaluation = await evaluate_answer_with_llm(
        request=EvaluationRequest(
            question=current_question.content,
            answer=answer,
        ),
        client=runtime.context.client,
        settings=runtime.context.settings,
    )

    session.turns.append(
        InterviewTurn(
            question=current_question,
            answer=answer,
            evaluation=evaluation,
        )
    )
    session.current_question = None

    if len(session.turns) >= session.question_count:
        session.status = InterviewStatus.COMPLETED

    return {
        "session": session,
    }


def route_after_evaluation(
    state: InterviewGraphState,
) -> AfterEvaluationAction:
    session = state["session"]

    if session.status == InterviewStatus.COMPLETED:
        return "complete"

    return "generate_question"


def build_interview_graph(
    checkpointer: BaseCheckpointSaver | None = None,
) -> CompiledStateGraph:
    builder = StateGraph(
        InterviewGraphState,
        context_schema=InterviewGraphContext,
    )

    builder.add_node(
        "decide_next_action",
        decide_next_action,
    )
    builder.add_node(
        "generate_question",
        generate_question_node,
    )
    builder.add_node(
        "evaluate_answer",
        evaluate_answer_node,
    )

    builder.add_edge(
        START,
        "decide_next_action",
    )

    builder.add_conditional_edges(
        "decide_next_action",
        route_next_action,
        {
            "generate_question": "generate_question",
            "evaluate_answer": "evaluate_answer",
            "wait_for_answer": END,
            "complete": END,
        },
    )

    builder.add_edge(
        "generate_question",
        END,
    )

    builder.add_conditional_edges(
        "evaluate_answer",
        route_after_evaluation,
        {
            "generate_question": "generate_question",
            "complete": END,
        },
    )

    return builder.compile(checkpointer=checkpointer)


interview_graph = build_interview_graph(
    checkpointer=InMemorySaver(),
)
