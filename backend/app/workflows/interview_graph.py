from typing import Literal, TypedDict

from langgraph.graph import END, START, StateGraph

from app.schemas.interview import InterviewSession, InterviewStatus


NextAction = Literal[
    "generate_question",
    "wait_for_answer",
    "evaluate_answer",
    "complete",
]


class InterviewGraphState(TypedDict, total=False):
    session: InterviewSession
    answer: str
    next_action: NextAction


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

    answer = state.get("answer")

    if answer:
        return {
            "next_action": "evaluate_answer",
        }

    return {
        "next_action": "wait_for_answer",
    }


def build_interview_graph():
    builder = StateGraph(InterviewGraphState)

    builder.add_node(
        "decide_next_action",
        decide_next_action,
    )

    builder.add_edge(
        START,
        "decide_next_action",
    )
    builder.add_edge(
        "decide_next_action",
        END,
    )

    return builder.compile()


interview_graph = build_interview_graph()
