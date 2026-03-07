"""
groq_client.py — Groq LLaMA LLM Client

WHY THIS FILE:
  Wraps the Groq Python SDK. Groq uses specialized LPU (Language Processing Unit)
  hardware that achieves ~10x faster inference than GPU-based providers.

  WHY GROQ for code generation (SecureCode module):
  - Code generation is latency-sensitive: developers want code NOW
  - Groq reduces code generation from ~10s (Gemini) to ~0.5s
  - LLaMA-3 8B is excellent for code with the right prompt
  - This matters for CI/CD integration — a 10s block in a pipeline is painful

WHAT IT DOES:
  Sends prompts to Groq's LLaMA-3 endpoint, returns generated code/text.
"""

from app.utils.logger import get_logger
from app.llm.base_llm import BaseLLMClient, LLMResponse
from app.config import settings

log = get_logger(__name__)


class GroqClient(BaseLLMClient):
    """Client for Groq LLaMA-3. Requires: pip install groq"""

    def __init__(self):
        try:
            from groq import AsyncGroq
            self._client = AsyncGroq(api_key=settings.groq_api_key)
        except ImportError:
            raise ImportError("groq not installed. Run: pip install groq")

    @property
    def provider_name(self) -> str:
        return "groq"

    async def complete(self, prompt: str, system_prompt: str = "") -> str:
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        response = await self._client.chat.completions.create(
            model=settings.groq_model,
            messages=messages,
            temperature=0.2,    # Very low for code — we want deterministic, correct code
            max_tokens=4096,
        )
        text = response.choices[0].message.content
        log.info("groq_complete", output_length=len(text))
        return text

    async def complete_with_metadata(
        self, prompt: str, system_prompt: str = ""
    ) -> LLMResponse:
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        response = await self._client.chat.completions.create(
            model=settings.groq_model,
            messages=messages,
            temperature=0.2,
            max_tokens=4096,
        )
        usage = response.usage
        return LLMResponse(
            text=response.choices[0].message.content,
            input_tokens=usage.prompt_tokens if usage else 0,
            output_tokens=usage.completion_tokens if usage else 0,
            model=settings.groq_model,
            provider="groq",
        )
