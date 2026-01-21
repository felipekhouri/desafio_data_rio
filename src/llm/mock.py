"""
Mock LLM Client for testing without API calls.

Simple mock that returns predictable responses to validate the LLMClient protocol works.
"""

from .base import LLMClient


class MockLLM(LLMClient):
    """Mock LLM client for testing without real API calls."""

    def generate(self, prompt: str, system_prompt: str | None = None) -> str:
        """
        Return a mock response.

        If system_prompt contains "JSON", return valid JSON for the router.
        If system_prompt contains "SQL", return valid SQL for the generator.
        Otherwise, return a generic mock response.

        Args:
            prompt: The user prompt.
            system_prompt: Optional system instructions (may indicate desired format).

        Returns:
            A predictable mock response.
        """
        # Check if router is asking for JSON classification
        if system_prompt and "json" in system_prompt.lower():
            # Detect if question is about 1746 system data
            prompt_lower = prompt.lower()
            data_keywords = [
                "quantos",
                "quantas",
                "chamados",
                "bairro",
                "tipo",
                "média",
                "ano",
            ]
            is_data = any(kw in prompt_lower for kw in data_keywords)

            if is_data:
                return '{"intent":"data","needs_clarification":false,"clarification_question":null}'
            return '{"intent":"chat","needs_clarification":false,"clarification_question":null}'

        # Check if SQL generator is asking for SQL
        if system_prompt and "sql" in system_prompt.lower():
            # Return valid mock SQL with data_particao filter
            return """SELECT COUNT(id_chamado) as total_chamados
FROM `datario.adm_central_atendimento_1746.chamado`
WHERE data_particao >= DATE_SUB(CURRENT_DATE(), INTERVAL 7 DAY)"""

        # Check if response synthesizer is asking for natural language
        if system_prompt and (
            "analyst" in system_prompt.lower()
            or "natural language" in system_prompt.lower()
            or "portuguese" in system_prompt.lower()
        ):
            # Return mock Portuguese response
            return "Foram abertos 1.250 chamados na última semana. Este número representa uma quantidade significativa de solicitações ao sistema 1746."

        # Default: simple mock response
        return f"[MockLLM] Resposta para: {prompt[:50]}..."

    def generate_with_context(
        self,
        prompt: str,
        context: str,
        system_prompt: str | None = None,
    ) -> str:
        """
        Return a simple mock response with context mention.

        Args:
            prompt: The user prompt.
            context: Additional context (mentioned but not used).
            system_prompt: Optional system instructions (ignored in mock).

        Returns:
            A predictable mock response.
        """
        return f"[MockLLM] Resposta (com contexto) para: {prompt[:50]}..."
