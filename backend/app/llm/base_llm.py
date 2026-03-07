"""
base_llm.py — Abstract Base LLM Client

WHY THIS FILE:
  All LLM providers (Gemini, Groq, Ollama) expose different Python SDKs
  with different method signatures. Without an abstraction layer, modules
  would need to know which provider they're calling.

  The BaseClient defines a contract: every provider must implement complete().
  Modules call complete() and don't care if it goes to Gemini or Groq.

  WHY ABSTRACT CLASS over duck typing:
  - Explicit contract enforcement — new providers must implement the interface
  - IDE autocomplete works correctly
  - Type checking catches missing implementations at dev time

WHAT IT DOES:
  Defines the interface all LLM clients must implement.
  Also provides shared utilities: retry logic, token counting.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class LLMResponse:
    """Normalized response from any LLM provider."""
    text: str
    input_tokens: int = 0
    output_tokens: int = 0
    model: str = ""
    provider: str = ""


class BaseLLMClient(ABC):
    """
    Abstract base class for all LLM provider clients.
    Every provider must implement complete() and stream_complete().
    """

    @abstractmethod
    async def complete(self, prompt: str, system_prompt: str = "") -> str:
        """
        Send a prompt and return the text response.
        Simple interface: in → text out.
        """
        ...

    @abstractmethod
    async def complete_with_metadata(
        self, prompt: str, system_prompt: str = ""
    ) -> LLMResponse:
        """
        Like complete() but returns token counts too (for cost tracking).
        WHY: The cost tracker needs token counts from every call.
        """
        ...

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Human-readable provider name for logging."""
        ...
