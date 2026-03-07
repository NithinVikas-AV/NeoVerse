"""
gemini_client.py — Google Gemini Flash LLM Client

WHY THIS FILE:
  Wraps the Google Generative AI Python SDK. Isolates all Gemini-specific
  code here — if Google changes their SDK (happens often), we only update
  this one file.

  WHY GEMINI for most modules:
  - Gemini 1.5 Flash has a large context window (1M tokens) — crucial when
    accumulated context from 4+ modules is passed to the report module
  - Good balance of speed, cost, and output quality for analysis tasks
  - Native support for structured prompts

WHAT IT DOES:
  Authenticates via GEMINI_API_KEY, sends prompts to Gemini Flash,
  extracts text and token counts from the response.
"""

from app.utils.logger import get_logger
from app.llm.base_llm import BaseLLMClient, LLMResponse
from app.config import settings
import os

log = get_logger(__name__)


class GeminiClient(BaseLLMClient):
    """
    Client for Google Gemini Flash.
    Requires: pip install google-generativeai
    """

    def __init__(self):
        try:
            import google.generativeai as genai
            # genai.configure(api_key=settings.gemini_api_key)
            api_key = settings.gemini_api_key or os.getenv("GEMINI_API_KEY")
            print("Gemini API Key:", api_key)
            genai.configure(api_key=api_key)
            self._model = genai.GenerativeModel(model_name=settings.gemini_model)
            self._genai = genai
        except ImportError:
            raise ImportError(
                "google-generativeai not installed. Run: pip install google-generativeai"
            )

    @property
    def provider_name(self) -> str:
        return "gemini"

    async def complete(self, prompt: str, system_prompt: str = "") -> str:
        """
        WHY ASYNC: Google SDK has async support. Keeping everything async
        means we don't block the event loop during the API call (which can
        take 1-3 seconds for long prompts).
        """
        result = await self.complete_with_metadata(prompt, system_prompt)
        return result.text

    async def complete_with_metadata(
        self, prompt: str, system_prompt: str = ""
    ) -> LLMResponse:
        """Returns response with token usage for cost tracking."""
        response = await self._model.generate_content_async(
            prompt,
            generation_config=self._genai.types.GenerationConfig(
                temperature=0.3,
                max_output_tokens=16384,
            ),
        )
        usage = response.usage_metadata
        input_tok = usage.prompt_token_count if usage else 0
        output_tok = usage.candidates_token_count if usage else 0

        # Report to global accumulator for cost tracking
        from app.utils.cost_tracker import token_accumulator
        token_accumulator.record("gemini", input_tok, output_tok)

        log.info("gemini_complete", input_tokens=input_tok, output_tokens=output_tok)

        return LLMResponse(
            text=response.text,
            input_tokens=input_tok,
            output_tokens=output_tok,
            model=settings.gemini_model,
            provider="gemini",
        )
