"""
Data Path Placeholder Node.

Temporary placeholder for the data analysis path.
Will be replaced with actual SQL generation, validation, execution, and synthesis.
"""

from ..state import AgentState


def placeholder_data_path(state: AgentState) -> AgentState:
    """
    LangGraph node: Placeholder for data analysis path.

    This will be replaced in Phase 2+ with:
    - generate_sql
    - validate_sql
    - execute_sql
    - synthesize_response

    Args:
        state: Current agent state with 'question' field.

    Returns:
        Updated state with placeholder response.
    """
    question = state.get("question", "")

    # Update graph path
    graph_path = state.get("graph_path", [])
    graph_path.append("placeholder_data_path")

    print(f"📊 Data Path (placeholder): '{question[:50]}...'")

    response = (
        "**Funcionalidade em desenvolvimento**\n\n"
        f"Sua pergunta foi identificada como uma consulta de dados:\n"
        f"> {question}\n\n"
        "Em breve, esta funcionalidade estará disponível para:\n"
        "- Gerar SQL otimizado para BigQuery\n"
        "- Validar a query para segurança e custo\n"
        "- Executar e retornar os resultados\n\n"
        "Por enquanto, tente perguntas conversacionais como 'Olá' ou 'O que você pode fazer?'"
    )

    return {
        **state,
        "response": response,
        "graph_path": graph_path,
    }
