from dataclasses import dataclass
from typing import Literal, TypedDict
from app.services.planning_service import (
    generate_interview_plan,
)
from app.services.planning_state_service import (
    record_competency_evaluation,
)
from langgraph.graph import END, START, StateGraph
from langgraph.runtime import Runtime
from openai import AsyncOpenAI
from langgraph.checkpoint.memory import InMemorySaver
from app.core.config import Settings
from app.schemas.evaluation import (
    EvaluationDecision,
    EvaluationRequest,
)
from app.services.evaluation_policy_service import (
    decide_evaluation_route,
)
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
    "plan_interview",
    "generate_question",
    "wait_for_answer",
    "evaluate_answer",
    "complete",
]

AfterEvaluationAction = Literal[
    "follow_up",
    "next_topic",
    "complete",
]


class InterviewGraphState(TypedDict, total=False):
    session: InterviewSession
    answer: str
    next_action: NextAction
    routing_decision: AfterEvaluationAction


@dataclass
class InterviewGraphContext:
    client: AsyncOpenAI
    settings: Settings


def decide_next_action(
    state: InterviewGraphState,
) -> dict[str, NextAction]:
    session = state["session"]

    if session.status == InterviewStatus.CREATED:
        if session.plan is None:
            return {
                "next_action": "plan_interview",
            }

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


async def plan_interview_node(
    state: InterviewGraphState,
    runtime: Runtime[InterviewGraphContext],
) -> dict[str, InterviewSession]:
    session = state["session"].model_copy(deep=True)

    if session.plan is None:
        session.plan = await generate_interview_plan(
            session=session,
            client=runtime.context.client,
            settings=runtime.context.settings,
        )

    return {
        "session": session,
    }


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
) -> dict[
    str,
    InterviewSession | AfterEvaluationAction,
]:
    session = state["session"].model_copy(deep=True)

    answer = state.get("answer")

    if not answer:
        raise ValueError("评价回答时缺少候选人答案")

    if session.current_question is None:
        raise ValueError("评价回答时没有当前问题")

    current_question = session.current_question

    current_competency = None

    if session.plan is not None and current_question.competency_id is not None:
        current_competency = next(
            (
                competency
                for competency in session.plan.competencies
                if competency.competency_id == (current_question.competency_id)
            ),
            None,
        )

    evaluation = await evaluate_answer_with_llm(
        request=EvaluationRequest(
            question=(current_question.content),
            answer=answer,
            competency_name=(
                current_competency.name if current_competency is not None else None
            ),
            focus_points=(
                current_competency.focus_points
                if current_competency is not None
                else []
            ),
        ),
        client=runtime.context.client,
        settings=runtime.context.settings,
    )

    if session.plan is not None and current_question.competency_id is not None:
        session.plan = record_competency_evaluation(
            plan=session.plan,
            competency_id=(current_question.competency_id),
            score=evaluation.score,
        )

    policy_result = decide_evaluation_route(
        evaluation=evaluation,
        plan=session.plan,
        answered_competency_id=(current_question.competency_id),
        completed_questions=(len(session.turns) + 1),
        question_count=(session.question_count),
    )

    if session.plan is not None:
        session.plan.current_competency_id = policy_result.next_competency_id

    session.turns.append(
        InterviewTurn(
            question=current_question,
            answer=answer,
            evaluation=evaluation,
            routing_decision=(policy_result.decision),
            routing_reason=(policy_result.reason),
        )
    )

    session.current_question = None

    routing_action: AfterEvaluationAction

    if policy_result.decision == EvaluationDecision.COMPLETE:
        session.status = InterviewStatus.COMPLETED
        routing_action = "complete"
    elif policy_result.decision == EvaluationDecision.FOLLOW_UP:
        routing_action = "follow_up"
    else:
        routing_action = "next_topic"

    return {
        "session": session,
        "routing_decision": routing_action,
    }


def route_after_evaluation(
    state: InterviewGraphState,
) -> AfterEvaluationAction:
    return state["routing_decision"]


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
        "plan_interview",
        plan_interview_node,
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
            "plan_interview": "plan_interview",
            "generate_question": ("generate_question"),
            "evaluate_answer": ("evaluate_answer"),
            "wait_for_answer": END,
            "complete": END,
        },
    )

    builder.add_edge(
        "plan_interview",
        "generate_question",
    )

    builder.add_edge(
        "generate_question",
        END,
    )

    builder.add_conditional_edges(
        "evaluate_answer",
        route_after_evaluation,
        {
            "follow_up": "generate_question",
            "next_topic": "generate_question",
            "complete": END,
        },
    )

    return builder.compile(checkpointer=checkpointer)


interview_graph = build_interview_graph(
    checkpointer=InMemorySaver(),
)
