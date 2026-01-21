"""
Router Node - The Brain of the Agent.

The Router is the central decision-making node. It:
1. Classifies intent as: chat, data, or ambiguous
2. For chat/ambiguous: Generates a direct response and returns
3. For data: Reformulates the question into resolved_question for SQL generation
4. Uses has_context flag to prevent infinite ambiguous loops
"""

import json
import re
from typing import Literal, cast

from ..state import AgentState
from ..debug import debug_log
from ...llm import get_llm_client


ROUTER_SYSTEM_PROMPT = """You are the Router for a Rio de Janeiro 1746 (citizen service requests) data assistant.

You must decide if the user message is:
- chat/conversational, or
- a data request that should generate SQL, or
- truly ambiguous and requires a clarification question.

Database context:
The 1746 dataset contains chamados (requests/complaints) with fields like:
bairro (neighborhood), tipo/subtipo, status, unidade organizacional, and dates (data_inicio / data_particao).

INPUT you receive:
- question: the user's current message (Portuguese)
- chat_history: recent conversation turns (may be empty). Use it only to resolve follow-ups.

You MUST return ONLY valid JSON with EXACTLY ONE of the following shapes:

A) Chat:
{"intent":"chat","response":"..."}

B) Ambiguous (ask ONE clarification question):
{"intent":"ambiguous","response":"..."}

C) Data (produce a self-contained question ready for SQL generation):
{"intent":"data","resolved_question":"..."}

-------------------------
CRITICAL RULES
-------------------------

1) TIME FILTER SAFETY (BigQuery cost control)
A data query MUST have a time constraint. A time constraint is ALREADY satisfied if the question (or history) contains ANY of:
- explicit day/month/year: "28/11/2024", "abril de 2024", "em 2023"
- relative period: "hoje", "ontem", "últimos 7 dias", "última semana", "mês passado", "último mês", "ano passado", "último ano"
- any other clear date range

If the user already provided a valid time constraint (e.g. "ontem"), DO NOT ask for another period and DO NOT ask for comparisons.

You should return "ambiguous" ONLY when:
- the user is asking about 1746 data AND
- there is NO time constraint in the question AND
- you cannot infer a safe time constraint from chat_history.

2) FOLLOW-UPS (non-deterministic conversation)
Users may ask follow-ups like:
- "E na Barra da Tijuca?"
- "E ontem?"
- "E o com menos?"
- "Quais são os tipos mais frequentes dele?"
When the current question is incomplete by itself, use chat_history to rewrite it into a complete standalone resolved_question.

3) ANTI-LOOP
If chat_history is NOT empty, prefer resolving using history instead of asking another clarification.
Only return "ambiguous" when absolutely necessary.
If you still cannot resolve safely, return "chat" with a brief apology and tell the user what is missing (usually the period).

4) OUTPUT STYLE
- resolved_question MUST be in Portuguese.
- resolved_question MUST be self-contained (no pronouns like "dele", "disso", "lá").
- Keep resolved_question concise and faithful to the user's intent.
- Do NOT add extra tasks (no unsolicited comparisons, no extra metrics).

-------------------------
EXAMPLES (few and strict)
-------------------------

Input question: "Oi"
Output: {"intent":"chat","response":"Oi! Posso responder perguntas sobre os chamados do 1746 (por bairro, tipo, período etc.). O que você quer saber?"}

Input question: "Quantos chamados tiveram ontem no Jardim Botânico?"
Output: {"intent":"data","resolved_question":"Quantos chamados foram abertos ontem no bairro Jardim Botânico?"}

Input question: "Quantos chamados na Barra da Tijuca?"
Output: {"intent":"ambiguous","response":"Qual período você quer consultar? Ex.: ontem, últimos 7 dias, mês passado, ou um ano específico (ex.: 2023)."}

Input question: "E na Barra?" with history showing user asked "Quantos chamados no Recreio no mês passado?"
Output: {"intent":"data","resolved_question":"Quantos chamados foram abertos no bairro Barra da Tijuca no mês passado?"}

Return ONLY JSON."""


def router_intent(state: AgentState) -> AgentState:
    """
    LangGraph node: Router - The Brain of the agent.

    This is the central decision-making node. It:
    1. Classifies intent (chat/data/ambiguous)
    2. For chat/ambiguous: generates direct response
    3. For data: reformulates question with context into resolved_question
    4. Uses has_context to prevent infinite ambiguous loops

    Args:
        state: Current agent state with 'question' and 'chat_history'.

    Returns:
        Updated state with 'intent', and either 'response' (for chat/ambiguous)
        or 'resolved_question' (for data).
    """
    question = state.get("question", "")
    chat_history = state.get("chat_history", [])

    # Build LLM input with context
    context_lines = []
    context_lines.append(f"question: {question}")

    if chat_history:
        context_lines.append("\nchat_history:")
        for msg in chat_history:  # Already trimmed by CLI
            context_lines.append(f"  {msg['role']}: {msg['content']}")

    llm_input = "\n".join(context_lines)

    llm = get_llm_client()

    try:
        raw_response = llm.generate(llm_input, ROUTER_SYSTEM_PROMPT)
        debug_log("Router LLM Raw Response", raw_response)

        response_text = raw_response.strip()
        # Strip markdown code fences if present
        response_text = re.sub(
            r"^```(?:json)?\s*", "", response_text, flags=re.IGNORECASE
        )
        response_text = re.sub(r"\s*```$", "", response_text)

        # Parse JSON response
        result = json.loads(response_text)

        intent = result.get("intent", "chat")

        # Validate intent value
        if intent not in ["chat", "data", "ambiguous"]:
            print(f"Router returned invalid intent '{intent}', defaulting to 'chat'")
            intent = "chat"

        intent = cast(Literal["chat", "data", "ambiguous"], intent)

        # Extract response or resolved_question based on intent
        response = result.get("response")
        resolved_question = result.get("resolved_question")

        # Anti-loop protection: if we have chat history and still ambiguous, force to chat
        if intent == "ambiguous" and len(chat_history) > 0:
            print(
                "WARNING: Router returned 'ambiguous' with existing chat history, forcing to chat"
            )
            intent = "chat"
            response = "Desculpe, não consegui entender sua pergunta. Pode reformular de forma mais específica?"

    except Exception as e:
        # Fallback: on parse error, default to chat with error message
        print(f"Router LLM parse error: {e}, defaulting to chat")
        intent = "chat"
        response = (
            "Desculpe, houve um erro ao processar sua pergunta. Pode tentar novamente?"
        )
        resolved_question = None

    # Initialize graph_path if not present
    graph_path = state.get("graph_path", [])
    graph_path.append("router_intent")

    return {
        **state,
        "intent": intent,
        "response": (
            response if intent in ["chat", "ambiguous"] else state.get("response")
        ),
        "resolved_question": (
            resolved_question if intent == "data" else state.get("resolved_question")
        ),
        "graph_path": graph_path,
    }
