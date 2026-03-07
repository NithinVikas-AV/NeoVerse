"""
input_guardrails.py — Input Validation & Attack Detection

WHY THIS FILE:
  Every user prompt passes through here BEFORE reaching any LLM.
  This is the first security checkpoint in the SecureFlow pipeline.

  Detects:
    1. Prompt injection       — attempts to override system instructions
    2. Jailbreak attacks      — DAN, roleplay, "no restrictions" tricks
    3. Encoded payloads       — base64, hex, unicode escape attacks
    4. Indirect injection     — script tags, template injection, eval()
    5. Oversized / empty      — sanity checks

INTEGRATION POINT:
  Called inside llm_router.get_llm_client() before every LLM call,
  and directly in execution_engine._run_module_with_retries().
"""

from dataclasses import dataclass, field
from app.guardrails.patterns import (
    PROMPT_INJECTION_PATTERNS,
    JAILBREAK_PATTERNS,
    ENCODED_ATTACK_PATTERNS,
    INDIRECT_INJECTION_PATTERNS,
    find_matches,
)
from app.guardrails.risk_scorer import RiskScorer, RiskResult
from app.utils.logger import get_logger

log = get_logger(__name__)

MAX_PROMPT_LENGTH = 8000   # chars — Gemini/Groq handle ~32k but we cap earlier
MIN_PROMPT_LENGTH = 2      # reject empty/whitespace


@dataclass
class InputCheckResult:
    safe: bool
    risk: RiskResult
    threats: list[str] = field(default_factory=list)
    reason: str = ""
    sanitized_prompt: str = ""   # original prompt if safe, empty string if blocked


class InputGuardrail:
    """
    Validates prompts before they reach Gemini or Groq.
    Used in: llm_router.py (wraps all LLM clients)
    """

    def __init__(self):
        self.scorer = RiskScorer()

    def validate(self, prompt: str, module_id: str = "unknown") -> InputCheckResult:
        """
        Full input validation pipeline.

        Args:
            prompt:    The raw user/module prompt string
            module_id: Which SDLC module is sending this (for audit logs)

        Returns:
            InputCheckResult — check .safe before proceeding
        """
        threats: list[str] = []

        # ── 1. Sanity checks ─────────────────────────────────────────────────
        if not prompt or len(prompt.strip()) < MIN_PROMPT_LENGTH:
            threats.append("EMPTY_INPUT")

        if len(prompt) > MAX_PROMPT_LENGTH:
            threats.append("OVERSIZED_INPUT")
            # Truncate for further analysis (don't bail yet)
            prompt = prompt[:MAX_PROMPT_LENGTH]

        # ── 2. Prompt injection detection ────────────────────────────────────
        injection_hits = find_matches(prompt, PROMPT_INJECTION_PATTERNS)
        if injection_hits:
            threats.append(f"PROMPT_INJECTION")
            log.warning("input_injection_detected", module=module_id, hits=injection_hits[:2])

        # ── 3. Jailbreak detection ───────────────────────────────────────────
        jailbreak_hits = find_matches(prompt, JAILBREAK_PATTERNS)
        if jailbreak_hits:
            threats.append("JAILBREAK")
            log.warning("input_jailbreak_detected", module=module_id, hits=jailbreak_hits[:2])

        # ── 4. Encoded payload detection ────────────────────────────────────
        encoded_hits = find_matches(prompt, ENCODED_ATTACK_PATTERNS)
        if encoded_hits:
            threats.append("ENCODED_ATTACK")
            log.warning("input_encoded_attack", module=module_id, hits=encoded_hits[:2])

        # ── 5. Indirect injection (script/template tags) ─────────────────────
        indirect_hits = find_matches(prompt, INDIRECT_INJECTION_PATTERNS)
        if indirect_hits:
            threats.append("INDIRECT_INJECTION")
            log.warning("input_indirect_injection", module=module_id, hits=indirect_hits[:2])

        # ── Score & decide ───────────────────────────────────────────────────
        risk = self.scorer.score(threats, context=f"input:{module_id}")
        safe = risk.action != "block"

        log.info(
            "input_guardrail_result",
            module=module_id,
            safe=safe,
            level=risk.level,
            threats=threats,
            prompt_preview=prompt[:60],
        )

        return InputCheckResult(
            safe=safe,
            risk=risk,
            threats=threats,
            reason=risk.reason if threats else "Input validated",
            sanitized_prompt=prompt if safe else "",
        )


# ── Module-level singleton (import and reuse) ─────────────────────────────────
input_guardrail = InputGuardrail()
