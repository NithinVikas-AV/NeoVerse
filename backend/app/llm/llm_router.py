"""
llm_router.py — LLM Provider Router  [MODIFIED: Guardrails added]

CHANGES FROM ORIGINAL:
  - get_llm_client() now wraps every client in GuardedLLMClient
  - GuardedLLMClient intercepts complete() and complete_with_metadata()
    to run input + output guardrails around every LLM call
  - Zero changes to GeminiClient / GroqClient / OllamaClient themselves
  - All existing callers continue to work unchanged

WHY HERE (not in each client):
  Centralizing guards in the router means one place to maintain.
  Adding a new provider (e.g. Anthropic) automatically gets guards.
"""

from app.llm.gemini_client import GeminiClient
from app.llm.groq_client import GroqClient
from app.llm.ollama_client import OllamaClient
from app.llm.base_llm import BaseLLMClient, LLMResponse
from app.guardrails.input_guardrails import input_guardrail
from app.guardrails.output_guardrails import output_guardrail
from app.utils.logger import get_logger

log = get_logger(__name__)

# Modules whose output IS code — exempt from output guardrails
# These modules are *expected* to produce subprocess.run(), os.system(), password=, SQL, etc.
CODE_PRODUCING_MODULES = {"secure_code", "sast"}

# Modules that aggregate previous outputs as input — exempt from input guardrails
# Their prompts contain code/reports from earlier modules (trusted internal sources, not user input)
CONTEXT_AGGREGATING_MODULES = {"report", "threat_model", "secure_code", "design"}


class GuardedLLMClient(BaseLLMClient):
    """
    Transparent wrapper around any BaseLLMClient.
    Applies input guardrails BEFORE and output guardrails AFTER every call.

    Raises GuardrailBlockError if a prompt or output is HIGH-risk.
    """

    def __init__(self, inner: BaseLLMClient, module_id: str = "unknown"):
        self._inner = inner
        self._module_id = module_id

    @property
    def provider_name(self) -> str:
        return self._inner.provider_name

    async def complete(self, prompt: str, system_prompt: str = "") -> str:
        result = await self.complete_with_metadata(prompt, system_prompt)
        return result.text

    async def complete_with_metadata(
        self, prompt: str, system_prompt: str = ""
    ) -> LLMResponse:
        # ── INPUT GUARDRAIL ───────────────────────────────────────────────────
        if self._module_id in CONTEXT_AGGREGATING_MODULES:
            log.info(
                "input_guardrail_skipped_context_module",
                module=self._module_id,
                reason="Context-aggregating module — input guardrail exempted",
            )
        else:
            input_check = input_guardrail.validate(prompt, module_id=self._module_id)

            if not input_check.safe:
                log.warning(
                    "llm_call_blocked_by_input_guardrail",
                    module=self._module_id,
                    level=input_check.risk.level,
                    threats=input_check.threats,
                )
                raise GuardrailBlockError(
                    f"[INPUT BLOCKED] {input_check.reason} "
                    f"(risk={input_check.risk.level}, threats={input_check.threats})"
                )

            # Warn on MEDIUM but proceed
            if input_check.risk.level == "MEDIUM":
                log.warning(
                    "llm_call_medium_risk_input",
                    module=self._module_id,
                    threats=input_check.threats,
                )

        # ── ACTUAL LLM CALL ───────────────────────────────────────────────────
        response = await self._inner.complete_with_metadata(prompt, system_prompt)

        # ── OUTPUT GUARDRAIL ──────────────────────────────────────────────────
        if self._module_id in CODE_PRODUCING_MODULES:
            log.info(
                "output_guardrail_skipped_code_module",
                module=self._module_id,
                reason="Code-producing module — output guardrail exempted",
            )
        else:
            output_check = output_guardrail.validate(response.text, module_id=self._module_id)

            if not output_check.safe:
                log.warning(
                    "llm_output_blocked_by_guardrail",
                    module=self._module_id,
                    level=output_check.risk.level,
                    threats=output_check.threats,
                )
                raise GuardrailBlockError(
                    f"[OUTPUT BLOCKED] {output_check.reason} "
                    f"(risk={output_check.risk.level}, threats={output_check.threats})"
                )

            # Replace text with safe (possibly redacted) version
            return LLMResponse(
                text=output_check.safe_output,
                input_tokens=response.input_tokens,
                output_tokens=response.output_tokens,
                model=response.model,
                provider=response.provider,
            )

        # Code-producing module — return raw output
        return LLMResponse(
            text=response.text,
            input_tokens=response.input_tokens,
            output_tokens=response.output_tokens,
            model=response.model,
            provider=response.provider,
        )


class GuardrailBlockError(Exception):
    """Raised when guardrails block a prompt or output."""
    pass


async def get_llm_client(
    provider: str | None,
    module_id: str = "unknown",
    log_callback=None,
) -> BaseLLMClient:
    """
    Returns a GuardedLLMClient wrapping the appropriate provider.

    Args:
        provider:  "gemini" | "groq" | "ollama" | "auto" | None
        module_id: SDLC module name for audit logging
        log_callback: Optional async log function for routing transparency

    When provider is "auto", uses local Ollama to assess task complexity
    and picks the cheapest provider that can handle it.

    Returns:
        GuardedLLMClient — drop-in replacement, same interface as before
    """
    provider = (provider or "gemini").lower()

    # ── Smart auto-routing via Ollama ──────────────────────────────────────
    if provider == "auto":
        from app.llm.smart_router import smart_router
        chosen_provider, reasoning = await smart_router.assess_complexity(module_id)
        if log_callback:
            await log_callback(
                "routing",
                f"🤖 Auto-routing: {module_id} → {chosen_provider.upper()} ({reasoning})",
                module_id,
            )
        provider = chosen_provider

    match provider:
        case "gemini":
            inner = GeminiClient()
        case "groq":
            inner = GroqClient()
        case "ollama":
            inner = OllamaClient()
        case _:
            inner = GeminiClient()

    return GuardedLLMClient(inner, module_id=module_id)
