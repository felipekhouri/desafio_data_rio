"""
LLM Client Protocol - Interface base para LLM clients.

This module defines the protocol that all LLM clients must implement.
This abstraction allows easy swapping between MockLLM (testing) and GeminiLLM (production).
"""

from typing import Protocol, runtime_checkable


@runtime_checkable
class LLMClient(Protocol):
    """Protocol for LLM client implementations."""

    def generate(self, prompt: str, system_prompt: str | None = None) -> str:
        """
        Generate a response from the LLM.

        Args:
            prompt: The user prompt/question.
            system_prompt: Optional system instructions.

        Returns:
            The LLM's text response.
        """
        ...

    def generate_with_context(
        self,
        prompt: str,
        context: str,
        system_prompt: str | None = None,
    ) -> str:
        """
        Generate a response with additional context.

        Args:
            prompt: The user prompt/question.
            context: Additional context (e.g., schema, examples).
            system_prompt: Optional system instructions.

        Returns:
            The LLM's text response.
        """
        ...
