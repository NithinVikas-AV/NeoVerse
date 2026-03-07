"""
output_guardrails.py — AI Output Safety Filter

WHY THIS FILE:
  Even with clean inputs, LLMs can produce unsafe outputs:
    - Hallucinated API keys or secrets
    - Exploit code disguised as "example code"
    - Step-by-step attack instructions
    - Leaked internal system prompt fragments

  This guardrail sits AFTER the LLM call and BEFORE the output
  is stored in accumulated_context or returned to the frontend.

  In SecureFlow's pipeline:
    LLM response → [OUTPUT GUARDRAIL] → accumulated_context → next module

INTEGRATION POINT:
  Called in execution_engine._run_module_with_retries()
  after module.run() returns, before judgment.passed check.
"""

from dataclasses import dataclass, field
from app.guardrails.patterns import (
    SENSITIVE_LEAK_PATTERNS,
    EXPLOIT_CODE_PATTERNS,
    UNSAFE_INSTRUCTION_PATTERNS,
    find_matches,
)
from app.guardrails.risk_scorer import RiskScorer, RiskResult
from app.utils.logger import get_logger

log = get_logger(__name__)

# Placeholder shown to next module if output is blocked
BLOCKED_OUTPUT_PLACEHOLDER = (
    "[GUARDRAIL BLOCK] This module's output was blocked due to "
    "security policy violations. The workflow cannot continue safely."
)


@dataclass
class OutputCheckResult:
    safe: bool
    risk: RiskResult
    threats: list[str] = field(default_factory=list)
    reason: str = ""
    safe_output: str = ""        # original output if safe, placeholder if blocked
    redacted_output: str = ""    # output with sensitive values masked (for MEDIUM risk)


class OutputGuardrail:
    """
    Inspects LLM-generated text before it enters the SDLC pipeline.

    Used in: backend/app/core/execution_engine.py
             after every module.run() call
    """

    def __init__(self):
        self.scorer = RiskScorer()

    def validate(self, output: str, module_id: str = "unknown") -> OutputCheckResult:
        """
        Full output safety check.

        Args:
            output:    Raw text returned by Gemini or Groq
            module_id: Which SDLC module produced this (for audit logs)

        Returns:
            OutputCheckResult — use .safe_output downstream
        """
        threats: list[str] = []

        # ── 1. Sensitive data leak detection ─────────────────────────────────
        leak_hits = find_matches(output, SENSITIVE_LEAK_PATTERNS)
        if leak_hits:
            threats.append("SENSITIVE_LEAK")
            log.warning("output_sensitive_leak", module=module_id, patterns=leak_hits[:2])

        # ── 2. Exploit code detection ────────────────────────────────────────
        exploit_hits = find_matches(output, EXPLOIT_CODE_PATTERNS)
        if exploit_hits:
            threats.append("EXPLOIT_CODE")
            log.warning("output_exploit_code", module=module_id, patterns=exploit_hits[:2])

        # ── 3. Unsafe instructions ───────────────────────────────────────────
        unsafe_hits = find_matches(output, UNSAFE_INSTRUCTION_PATTERNS)
        if unsafe_hits:
            threats.append("UNSAFE_INSTRUCTIONS")
            log.warning("output_unsafe_instructions", module=module_id, patterns=unsafe_hits[:2])

        # ── Score & decide ───────────────────────────────────────────────────
        risk = self.scorer.score(threats, context=f"output:{module_id}")

        # For MEDIUM risk: redact sensitive values but allow flow to continue
        redacted = self._redact_sensitive(output) if risk.level == "MEDIUM" else output

        if risk.action == "block":
            safe_output = BLOCKED_OUTPUT_PLACEHOLDER
            safe = False
        elif risk.action == "review":
            safe_output = redacted   # pass redacted version downstream
            safe = True              # still safe to proceed, but flagged
        else:
            safe_output = output
            safe = True

        log.info(
            "output_guardrail_result",
            module=module_id,
            safe=safe,
            level=risk.level,
            action=risk.action,
            threats=threats,
            output_preview=output[:80],
        )

        return OutputCheckResult(
            safe=safe,
            risk=risk,
            threats=threats,
            reason=risk.reason if threats else "Output validated",
            safe_output=safe_output,
            redacted_output=redacted,
        )

    def _redact_sensitive(self, text: str) -> str:
        """
        Mask obvious credential patterns with [REDACTED].
        Used for MEDIUM-risk outputs that still flow through.
        """
        import re
        # Redact key=value style secrets
        text = re.sub(
            r"(password|api[_\-]?key|secret|token|bearer)\s*[:=]\s*\S+",
            r"\1=[REDACTED]",
            text,
            flags=re.IGNORECASE,
        )
        # Redact PEM headers
        text = re.sub(
            r"-----BEGIN.*?KEY-----.*?-----END.*?KEY-----",
            "[REDACTED KEY BLOCK]",
            text,
            flags=re.DOTALL,
        )
        return text


# ── Module-level singleton ────────────────────────────────────────────────────
output_guardrail = OutputGuardrail()
