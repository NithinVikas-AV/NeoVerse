"""
smart_router.py — Ollama-Based Smart LLM Provider Selector

WHY THIS FILE:
  Users shouldn't have to guess which LLM provider to use for each module.
  Simple tasks (formatting, summaries) don't need expensive APIs.
  Complex tasks (code generation, deep analysis) need frontier models.

  This router uses a LOCAL Ollama model (zero cost) to classify task
  complexity, then picks the cheapest provider that can handle it:

    SIMPLE  → Ollama  (free, local)
    MEDIUM  → Groq    (cheap, fast API)
    COMPLEX → Gemini  (best quality, most expensive)

WHAT IT DOES:
  1. Receives the module_id and a brief project description
  2. Sends a short classification prompt to Ollama
  3. Parses the 1-3 complexity rating
  4. Returns the provider name + reasoning for transparency

  Falls back to "gemini" on any error (safe default — never blocks the workflow).
"""

from app.llm.ollama_client import OllamaClient
from app.utils.logger import get_logger

log = get_logger(__name__)

# Module-type hints: some modules are inherently complex regardless of project
_MODULE_COMPLEXITY_HINTS = {
    "requirements": "analysis and structured document generation",
    "design": "system architecture design with data flows",
    "threat_model": "security threat analysis with STRIDE/DREAD",
    "secure_code": "secure code generation with OWASP controls",
    "sast": "static analysis tool execution (no LLM needed)",
    "report": "aggregating outputs into executive summary",
}

_COMPLEXITY_TO_PROVIDER = {
    1: "ollama",
    2: "groq",
    3: "gemini",
}

_PROVIDER_LABELS = {
    "ollama": "OLLAMA (free, local)",
    "groq": "GROQ (cheap, fast API)",
    "gemini": "GEMINI (best quality)",
}

CLASSIFICATION_PROMPT = """You are a task complexity classifier. Rate the following task on a scale of 1-3:

1 = SIMPLE: Formatting, summarizing, short text generation. A small local model can handle it.
2 = MEDIUM: Analysis, structured reasoning, moderate-length generation. Needs a good model but not the best.
3 = COMPLEX: Code generation, deep multi-step reasoning, long structured output. Needs a frontier model.

Task: {task_description}
Module type: {module_hint}

Respond with ONLY a single digit: 1, 2, or 3. Nothing else."""


class SmartLLMRouter:
    """
    Uses local Ollama to classify task complexity and pick the best provider.
    Zero cost for the classification itself (runs locally).
    """

    def __init__(self):
        # Low tokens, low temperature — we just need a single digit
        self._classifier = OllamaClient(max_tokens=10, temperature=0.0)

    async def assess_complexity(
        self,
        module_id: str,
        project_description: str = "",
    ) -> tuple[str, str]:
        """
        Classify task complexity and return (provider, reasoning).

        Returns:
            ("gemini", "COMPLEX — code generation needs frontier model")
        """
        module_hint = _MODULE_COMPLEXITY_HINTS.get(
            module_id, "custom module task"
        )

        task_desc = f"Run the '{module_id}' module"
        if project_description:
            task_desc += f" for project: {project_description[:200]}"

        prompt = CLASSIFICATION_PROMPT.format(
            task_description=task_desc,
            module_hint=module_hint,
        )

        try:
            response = await self._classifier.complete(prompt)
            rating = self._parse_rating(response)
            provider = _COMPLEXITY_TO_PROVIDER.get(rating, "gemini")
            label = _PROVIDER_LABELS.get(provider, provider)

            complexity_word = {1: "SIMPLE", 2: "MEDIUM", 3: "COMPLEX"}.get(rating, "UNKNOWN")
            reasoning = f"{complexity_word} — {module_hint} → {label}"

            log.info(
                "smart_routing_decision",
                module=module_id,
                complexity=complexity_word,
                provider=provider,
                rating=rating,
            )
            return provider, reasoning

        except Exception as e:
            log.warning(
                "smart_routing_fallback",
                module=module_id,
                error=str(e),
            )
            return "gemini", f"Routing fallback (Ollama error: {str(e)[:60]}) → GEMINI"

    def _parse_rating(self, response: str) -> int:
        """Extract a 1-3 rating from the Ollama response."""
        text = response.strip()
        # Look for first digit 1-3
        for char in text:
            if char in ("1", "2", "3"):
                return int(char)
        # Default to 3 (complex → gemini) if we can't parse
        return 3


# Module-level singleton
smart_router = SmartLLMRouter()
