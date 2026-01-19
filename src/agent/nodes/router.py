"""
Intent Router Node.

Uses LLM to determine if the question is about the Rio de Janeiro 1746 system (data)
or conversational (chat). Also detects ambiguity/missing context.
"""

import json
import re
from typing import Literal, cast

from ..state import AgentState
from ...llm import get_llm_client


ROUTER_SYSTEM_PROMPT = """You are an intent router for a Rio de Janeiro city data assistant.

Your job is to classify user messages and detect ambiguity.

Context: We have a database about "1746" - the Central de Atendimento ao Cidadão (citizen complaint/request system) from Rio de Janeiro. It tracks chamados (requests/complaints) by bairro (neighborhood), type, date, status, etc.

For each user message, respond in JSON format:
{
    "intent": "chat" or "data",
    "needs_clarification": true or false,
    "clarification_question": "question to ask user" or null
}

Rules:
- "data": Question about 1746 system, chamados, neighborhoods, statistics, etc.
- "chat": Greetings, off-topic, general help, or unrelated questions
- "needs_clarification": true if it's a data question but missing critical info (e.g., no date range, unclear scope)
- If ambiguous/off-topic (e.g., "quantos chamados fiz para meu gato"), classify as "chat"

Examples:
- "Quantos chamados foram abertos na última semana?" → {"intent":"data","needs_clarification":false}
- "Quantos chamados foram abertos?" → {"intent":"data","needs_clarification":true,"clarification_question":"Em qual período?"}
- "Quantos chamados fiz para meu gato?" → {"intent":"chat","needs_clarification":false}
- "Olá, como vai?" → {"intent":"chat","needs_clarification":false}

Respond ONLY with the JSON, no other text."""


def router_intent(state: AgentState) -> AgentState:
    """
    LangGraph node: Route user intent using LLM.

    Determines if the question is about the 1746 system (data) or conversational (chat).
    Also detects if a data question needs clarification.

    Args:
        state: Current agent state with 'question' field.

    Returns:
        Updated state with 'intent', 'needs_clarification', and 'clarification_question' fields.
    """
    question = state.get("question", "")

    llm = get_llm_client()

    try:
        response = llm.generate(question, ROUTER_SYSTEM_PROMPT).strip()
        # Strip markdown code fences if present (Gemini may wrap JSON in ```json ... ```)
        response = re.sub(r"^```(?:json)?\s*", "", response, flags=re.IGNORECASE)
        response = re.sub(r"\s*```$", "", response)

        # Parse JSON response
        result = json.loads(response)

        intent = cast(Literal["chat", "data"], result.get("intent", "chat"))
        needs_clarification = result.get("needs_clarification", False)
        clarification_question = result.get("clarification_question")

    except Exception as e:
        # Fallback: on parse error, default to chat
        print(f"Router LLM parse error: {e}, defaulting to chat")
        intent = "chat"
        needs_clarification = False
        clarification_question = None

    # Initialize graph_path if not present
    graph_path = state.get("graph_path", [])
    graph_path.append("router_intent")

    print(f"Intent Router: '{question[:50]}...' → {intent}")
    if needs_clarification:
        print(f"Needs clarification: {clarification_question}")

    return {
        **state,
        "intent": intent,
        "needs_clarification": needs_clarification,
        "clarification_question": clarification_question,
        "graph_path": graph_path,
    }
