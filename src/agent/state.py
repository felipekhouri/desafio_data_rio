"""
Agent State Definition.

Defines the TypedDict used to pass information between LangGraph nodes.
"""

from typing import Literal, TypedDict


class AgentState(TypedDict, total=False):
    """
    State passed through the LangGraph agent.

    All fields are optional (total=False) to allow incremental population.
    """

    # Input
    question: str
    """The user's original question."""

    # Intent routing
    intent: Literal["chat", "data"]
    """Detected intent: 'chat' for conversational, 'data' for SQL queries."""

    # SQL generation
    sql: str
    """Generated SQL query (if intent is 'data')."""

    needs_clarification: bool
    """True if the question is ambiguous and needs clarification."""

    clarification_question: str | None
    """Question to ask the user for clarification (or None if not needed)."""

    # SQL validation
    sql_valid: bool
    """True if SQL passed validation."""

    validation_error: str
    """Error message if SQL validation failed."""

    # SQL execution
    query_results: list[dict]
    """Results from BigQuery query execution."""

    execution_error: str
    """Error message if SQL execution failed."""

    bytes_processed: int
    """Bytes processed by the query (from dry-run)."""

    # Response
    response: str
    """Final response to the user."""

    # Debug/logging
    graph_path: list[str]
    """List of nodes visited during execution."""
