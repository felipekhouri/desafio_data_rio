"""
Agent State Definition.

Defines the TypedDict used to pass information between LangGraph nodes.
"""

from typing import Literal, TypedDict


class ChatMessage(TypedDict):
    """A single message in chat history."""

    role: Literal["user", "assistant"]
    """Who sent the message."""

    content: str
    """Message content."""


class AgentState(TypedDict, total=False):
    """
    State passed through the LangGraph agent.

    All fields are optional (total=False) to allow incremental population.
    """

    # Input
    question: str
    """The user's original question."""

    # Memory context
    chat_history: list[ChatMessage]
    """Recent conversation history."""

    resolved_question: str
    """Reformulated question by Router (for data queries with context, or clarifying ambiguous questions)."""

    # Intent routing
    intent: Literal["chat", "data", "ambiguous"]
    """Detected intent: 'chat' for conversational, 'data' for SQL queries, 'ambiguous' for insufficient context."""

    # SQL generation
    sql: str
    """Generated SQL query (if intent is 'data')."""

    is_lookup: bool
    """True if this SQL is a lookup query (not the final query)."""

    lookup_used: bool
    """True if a lookup query has already been executed (prevents multiple lookups)."""

    lookup_result: list[dict]
    """Results from lookup query execution."""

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
