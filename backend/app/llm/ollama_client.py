"""
ollama_client.py — Local Ollama LLM Client

WHY THIS FILE:
  Wraps the Ollama Python SDK for local model inference.
  Used EXCLUSIVELY by the completion judge.

  WHY LOCAL OLLAMA for the judge:
  1. Zero cost: local inference has zero marginal API cost
  2. The judge runs after EVERY module AND every retry
     → potentially 20+ LLM calls per workflow run
  3. Paying for 20+ Gemini calls just to say "PASS/FAIL" is wasteful
  4. llama3 is more than capable for binary classification tasks
  5. No rate limits — can judge 100 concurrent runs without throttling

  WHY NOT FOR MAIN MODULES:
  Local models are slower and have less capability than frontier models.
  For requirements, threat modeling, and code generation we need the
  best output quality — that justifies the API cost.

WHAT IT DOES:
  Sends prompts to a locally running Ollama server (http://localhost:11434).
  The judge uses this for PASS/FAIL evaluation.
"""

import httpx
from app.utils.logger import get_logger
from app.llm.base_llm import BaseLLMClient, LLMResponse
from app.config import settings

log = get_logger(__name__)


class OllamaClient(BaseLLMClient):
    """
    Client for local Ollama inference server.
    Used by: CompletionJudge (with judge-specific settings) AND general module execution.
    """

    def __init__(self, max_tokens: int = 4096, temperature: float = 0.3):
        self.base_url = settings.ollama_base_url
        self.model = settings.ollama_judge_model
        self.max_tokens = max_tokens
        self.temperature = temperature

    @property
    def provider_name(self) -> str:
        return "ollama"

    async def complete(self, prompt: str, system_prompt: str = "") -> str:
        """
        Calls the Ollama /api/generate endpoint.
        We use httpx directly (not the ollama SDK) for fine-grained timeout control.
        WHY TIMEOUT: A hung local model shouldn't block the entire workflow.
        """
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": self.temperature,
                "num_predict": self.max_tokens,
            },
        }
        if system_prompt:
            payload["system"] = system_prompt

        # Longer timeout for general module use (local models are slower for long outputs)
        timeout = 30.0 if self.max_tokens <= 300 else 120.0

        async with httpx.AsyncClient(timeout=timeout) as client:
            try:
                response = await client.post(
                    f"{self.base_url}/api/generate",
                    json=payload,
                )
                response.raise_for_status()
                data = response.json()
                text = data.get("response", "")

                # Report approximate token counts for tracking
                from app.utils.cost_tracker import token_accumulator
                input_tok = data.get("prompt_eval_count", len(prompt.split()))
                output_tok = data.get("eval_count", len(text.split()))
                token_accumulator.record("ollama", input_tok, output_tok)

                return text
            except httpx.ConnectError:
                log.error("ollama_connect_error", url=self.base_url)
                raise RuntimeError(
                    f"Cannot connect to Ollama at {self.base_url}. "
                    f"Make sure Ollama is running (ollama serve) and the URL is correct."
                )
            except httpx.TimeoutException:
                log.warning("ollama_timeout", model=self.model)
                raise RuntimeError(f"Ollama timed out after {timeout}s")
            except httpx.HTTPStatusError as e:
                log.error("ollama_http_error", status=e.response.status_code)
                raise

    async def complete_with_metadata(
        self, prompt: str, system_prompt: str = ""
    ) -> LLMResponse:
        text = await self.complete(prompt, system_prompt)
        # Ollama doesn't reliably report token counts — approximate
        input_tokens = len(prompt.split())
        output_tokens = len(text.split())
        return LLMResponse(
            text=text,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            model=self.model,
            provider="ollama",
        )
