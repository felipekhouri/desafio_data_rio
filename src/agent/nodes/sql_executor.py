"""
SQL Executor Node.

Executes validated SQL against BigQuery and returns results.
"""

from ..state import AgentState
from ..debug import debug_log
from ...bq.client import get_bq_client


def sql_executor(state: AgentState) -> AgentState:
    """
    LangGraph node: Execute validated SQL against BigQuery.

    Assumes SQL has already been validated. If validation failed,
    this node should not be reached.

    Args:
        state: Current agent state with 'sql' and 'sql_valid' fields.

    Returns:
        Updated state with 'query_results', 'bytes_processed', and 'execution_error'.
    """
    sql = state.get("sql", "")
    sql_valid = state.get("sql_valid", False)

    if not sql_valid:
        return {
            **state,
            "execution_error": "SQL validation failed. Cannot execute.",
            "query_results": [],
        }

    bq_client = get_bq_client()
    is_lookup = state.get("is_lookup", False)

    try:
        results, metadata = bq_client.execute(sql, check_cost=True)

        debug_log(
            "SQL Executor Success",
            f"Executed {'LOOKUP' if is_lookup else 'FINAL'} query\n"
            f"Rows returned: {metadata.get('row_count', 0)}\n"
            f"Bytes processed: {metadata.get('total_bytes_processed', 0):,}\n"
            f"Bytes billed: {metadata.get('total_bytes_billed', 0):,}\n"
            f"Cache hit: {metadata.get('cache_hit', False)}\n"
            f"Query results: {results[:3] if results else 'No results'}",
        )

        # Update graph path
        graph_path = state.get("graph_path", [])
        graph_path.append("sql_executor")

        # If this is a lookup, store results for next SQL generation
        if is_lookup:
            return {
                **state,
                "lookup_result": results,
                "lookup_used": True,
                "bytes_processed": metadata.get("total_bytes_processed", 0),
                "execution_error": "",
                "graph_path": graph_path,
            }
        else:
            # Final query results
            return {
                **state,
                "query_results": results,
                "bytes_processed": metadata.get("total_bytes_processed", 0),
                "execution_error": "",
                "graph_path": graph_path,
            }

    except Exception as e:
        error_msg = str(e)
        debug_log("SQL Executor Error", error_msg)

        graph_path = state.get("graph_path", [])
        graph_path.append("sql_executor")

        print(f"❌ SQL Execution Error: {error_msg}")

        return {
            **state,
            "query_results": [],
            "execution_error": error_msg,
            "graph_path": graph_path,
        }
