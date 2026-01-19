"""
LLM Client Factory - Get the appropriate LLM client based on configuration.
"""

import os

from .base import LLMClient
from .mock import MockLLM
from .gemini import GeminiLLM


def get_llm_client(use_mock: bool | None = None) -> LLMClient:
    """
    Get the appropriate LLM client based on configuration.

    Args:
        use_mock: If True, return MockLLM. If None, check USE_MOCK_LLM env var.

    Returns:
        An LLM client instance (MockLLM or GeminiLLM).
    """
    if use_mock is None:
        use_mock = os.getenv("USE_MOCK_LLM", "false").lower() == "true"

    if use_mock:
        return MockLLM()

    # Check if Gemini API key is available
    if not os.getenv("GEMINI_API_KEY"):
        print("GEMINI_API_KEY not found, falling back to MockLLM")
        return MockLLM()

    return GeminiLLM()
