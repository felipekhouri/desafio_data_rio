"""
LangGraph Agent Graph Definition.

Defines the agent workflow as a state machine using LangGraph.
"""

from langgraph.graph import END, StateGraph

from src.agent.debug import debug_log

from .state import AgentState
from .nodes.router import router_intent
from .nodes.sql_generator import sql_generator
from .nodes.sql_validator import sql_validator
from .nodes.sql_executor import sql_executor
from .nodes.response_synthesizer import response_synthesizer


def route_by_intent(state: AgentState) -> str:
    """
    Conditional edge: route based on detected intent.

    Args:
        state: Current agent state with 'intent' field.

    Returns:
        Next node name: END (for chat/ambiguous) or 'sql_generator' (for data).
    """
    intent = state.get("intent", "chat")
    debug_log("Routing by Intent", intent)

    if intent == "data":
        return "sql_generator"

    # For chat or ambiguous, router has already set response, so end
    return END


def route_after_executor(state: AgentState) -> str:
    """
    Conditional edge: route after SQL execution.

    If the query was a lookup, go back to sql_generator.
    Otherwise, proceed to response_synthesizer.

    Args:
        state: Current agent state with 'is_lookup' field.

    Returns:
        Next node name: 'sql_generator' (for lookup) or 'response_synthesizer' (for final).
    """
    is_lookup = state.get("is_lookup", False)

    if is_lookup:
        debug_log("Routing after Executor", "Lookup query - returning to sql_generator")
        return "sql_generator"

    debug_log("Routing after Executor", "Final query - proceeding to response_synthesizer")
    return "response_synthesizer"


def build_graph() -> StateGraph:
    """
    Build the LangGraph agent graph.

    Simplified structure:
        router_intent → [conditional]
            → END (if intent is 'chat' or 'ambiguous' - response already set)
            → sql_generator → sql_validator → sql_executor → response_synthesizer → END (if intent is 'data')

    Returns:
        Compiled LangGraph StateGraph.
    """
    graph = StateGraph(AgentState)

    # Add nodes
    graph.add_node("router_intent", router_intent)
    graph.add_node("sql_generator", sql_generator)
    graph.add_node("sql_validator", sql_validator)
    graph.add_node("sql_executor", sql_executor)
    graph.add_node("response_synthesizer", response_synthesizer)

    # Set entry point - router is the brain
    graph.set_entry_point("router_intent")

    # Router → conditional routing
    graph.add_conditional_edges(
        "router_intent",
        route_by_intent,
        {
            "sql_generator": "sql_generator",
            END: END,
        },
    )

    # Add data path edges
    graph.add_edge("sql_generator", "sql_validator")
    graph.add_edge("sql_validator", "sql_executor")

    # Conditional routing after executor (lookup or final)
    graph.add_conditional_edges(
        "sql_executor",
        route_after_executor,
        {
            "sql_generator": "sql_generator",
            "response_synthesizer": "response_synthesizer",
        },
    )

    graph.add_edge("response_synthesizer", END)

    return graph


def get_agent():
    """
    Get a compiled agent instance.

    Returns:
        Compiled LangGraph agent.
    """
    graph = build_graph()
    return graph.compile()


def visualize_graph() -> str:
    """
    Get Mermaid diagram of the agent graph.

    Returns:
        Mermaid diagram as string.
    """
    compiled_graph = get_agent()
    return compiled_graph.get_graph().draw_mermaid()


# Export the compiled agent
agent = get_agent()
