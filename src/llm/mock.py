"""
Mock LLM Client for testing without API calls.

Simple mock that returns predictable responses to validate the LLMClient protocol works.
"""

from .base import LLMClient


class MockLLM(LLMClient):
    """Mock LLM client for testing without real API calls."""

    def generate(self, prompt: str, system_prompt: str | None = None) -> str:
        """
        Return a simple mock response.

        Args:
            prompt: The user prompt.
            system_prompt: Optional system instructions (ignored in mock).

        Returns:
            A predictable mock response.
        """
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
