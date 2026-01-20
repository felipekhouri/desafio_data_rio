"""
Chat Responder Node.

Handles conversational messages from users.
"""

from ..state import AgentState
from ..debug import debug_log
from ...llm import get_llm_client


CHAT_SYSTEM_PROMPT = """You are a data assistant for the City of Rio de Janeiro.

You help users query information from the 1746 system (Citizen Service Center). The messages you receive are conversational in nature and do not require direct data queries, so they were redirected to you.

When you receive a conversational message:
- Be cordial and professional
- Briefly explain what you can do
- Suggest examples of questions you can answer

Examples of questions you can help with:
- "How many calls were opened in the last week?"
- "Which neighborhood had the most calls in 2023?"
- "What are the most common types of calls?"
- "What is the average response time by category?"

Always respond in Brazilian Portuguese, in a concise and helpful manner."""


def respond_chat(state: AgentState) -> AgentState:
    """
    LangGraph node: Responds to conversational messages.

    Args:
        state: Current agent state with the "question" field.

    Returns:
        Updated state with the "response" field set.
    """
    question = state.get("question", "")

    llm = get_llm_client()
    response = llm.generate(question, CHAT_SYSTEM_PROMPT)
    debug_log("Chat LLM Response", response)

    # Update graph path
    graph_path = state.get("graph_path", [])
    graph_path.append("respond_chat")

    print(f"Chat Responder: Gerou resposta ({len(response)} caracteres)")

    return {
        **state,
        "response": response,
        "graph_path": graph_path,
    }
