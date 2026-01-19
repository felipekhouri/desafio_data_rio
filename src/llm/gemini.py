"""
Gemini LLM Client implementation.

Uses Google's Generative AI (Gemini) for production inference.
"""

import os
from functools import lru_cache

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage, SystemMessage


class GeminiLLM:
    """Gemini LLM client using langchain-google-genai."""

    DEFAULT_MODEL = "gemini-2.5-flash"

    def __init__(
        self,
        model: str | None = None,
        temperature: float = 0.0,
        api_key: str | None = None,
    ) -> None:
        """
        Initialize the Gemini LLM client.

        Args:
            model: Gemini model name (default: gemini-2.5-flash).
            temperature: Sampling temperature (default: 0.0 for deterministic).
            api_key: Gemini API key. If None, reads from GEMINI_API_KEY env var.
        """
        self.model_name = model or self.DEFAULT_MODEL
        self.temperature = temperature
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")

        if not self.api_key:
            raise ValueError(
                "GEMINI_API_KEY not found. "
                "Set it as an environment variable or pass it to the constructor."
            )

        self._client = ChatGoogleGenerativeAI(
            model=self.model_name,
            temperature=self.temperature,
            google_api_key=self.api_key,
        )

    def generate(self, prompt: str, system_prompt: str | None = None) -> str:
        """
        Generate a response from Gemini.

        Args:
            prompt: The user prompt/question.
            system_prompt: Optional system instructions.

        Returns:
            The LLM's text response.
        """
        messages = []

        if system_prompt:
            messages.append(SystemMessage(content=system_prompt))

        messages.append(HumanMessage(content=prompt))

        response = self._client.invoke(messages)
        return str(response.content)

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
        full_prompt = f"{context}\n\n---\n\nUser question: {prompt}"
        return self.generate(full_prompt, system_prompt)


@lru_cache(maxsize=1)
def get_gemini_client(
    model: str | None = None,
    temperature: float = 0.0,
) -> GeminiLLM:
    """
    Get a cached Gemini client instance.

    Args:
        model: Gemini model name.
        temperature: Sampling temperature.

    Returns:
        A GeminiLLM instance.
    """
    return GeminiLLM(model=model, temperature=temperature)
