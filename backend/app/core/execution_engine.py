"""
execution_engine.py — Workflow Execution Engine

WHY THIS FILE:
  This is the HEART of the platform. It takes a workflow definition
  (list of configured modules) and executes them sequentially.

WHAT IT DOES:
  1. Each module runs in sequence
  2. After each module, a JUDGE evaluates output quality
  3. If judge says FAIL and retries remain, loops back to the module
  4. If judge says PASS, moves to the next module
  5. If require_approval is set, pauses for human approval via SSE
  6. Accumulates context (all outputs) in shared state passed to each node
  7. Emits log events to an async queue for SSE streaming

EXECUTION FLOW:
  [module_1 → judge → approval? → retry?] → [module_2 → judge → approval?] → ...
"""

import asyncio
from typing import Any, AsyncGenerator
from dataclasses import dataclass, field

from app.utils.logger import get_logger

from app.core.completion_judge import CompletionJudge
from app.core.module_registry import ModuleRegistry
from app.models.workflow_run import RunStatus
from app.utils.cost_tracker import token_accumulator, format_cost
from app.llm.llm_router import GuardrailBlockError
from app.utils.bandit_scanner import BanditScanner

log = get_logger(__name__)


@dataclass
class ExecutionState:
    """
    Shared state object passed between all modules in the graph.
    """
    project_context: dict = field(default_factory=dict)
    accumulated_context: dict = field(default_factory=dict)  # key: module_id, value: output
    current_module_index: int = 0
    retry_counts: dict = field(default_factory=dict)  # key: module_id, value: attempt count
    logs: list = field(default_factory=list)
    status: str = "running"
    error: str | None = None
    # Per-module token usage: {module_id: {provider, input_tokens, output_tokens, cost_usd}}
    module_token_usage: dict = field(default_factory=dict)
    total_input_tokens: int = 0
    total_output_tokens: int = 0
    total_cost_usd: float = 0.0
    # Post-workflow scoring
    security_score: float | None = None
    accuracy_score: float | None = None
    semgrep_results: dict | None = None


