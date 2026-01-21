"""
LangGraph Agent Graph Definition.

Defines the agent workflow as a state machine using LangGraph.
"""

from langgraph.graph import END, StateGraph

from src.agent.debug import debug_log

from .state import AgentState
from .nodes.router import router_intent
from .nodes.chat import respond_chat
from .nodes.sql_generator import sql_generator
from .nodes.sql_validator import sql_validator
from .nodes.sql_executor import sql_executor


def route_by_intent(state: AgentState) -> str:
    """
    Conditional edge: route based on detected intent.

    Args:
        state: Current agent state with 'intent' field.

    Returns:
        Next node name: 'respond_chat' or 'data_path'.
    """
    intent = state.get("intent", "chat")
    debug_log("Routing by Intent", intent)

    if intent == "data":
        return "data_path"
    return "respond_chat"


def build_graph() -> StateGraph:
    """
    Build the LangGraph agent graph.

    Current structure:
        router_intent → [conditional]
            → respond_chat → END
            → sql_generator → sql_validator → sql_executor → END (TODO: add response synthesis)

    Returns:
        Compiled LangGraph StateGraph.
    """
    graph = StateGraph(AgentState)

    # Add nodes
    graph.add_node("router_intent", router_intent)
    graph.add_node("respond_chat", respond_chat)
    graph.add_node("sql_generator", sql_generator)
    graph.add_node("sql_validator", sql_validator)
    graph.add_node("sql_executor", sql_executor)

    # Set entry point
    graph.set_entry_point("router_intent")

    # Add conditional routing
    graph.add_conditional_edges(
        "router_intent",
        route_by_intent,
        {
            "respond_chat": "respond_chat",
            "data_path": "sql_generator",
        },
    )

    # Add terminal edges
    graph.add_edge("respond_chat", END)
    graph.add_edge("sql_generator", "sql_validator")
    graph.add_edge("sql_validator", "sql_executor")
    graph.add_edge("sql_executor", END)

    return graph


def get_agent():
    """
    Get a compiled agent instance.

    Returns:
        Compiled LangGraph agent.
    """
    graph = build_graph()
    return graph.compile()


# Export the compiled agent
agent = get_agent()
