from typing import TypedDict

from langgraph.graph import END, StateGraph

from agents import benchmark_agent, classifier, health_agent, portfolio_agent, risk_agent, sector_agent


class AssistantState(TypedDict):
    query: str
    analytics: dict
    query_type: str
    response: str


def classify_node(state):
    state["query_type"] = classifier.classify_query(state["query"])
    return state


def risk_node(state):
    state["response"] = risk_agent.run(state["analytics"])
    return state


def health_node(state):
    state["response"] = health_agent.run(state["analytics"])
    return state


def sector_node(state):
    state["response"] = sector_agent.run(state["analytics"])
    return state


def benchmark_node(state):
    state["response"] = benchmark_agent.run(state["analytics"])
    return state


def portfolio_node(state):
    state["response"] = portfolio_agent.run(state["analytics"])
    return state


def _build_graph():
    """Build the assistant graph: classify -> route to one agent -> END.

    No memory, no tool calling, no human-in-the-loop - each question is
    answered independently from the current portfolio's analytics.
    """
    builder = StateGraph(AssistantState)
    builder.add_node("classify", classify_node)
    builder.add_node("risk", risk_node)
    builder.add_node("health", health_node)
    builder.add_node("sector", sector_node)
    builder.add_node("benchmark", benchmark_node)
    builder.add_node("portfolio", portfolio_node)

    builder.set_entry_point("classify")
    builder.add_conditional_edges(
        "classify",
        lambda state: state["query_type"],
        {
            "risk": "risk",
            "health": "health",
            "sector": "sector",
            "benchmark": "benchmark",
            "portfolio": "portfolio",
        },
    )
    for node in ["risk", "health", "sector", "benchmark", "portfolio"]:
        builder.add_edge(node, END)

    return builder.compile()


_compiled_graph = _build_graph()


def run_assistant(query, analytics):
    """Classify the question and route it to the matching agent, returning
    its plain English response."""
    result = _compiled_graph.invoke(
        {"query": query, "analytics": analytics, "query_type": "", "response": ""}
    )
    return result["response"]
