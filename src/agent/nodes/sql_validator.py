"""
SQL Validator Node.

Deterministic validation for generated SQL using policy rules.
"""

from ..state import AgentState
from ..debug import debug_log
from ...policies.sql_rules import validate_sql


def sql_validator(state: AgentState) -> AgentState:
    """
    LangGraph node: Validate generated SQL deterministically (no LLM).

    Args:
        state: Current agent state with 'sql' field.

    Returns:
        Updated state with validation results:
            - sql_valid (bool)
            - validation_error (str | None)
            - sql (cleaned / adjusted SQL)
    """
    sql = state.get("sql", "") or ""

    result = validate_sql(sql)

    debug_log(
        "SQL Validator Result",
        f"valid={result.valid}\nerror={result.error}\nsql=\n{result.sql}",
    )

    graph_path = state.get("graph_path", [])
    graph_path.append("sql_validator")

    return {
        **state,
        "sql": result.sql,
        "sql_valid": result.valid,
        "validation_error": result.error,
        "graph_path": graph_path,
    }
