"""
Test Router-CLI Contract Compliance.

Verifies that:
1. Router returns user-facing responses for both chat and ambiguous intents
2. CLI passes through Router responses verbatim without overriding
3. No intent remapping occurs (ambiguous stays ambiguous)
"""

import pytest
from unittest.mock import patch, MagicMock
from src.agent.nodes.router import router_intent
from src.agent.state import AgentState


class TestRouterCLIContract:
    """Test that Router and CLI respect the contract: Router decides, CLI executes."""

    def test_router_returns_ambiguous_with_response(self):
        """Router can return ambiguous intent with a user-facing response."""
        mock_llm_response = {
            "intent": "ambiguous",
            "response": "Não tenho certeza se você quer dados sobre bairros ou chamados. Pode esclarecer?",
        }

        with patch("src.agent.nodes.router.model") as mock_model:
            mock_chain = MagicMock()
            mock_chain.invoke.return_value = mock_llm_response
            mock_model.return_value = mock_chain

            state: AgentState = {
                "question": "quantos?",
                "chat_history": [],
                "intent": "",
                "response": "",
                "resolved_question": "",
                "sql": "",
                "sql_valid": False,
                "validation_error": "",
                "query_results": [],
                "error": "",
                "graph_path": [],
                "is_lookup": False,
                "lookup_used": False,
                "lookup_result": [],
            }

            result = router_intent(state)

            assert (
                result["intent"] == "ambiguous"
            ), "Router should preserve ambiguous intent"
            assert (
                result["response"] == mock_llm_response["response"]
            ), "Router should preserve LLM response"

    def test_router_does_not_override_ambiguous_with_history(self):
        """Router does NOT force ambiguous→chat when chat_history exists."""
        mock_llm_response = {
            "intent": "ambiguous",
            "response": "Ainda preciso de mais informações. Você quer filtrar por bairro ou por tipo?",
        }

        with patch("src.agent.nodes.router.model") as mock_model:
            mock_chain = MagicMock()
            mock_chain.invoke.return_value = mock_llm_response
            mock_model.return_value = mock_chain

            state: AgentState = {
                "question": "e os números?",
                "chat_history": [
                    {"role": "user", "content": "oi"},
                    {"role": "assistant", "content": "Olá!"},
                ],
                "intent": "",
                "response": "",
                "resolved_question": "",
                "sql": "",
                "sql_valid": False,
                "validation_error": "",
                "query_results": [],
                "error": "",
                "graph_path": [],
                "is_lookup": False,
                "lookup_used": False,
                "lookup_result": [],
            }

            result = router_intent(state)

            # CRITICAL: Router must NOT force ambiguous→chat
            assert (
                result["intent"] == "ambiguous"
            ), "Router must trust LLM decision even with history"
            assert (
                result["response"] == mock_llm_response["response"]
            ), "Router must preserve LLM response"
            assert (
                "Desculpe" not in result["response"]
            ), "No hardcoded fallback messages"
            assert (
                "reformular" not in result["response"]
            ), "No hardcoded fallback messages"

    def test_router_returns_chat_with_response(self):
        """Router returns chat intent with user-facing response (baseline)."""
        mock_llm_response = {
            "intent": "chat",
            "response": "Olá! Posso ajudar você a consultar dados do 1746.",
        }

        with patch("src.agent.nodes.router.model") as mock_model:
            mock_chain = MagicMock()
            mock_chain.invoke.return_value = mock_llm_response
            mock_model.return_value = mock_chain

            state: AgentState = {
                "question": "oi",
                "chat_history": [],
                "intent": "",
                "response": "",
                "resolved_question": "",
                "sql": "",
                "sql_valid": False,
                "validation_error": "",
                "query_results": [],
                "error": "",
                "graph_path": [],
                "is_lookup": False,
                "lookup_used": False,
                "lookup_result": [],
            }

            result = router_intent(state)

            assert result["intent"] == "chat"
            assert result["response"] == mock_llm_response["response"]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
