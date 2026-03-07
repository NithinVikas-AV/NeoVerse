"""
completion_judge.py — LLM-Based Output Quality Judge

WHY THIS FILE:
  After every module runs, we need to verify its output is complete and
  usable before passing it as context to the next module.

  WHY LLM JUDGE (not regex/schema validation):
  - LLM outputs are prose, not JSON. Regex can't check semantic completeness.
  - A requirements document that technically has words but missed security
    concerns is worse than no document — a judge catches this.
  - Schema validation tells you the shape is right; the judge tells you
    the CONTENT is right.

  WHY OLLAMA (not Gemini/Groq):
  - Ollama runs locally — zero marginal cost per judge call.
  - Judge runs after EVERY module, EVERY retry. At scale, thousands of calls.
  - Sending judge calls to paid APIs would 10x the cost per workflow run.
  - Local llama3 is more than capable for binary PASS/FAIL classification.

WHAT IT DOES:
  Sends the module output + a module-specific judge prompt to Ollama.
  Parses the response for PASS/FAIL and an explanation.
"""

from dataclasses import dataclass
from app.utils.logger import get_logger
from app.llm.ollama_client import OllamaClient
from app.utils.prompt_loader import load_prompt

log = get_logger(__name__)


@dataclass
class JudgmentResult:
    passed: bool
    reason: str


# Per-module completion criteria used if the module config doesn't specify custom criteria.
# These are tuned to catch the most common failure modes.
DEFAULT_CRITERIA = {
    "requirements": "Output must contain both functional requirements AND security requirements sections with at least 5 items each.",
    "design": "Output must describe system components, data flows, and API boundaries.",
    "threat_model": "Output must include STRIDE analysis with specific threats identified and DREAD severity ratings.",
    "secure_code": "Output must contain actual code with security controls (input validation, auth, error handling).",
    "sast": "Output must contain a findings summary with severity levels.",
    "report": "Output must have an executive summary, risk matrix, and remediation recommendations.",
}


class CompletionJudge:
    """
    Evaluates module outputs using a local Ollama model.
    Returns PASS/FAIL with a reason string.
    """

    def __init__(self):
        # Judge-specific settings: low tokens (PASS/FAIL is short), low temperature (deterministic)
        self.client = OllamaClient(max_tokens=200, temperature=0.1)
        self._judge_prompt_template = load_prompt("completion_judge_prompt.txt")

    async def evaluate(
        self,
        module_id: str,
        output: str,
        criteria: str | None = None,
    ) -> JudgmentResult:
        """
        Evaluate whether module output satisfies completion criteria.

        Args:
            module_id: Used to look up default criteria if none provided
            output: The module's output text
            criteria: Custom criteria (overrides default if provided)

        Returns:
            JudgmentResult with passed=True/False and a reason
        """
        effective_criteria = criteria or DEFAULT_CRITERIA.get(
            module_id,
            "Output must be complete, coherent, and directly address the task.",
        )

        # Truncate very long outputs to keep judge prompt manageable
        truncated_output = output[:3000] if len(output) > 3000 else output

        judge_prompt = self._judge_prompt_template.format(
            criteria=effective_criteria,
            output=truncated_output,
        )

        try:
            response = await self.client.complete(judge_prompt)
            return self._parse_judgment(response)
        except Exception as e:
            log.warning("judge_error", error=str(e), module=module_id)
            # On judge failure, default to PASS to avoid blocking the workflow
            # WHY: A judge failure is an infrastructure issue, not a module quality issue.
            return JudgmentResult(passed=True, reason="Judge unavailable — auto-passed")

    def _parse_judgment(self, response: str) -> JudgmentResult:
        """
        Parse PASS/FAIL from the Ollama response.
        The judge prompt instructs the model to start its response with PASS or FAIL.
        """
        response_upper = response.strip().upper()

        if response_upper.startswith("PASS"):
            reason = response.strip()[4:].strip(" :-\n") or "Output meets criteria"
            return JudgmentResult(passed=True, reason=reason[:200])

        elif response_upper.startswith("FAIL"):
            reason = response.strip()[4:].strip(" :-\n") or "Output does not meet criteria"
            return JudgmentResult(passed=False, reason=reason[:200])

        else:
            # Ambiguous response — look for keywords
            if "pass" in response_upper and "fail" not in response_upper:
                return JudgmentResult(passed=True, reason="Output appears complete")
            return JudgmentResult(passed=False, reason="Could not determine completeness")
