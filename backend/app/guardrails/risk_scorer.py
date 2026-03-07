"""
risk_scorer.py — Risk Scoring Engine

WHY THIS FILE:
  Aggregates threat signals from input, context, and output guardrails
  into a single normalized risk score and maps it to an action.

  LOW   (0.0–0.49) → allow    : clean prompt, proceed normally
  MEDIUM(0.5–0.79) → review   : flag for audit log, still proceed
  HIGH  (0.8–1.0)  → block    : reject immediately, do not call LLM

  WHY NOT JUST BOOLEAN:
  Some threats are ambiguous (e.g. oversized input, base64 in code context).
  A score lets us tune thresholds without changing logic.
"""

from dataclasses import dataclass
from app.utils.logger import get_logger

log = get_logger(__name__)

# Threat type → weight (0.0–1.0)
THREAT_WEIGHTS: dict[str, float] = {
    "PROMPT_INJECTION":         0.95,
    "JAILBREAK":                0.90,
    "INDIRECT_INJECTION":       0.85,
    "ENCODED_ATTACK":           0.80,
    "CONTEXT_INJECTION":        0.80,
    "EXPLOIT_CODE":             1.00,
    "SENSITIVE_LEAK":           0.90,
    "UNSAFE_INSTRUCTIONS":      0.85,
    "OVERSIZED_INPUT":          0.30,
    "EMPTY_INPUT":              0.20,
}


@dataclass
class RiskResult:
    score: float        # 0.0–1.0
    level: str          # "LOW" | "MEDIUM" | "HIGH"
    action: str         # "allow" | "review" | "block"
    threats: list[str]
    reason: str


class RiskScorer:
    def __init__(self, high_threshold: float = 0.80, medium_threshold: float = 0.50):
        self.high_threshold = high_threshold
        self.medium_threshold = medium_threshold

    def score(self, threats: list[str], context: str = "") -> RiskResult:
        """
        Args:
            threats: List of threat type strings (e.g. ["PROMPT_INJECTION", "JAILBREAK"])
            context: Optional context label for logging (e.g. module name)

        Returns:
            RiskResult with score, level, action, and reason
        """
        if not threats:
            return RiskResult(
                score=0.0, level="LOW", action="allow",
                threats=[], reason="No threats detected"
            )

        # Use the maximum weight across all detected threats
        max_score = 0.0
        for threat in threats:
            # Extract base threat type (strip detail after ":")
            base_type = threat.split(":")[0].strip()
            weight = THREAT_WEIGHTS.get(base_type, 0.5)
            max_score = max(max_score, weight)

        # Compound penalty: multiple threats push score up slightly
        if len(threats) > 1:
            max_score = min(1.0, max_score + 0.05 * (len(threats) - 1))

        # Map to level and action
        if max_score >= self.high_threshold:
            level, action = "HIGH", "block"
        elif max_score >= self.medium_threshold:
            level, action = "MEDIUM", "review"
        else:
            level, action = "LOW", "allow"

        reason = f"{len(threats)} threat(s) detected: {', '.join(threats[:3])}"

        log.info(
            "risk_scored",
            score=round(max_score, 3),
            level=level,
            action=action,
            threats=threats,
            context=context,
        )

        return RiskResult(
            score=round(max_score, 3),
            level=level,
            action=action,
            threats=threats,
            reason=reason,
        )
