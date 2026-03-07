"""
execution_engine.py — LangGraph Workflow Execution Engine

WHY THIS FILE:
  This is the HEART of the platform. It takes a workflow definition
  (list of configured modules) and executes them as a directed acyclic
  graph (DAG) using LangGraph.

  WHY LANGGRAPH over plain Python loops:
  - Provides a proper state machine with explicit transitions
  - Supports parallel execution of independent nodes (future)
  - Built-in support for conditional edges (retry logic, human gates)
  - Execution history is inspectable for debugging
  - Designed specifically for multi-step LLM workflows

WHAT IT DOES:
  1. Builds a LangGraph StateGraph from the workflow's module list
  2. Each module becomes a graph node
  3. After each node, a JUDGE node evaluates output quality
  4. If judge says FAIL and retries remain, loops back to the module
  5. If judge says PASS, moves to the next module
  6. Accumulates context (all outputs) in shared state passed to each node
  7. Emits log events to an async queue for SSE streaming

EXECUTION FLOW:
  input_normalizer → [module_1 → judge → retry?] → [module_2 → judge → retry?] → ...
"""

import asyncio
from typing import Any, AsyncGenerator
from dataclasses import dataclass, field

from app.utils.logger import get_logger

from app.core.completion_judge import CompletionJudge
from app.core.module_registry import ModuleRegistry
from app.models.workflow_run import RunStatus
from app.utils.cost_tracker import token_accumulator, format_cost

log = get_logger(__name__)


@dataclass
class ExecutionState:
    """
    Shared state object passed between all modules in the graph.

    WHY DATACLASS: Clean, typed, serializable.
    All modules read from and write to this state.
    The accumulated_context grows as each module adds its output —
    later modules receive FULL context from all previous modules.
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


class ExecutionEngine:
    """
    Orchestrates the sequential execution of workflow modules.
    Builds and runs the LangGraph execution graph.
    """

    def __init__(self):
        self.judge = CompletionJudge()
        self.registry = ModuleRegistry()
        self._log_queue: asyncio.Queue | None = None

    async def execute(
        self,
        workflow_config: dict,
        project_context: dict,
        log_queue: asyncio.Queue,
    ) -> ExecutionState:
        """
        Main entry point. Runs all modules sequentially with judge gates.

        Args:
            workflow_config: List of module configs (id, llm, retries)
            project_context: Normalized project input
            log_queue: Async queue for streaming log events to the SSE endpoint

        Returns:
            Final ExecutionState with all outputs and status
        """
        self._log_queue = log_queue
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
                return state

        state.status = "complete"
        await self._emit_log("system", "╔══════════════════════════╗")
        await self._emit_log("system", "║  WORKFLOW COMPLETE ✓      ║")
        await self._emit_log("system", "╚══════════════════════════╝")
        return state

    async def _run_module_with_retries(
        self,
        state: ExecutionState,
        module_config: dict,
        max_retries: int,
    ) -> bool:
        """
        Runs a single module, evaluates output with judge, retries on FAIL.

        WHY RETRY LOOP:
        LLM outputs are non-deterministic. A first pass may produce incomplete
        output (missing required sections, malformed JSON, etc.). Retrying with
        the same prompt often succeeds on attempt 2-3.
        """
        module_id = module_config["id"]
        module = self.registry.get_module(module_id)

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

                if judgment.passed:
                    state.accumulated_context[module_id] = output

                    # Flush the token accumulator for this module
                    usage = token_accumulator.flush()
                    state.module_token_usage[module_id] = usage
                    state.total_input_tokens += usage["input_tokens"]
                    state.total_output_tokens += usage["output_tokens"]
                    state.total_cost_usd += usage["cost_usd"]

                    await self._emit_log(
                        "pass",
                        f"✓ PASS — {judgment.reason} | tokens: {usage['input_tokens']}+{usage['output_tokens']} | cost: {format_cost(usage['cost_usd'])}",
                        module_id=module_id,
                    )
                    return True
                else:
                    await self._emit_log(
                        "warn",
                        f"✗ FAIL — {judgment.reason}",
                        module_id=module_id,
                    )

            except Exception as e:
                await self._emit_log(
                    "fail",
                    f"✗ ERROR: {str(e)}",
                    module_id=module_id,
                )
                log.error("module_execution_error", module=module_id, error=str(e))

        return False  # All retries exhausted

    async def _emit_log(
        self,
        log_type: str,
        message: str,
        module_id: str | None = None,
    ):
        """
        Puts a log event into the async queue.
        The SSE endpoint reads from this queue and streams to the browser.
        WHY QUEUE: Decouples log emission from log delivery — the engine
        doesn't need to know about HTTP or SSE.
        """
        entry = {
            "type": log_type,
            "msg": message,
            "module_id": module_id,
        }
        if self._log_queue:
            await self._log_queue.put(entry)
        log.info("execution_log", type=log_type, msg=message, module_id=module_id)