class ExecutionEngine:
    """
    Orchestrates the sequential execution of workflow modules.
    """

    def __init__(self):
        self.judge = CompletionJudge()
        self.registry = ModuleRegistry()
        self._log_queue: asyncio.Queue | None = None
        self._run_id: int | None = None
        self._approval_events: dict | None = None
        self._rejection_flags: dict | None = None
        self._rejection_feedback: dict | None = None

    async def execute(
        self,
        workflow_config: dict,
        project_context: dict,
        log_queue: asyncio.Queue,
        run_id: int | None = None,
        approval_events: dict | None = None,
        rejection_flags: dict | None = None,
        rejection_feedback: dict | None = None,
    ) -> ExecutionState:
        """
        Main entry point. Runs all modules sequentially with judge gates.
        """
        self._log_queue = log_queue
        self._run_id = run_id
        self._approval_events = approval_events
        self._rejection_flags = rejection_flags
        self._rejection_feedback = rejection_feedback
        state = ExecutionState(project_context=project_context)

        await self._emit_log("system", "🚀 Workflow execution started")
        await self._emit_log("info", f"📋 Modules to run: {len(workflow_config['modules'])}")

        for i, module_config in enumerate(workflow_config["modules"]):
            module_id = module_config["id"]
            max_retries = module_config.get("retries", 2)
            state.retry_counts[module_id] = 0

            await self._emit_log(
                "module",
                f"━━━ [{i+1}/{len(workflow_config['modules'])}] {module_id.upper()} ━━━",
                module_id=module_id,
            )

            success = await self._run_module_with_retries(
                state, module_config, max_retries
            )

            if not success:
                state.status = "failed"
                state.error = f"Module {module_id} failed after {max_retries} retries"
                await self._emit_log("fail", f"✗ Workflow failed at module: {module_id}")
                # Still compute scores from whatever outputs we have
                await self._compute_post_run_scores(state)
                return state

        state.status = "complete"
        await self._emit_log("system", "╔══════════════════════════╗")
        await self._emit_log("system", "║  WORKFLOW COMPLETE ✓      ║")
        await self._emit_log("system", "╚══════════════════════════╝")

        # ── Post-workflow scoring ─────────────────────────────────────────
        await self._compute_post_run_scores(state)

        return state

    async def _run_module_with_retries(
        self,
        state: ExecutionState,
        module_config: dict,
        max_retries: int,
    ) -> bool:
        """
        Runs a single module, evaluates output with judge, retries on FAIL.
        If require_approval is set, pauses for human approval after judge PASS.
        On human rejection, retries the module with feedback (uses retry slots).
        """
        module_id = module_config["id"]
        module = self.registry.get_module(module_id)
        feedback_key = f"_human_feedback_{module_id}"

        for attempt in range(1, max_retries + 2):  # +2 = initial attempt + N retries
            if attempt > 1:
                await self._emit_log(
                    "warn",
                    f"↻ Retry {attempt-1}/{max_retries} for {module_id}",
                    module_id=module_id,
                )
                state.retry_counts[module_id] = attempt - 1

            try:
                # ── Run the module ────────────────────────────────────────────
                feedback_in_context = state.accumulated_context.get(feedback_key, "")
                if feedback_in_context:
                    await self._emit_log(
                        "info",
                        f"📝 Injecting human feedback into prompt: \"{feedback_in_context[:100]}{'…' if len(feedback_in_context) > 100 else ''}\"",
                        module_id=module_id,
                    )

                await self._emit_log(
                    "info",
                    f"→ Running {module_id} (provider: {module_config.get('llm', 'default')})",
                    module_id=module_id,
                )

                output = await module.run(
                    project_context=state.project_context,
                    accumulated_context=state.accumulated_context,
                    llm_provider=module_config.get("llm"),
                    log_callback=self._emit_log,
                )

                # Flush the token accumulator NOW — before the judge call
                module_usage = token_accumulator.flush()

                # ── Judge evaluates output ────────────────────────────────────
                await self._emit_log(
                    "llm",
                    "⚖ Ollama judge evaluating output...",
                    module_id=module_id,
                )

                judgment = await self.judge.evaluate(
                    module_id=module_id,
                    output=output,
                    criteria=module_config.get("completion_criteria"),
                )

                # Discard judge tokens (Ollama = free, don't mix with module cost)
                token_accumulator.flush()

                if judgment.passed:
                    state.accumulated_context[module_id] = output

                    usage = module_usage
                    state.module_token_usage[module_id] = usage
                    state.total_input_tokens += usage["input_tokens"]
                    state.total_output_tokens += usage["output_tokens"]
                    state.total_cost_usd += usage["cost_usd"]

                    await self._emit_log(
                        "pass",
                        f"✓ PASS — {judgment.reason} | tokens: {usage['input_tokens']}+{usage['output_tokens']} | cost: ${usage['cost_usd']:.4f}",
                        module_id=module_id,
                        extra={"cost_usd": usage["cost_usd"], "tokens": usage["input_tokens"] + usage["output_tokens"]},
                    )

                    # ── Human approval gate ───────────────────────────────────
                    if module_config.get("require_approval"):
                        approved, feedback = await self._wait_for_approval(module_id, output)
                        if not approved:
                            remaining = max_retries - (attempt - 1)
                            if remaining <= 0:
                                # No retries left — fail the module
                                await self._emit_log(
                                    "fail",
                                    f"✗ Rejected by human — no retries remaining for {module_id}",
                                    module_id=module_id,
                                )
                                state.error = f"Module {module_id} rejected — retries exhausted"
                                return False

                            # Inject human feedback into context for the retry
                            state.accumulated_context[feedback_key] = feedback
                            await self._emit_log(
                                "warn",
                                f"↻ Rejected by human — retrying with feedback ({remaining} retries left): {feedback[:120]}…",
                                module_id=module_id,
                            )
                            # Clear the stored output so the retry overwrites it
                            state.accumulated_context.pop(module_id, None)
                            continue  # next iteration of the retry loop

                    # Clean up any leftover feedback key on success
                    state.accumulated_context.pop(feedback_key, None)
                    return True
                else:
                    await self._emit_log(
                        "warn",
                        f"✗ FAIL — {judgment.reason}",
                        module_id=module_id,
                    )

            except GuardrailBlockError as e:
                await self._emit_log(
                    "warn",
                    f"🛡 GUARDRAIL: {e} — consuming retry",
                    module_id=module_id,
                )
                log.warning(
                    "guardrail_blocked_module_execution",
                    module=module_id,
                    reason=str(e),
                )
                # Consume a retry instead of hard-failing
                continue

            except Exception as e:
                await self._emit_log(
                    "fail",
                    f"✗ ERROR: {str(e)}",
                    module_id=module_id,
                )
                log.error("module_execution_error", module=module_id, error=str(e))

        return False  # All retries exhausted

    async def _wait_for_approval(self, module_id: str, output: str) -> tuple[bool, str]:
        """
        Pause execution and wait for human approval via SSE.
        Returns (True, "") if approved, (False, feedback) if rejected.
        """
        if not self._run_id or self._approval_events is None:
            return True, ""  # No approval mechanism available, auto-approve

        await self._emit_log(
            "system",
            f"⏸ Waiting for human approval on {module_id}...",
            module_id=module_id,
        )

        # Emit a special SSE event that triggers the approval UI
        approval_entry = {
            "type": "approval_required",
            "msg": f"Module {module_id} completed. Approve to continue.",
            "module_id": module_id,
            "output_preview": output[:500] if output else "",
        }
        if self._log_queue:
            await self._log_queue.put(approval_entry)

        # Create an event and wait for it
        event = asyncio.Event()
        self._approval_events[self._run_id] = event

        # Wait indefinitely for approval/rejection
        await event.wait()

        # Cleanup
        self._approval_events.pop(self._run_id, None)

        # Check if rejected
        if self._rejection_flags and self._rejection_flags.pop(self._run_id, False):
            feedback = ""
            if self._rejection_feedback:
                feedback = self._rejection_feedback.pop(self._run_id, "")
            await self._emit_log(
                "fail",
                f"✗ REJECTED by human reviewer" + (f" — feedback: {feedback[:100]}" if feedback else ""),
                module_id=module_id,
            )
            return False, feedback

        await self._emit_log("pass", f"✓ APPROVED by human reviewer", module_id=module_id)
        return True, ""

    async def _emit_log(
        self,
        log_type: str,
        message: str,
        module_id: str | None = None,
        extra: dict | None = None,
    ):
        """
        Puts a log event into the async queue.
        The SSE endpoint reads from this queue and streams to the browser.
        """
        entry = {
            "type": log_type,
            "msg": message,
            "module_id": module_id,
        }
        if extra:
            entry.update(extra)
        if self._log_queue:
            await self._log_queue.put(entry)
        log.info("execution_log", type=log_type, msg=message, module_id=module_id)

    async def _compute_post_run_scores(self, state: ExecutionState):
        """
        Post-workflow analysis:
        1. Security score — Bandit SAST on generated code
        2. Accuracy score — Judge re-evaluates each module on 1-10 scale
        """
        await self._emit_log("system", "━━━ POST-WORKFLOW ANALYSIS ━━━")

        # ── 1. Security Score (Bandit SAST) ──────────────────────────────
        code_output = state.accumulated_context.get("secure_code", "")
        if code_output:
            await self._emit_log("tool", "🛡 Running Bandit SAST on generated code...")
            bandit_result = await BanditScanner.scan(code_output)
            state.security_score = bandit_result.score
            state.semgrep_results = bandit_result.to_dict()

            if bandit_result.error:
                await self._emit_log("warn", f"⚠ Bandit: {bandit_result.error}")
            else:
                sev_str = ", ".join(f"{k}: {v}" for k, v in bandit_result.by_severity.items()) or "none"
                await self._emit_log(
                    "pass" if bandit_result.score >= 70 else "warn",
                    f"📊 Security Score: {bandit_result.score}/100 "
                    f"({bandit_result.total_findings} findings — {sev_str})",
                )
        else:
            await self._emit_log("info", "ℹ No secure_code output — skipping SAST scan")
            state.security_score = None

        # ── 2. Accuracy Score (Judge re-evaluation) ───────────────────────
        await self._emit_log("tool", "⚖ Computing generation accuracy...")
        scores = []
        for module_id, output in state.accumulated_context.items():
            if module_id.startswith("_"):
                continue  # Skip internal keys
            try:
                judgment = await self.judge.evaluate(
                    module_id=module_id,
                    output=output,
                )
                # Map PASS/FAIL to a numeric score
                score = 90 if judgment.passed else 40
                scores.append(score)
            except Exception:
                scores.append(50)  # Default on error

        if scores:
            state.accuracy_score = round(sum(scores) / len(scores), 1)
        else:
            state.accuracy_score = 0.0

        await self._emit_log(
            "pass" if (state.accuracy_score or 0) >= 70 else "warn",
            f"📊 Generation Accuracy: {state.accuracy_score}/100 "
            f"({len(scores)} modules evaluated)",
        )

        await self._emit_log("system", "━━━ ANALYSIS COMPLETE ━━━")
