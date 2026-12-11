"""LangGraph workflow definition connecting NLU, safety, outage check, RAG, and ticketing."""

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph

from agent import nodes
from agent.state import State

NODE_NAMES = (
    "understand",
    "safety",
    "missing",
    "check_outage",
    "escalate",
    "details",
    "history",
    "retrieve",
    "grade",
    "rewrite",
    "recommend",
    "make_ticket",
)

builder = StateGraph(State)
for name in NODE_NAMES:
    builder.add_node(name, getattr(nodes, name))


def route_or_wait(source: str, next_node):
    """End the turn whenever a node produces a user-facing reply; otherwise continue to next_node."""
    builder.add_conditional_edges(
        source,
        lambda state: END if state.get("reply") else next_node(state),
    )


builder.add_edge(START, "understand")
route_or_wait("understand", lambda _: "safety")
route_or_wait("safety", lambda _: "missing")
route_or_wait("missing", lambda _: "check_outage")
route_or_wait("check_outage", lambda _: "escalate")
route_or_wait("escalate", lambda s: "make_ticket" if s["want_ticket"] else "details")
route_or_wait("details", lambda _: "history")
route_or_wait("history", lambda _: "retrieve")
route_or_wait("retrieve", lambda _: "grade")
route_or_wait("grade", lambda s: "recommend" if s.get("retrieval_relevance") else "rewrite")
builder.add_edge("rewrite", "retrieve")
route_or_wait("recommend", lambda _: "make_ticket")  # Reached without reply when attempt limit is hit.
builder.add_edge("make_ticket", END)

graph = builder.compile(checkpointer=InMemorySaver())
