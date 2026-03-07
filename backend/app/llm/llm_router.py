"""
llm_router.py — LLM Provider Router

WHY THIS FILE:
  Modules need to call different LLM providers based on configuration.
  The router is a factory that returns the right client for a given
  provider name string.

  WHY CENTRALIZE: If we added a new provider (e.g. Anthropic Claude),
  we'd add it here once and all modules would automatically support it.

  WHY NOT SINGLETON per-provider: Clients may have per-request state
  or need fresh instances in tests. Factory pattern is safer.
"""

from app.llm.gemini_client import GeminiClient
from app.llm.groq_client import GroqClient
from app.llm.ollama_client import OllamaClient
from app.llm.base_llm import BaseLLMClient


def get_llm_client(provider: str | None) -> BaseLLMClient:
    """
    Returns the appropriate LLM client for the given provider name.
    Defaults to Gemini if provider is None or unrecognized.

    Args:
        provider: "gemini" | "groq" | "ollama" | None

    Returns:
        Initialized LLM client instance
    """
    provider = (provider or "gemini").lower()

    match provider:
        case "gemini":
            return GeminiClient()
        case "groq":
            return GroqClient()
        case "ollama":
            return OllamaClient()
        case _:
            # Default to Gemini for unknown providers
            return GeminiClient()
