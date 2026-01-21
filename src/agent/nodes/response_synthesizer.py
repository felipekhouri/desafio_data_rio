"""
Response Synthesizer Node.

Converts raw BigQuery results into natural language Portuguese responses.
"""

from ..state import AgentState
from ..debug import debug_log
from ...llm import get_llm_client


RESPONSE_SYNTHESIZER_PROMPT = """You are a data analyst assistant for the City of Rio de Janeiro.

Your job is to convert raw database query results into clear, concise natural language answers in Brazilian Portuguese.

Guidelines:
- Be direct and concise
- Include specific numbers, percentages, rankings as appropriate
- If results are empty, explain gracefully
- Always respond in Portuguese (Brasil)
- Format numbers with thousands separator when appropriate
- Keep responses user-friendly and conversational

Examples:
- If the query returned {{"total_chamados": 1250}}, say: "Foram abertos 1.250 chamados na última semana."
- If the query returned 0 rows, say: "Não encontrei registros que correspondam a essa busca."
- If the query returned top neighborhoods, list them clearly with counts

User question: {{question}}

Database results:
{{results}}

Provide a clear, natural answer in Portuguese:"""


def response_synthesizer(state: AgentState) -> AgentState:
    """
    LangGraph node: Convert query results into natural language answer.

    Assumes SQL has been executed and results are available.
    Uses LLM to synthesize results into a clear Portuguese response.

    Args:
        state: Current agent state with 'question' and 'query_results' fields.

    Returns:
        Updated state with 'response' field containing the final answer.
    """
    question = state.get("question", "")
    query_results = state.get("query_results", [])
    execution_error = state.get("execution_error", "")

    # If execution failed, return error message
    if execution_error:
        error_response = (
            f"❌ Desculpe, ocorreu um erro ao processar sua pergunta: {execution_error}"
        )
        graph_path = state.get("graph_path", [])
        graph_path.append("response_synthesizer")
        return {
            **state,
            "response": error_response,
            "graph_path": graph_path,
        }

    # If no results, return graceful message
    if not query_results:
        no_results_response = "Não encontrei registros que correspondam a essa busca. Tente reformular a pergunta com critérios diferentes."
        graph_path = state.get("graph_path", [])
        graph_path.append("response_synthesizer")
        return {
            **state,
            "response": no_results_response,
            "graph_path": graph_path,
        }

    # Format results for the LLM
    # Convert to readable format (list of dicts -> JSON-like string)
    import json

    results_str = json.dumps(query_results, indent=2, ensure_ascii=False)

    # Create synthesis prompt with actual data
    user_prompt = f"""User question: {question}

Database results:
{results_str}

Provide a clear, natural answer in Portuguese:"""

    llm = get_llm_client()
    response = llm.generate(user_prompt, RESPONSE_SYNTHESIZER_PROMPT)

    debug_log("Response Synthesizer Output", response)

    # Update graph path
    graph_path = state.get("graph_path", [])
    graph_path.append("response_synthesizer")

    return {
        **state,
        "response": response,
        "graph_path": graph_path,
    }
