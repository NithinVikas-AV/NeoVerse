"""
services/execution_service.py — Execution Service

WHY THIS FILE:
  Sits between the API routes and the execution engine.
  Handles DB operations for runs: creating run records, updating status,
  saving results, streaming logs from the queue.

  WHY SERVICE LAYER:
  Routes handle HTTP; services handle business logic.
  This separation makes it easy to test execution logic without HTTP.

WHAT IT DOES:
  - Creates WorkflowRun records in the DB
  - Starts background execution via asyncio.create_task
  - Provides an async generator for streaming log events (SSE)
  - Updates run status as execution progresses
"""

import asyncio
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.utils.logger import get_logger

from app.models.workflow_run import WorkflowRun, RunStatus
from app.models.module_run import ModuleRun
from app.models.workflow import Workflow
from app.core.execution_engine import ExecutionEngine
from app.schemas.execution_schema import RunRequest
from app.db.session import AsyncSessionLocal

log = get_logger(__name__)

# Per-run log queues: run_id → asyncio.Queue
# WHY DICT: The SSE endpoint polls this queue; the engine writes to it.
# A global dict (scoped to the process) provides the connection.
_run_queues: dict[int, asyncio.Queue] = {}

# Human approval gates: run_id → asyncio.Event
# Set by the approve_run API endpoint, awaited by the execution engine.
_approval_events: dict[int, asyncio.Event] = {}
_rejection_flags: dict[int, bool] = {}
_rejection_feedback: dict[int, str] = {}


class ExecutionService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def start_run(self, workflow_id: int, request: RunRequest) -> WorkflowRun:
        """
        Create a run record and launch execution in the background.
        Returns the run record immediately (before execution completes).
        """
        # Load workflow
        result = await self.db.execute(
            select(Workflow)
            .options(selectinload(Workflow.modules))
            .where(Workflow.id == workflow_id)
        )
        workflow = result.scalar_one_or_none()
        if not workflow:
            raise ValueError(f"Workflow {workflow_id} not found")

        # Create run record
        run = WorkflowRun(
            workflow_id=workflow_id,
            status=RunStatus.PENDING,
            project_input=request.project_input,
            started_at=datetime.now(timezone.utc),
        )
        self.db.add(run)
        await self.db.flush()
        run_id = run.id

        # Create log queue for this run
        queue: asyncio.Queue = asyncio.Queue(maxsize=1000)
        _run_queues[run_id] = queue

        # Build workflow config from DB
        workflow_config = {
            "modules": [
                {
                    "id": m.module_id,
                    "llm": m.llm_provider,
                    "retries": m.retry_limit,
                    "completion_criteria": m.completion_criteria,
                    "require_approval": getattr(m, 'require_approval', False),
                }
                for m in sorted(workflow.modules, key=lambda x: x.position)
            ]
        }

        # Launch execution in background
        # WHY create_task: We return the run record immediately (202 Accepted).
        # The actual execution happens asynchronously.
        asyncio.create_task(
            self._execute_in_background(run_id, workflow_config, request.project_input)
        )

        # reload run with eager-loaded relationships
        result = await self.db.execute(
            select(WorkflowRun)
            .options(selectinload(WorkflowRun.module_runs))
            .where(WorkflowRun.id == run_id)
        )

        run = result.scalar_one()

        return run

    async def _execute_in_background(
        self, run_id: int, workflow_config: dict, project_input: dict
    ):
        """Background task: runs the workflow and updates DB on completion."""
        queue = _run_queues.get(run_id)
        engine = ExecutionEngine()

        try:
            state = await engine.execute(
                workflow_config, project_input, queue,
                run_id=run_id,
                approval_events=_approval_events,
                rejection_flags=_rejection_flags,
                rejection_feedback=_rejection_feedback,
            )

            # Use a fresh independent session — the request session is already closed
            async with AsyncSessionLocal() as session:
                run = await session.get(WorkflowRun, run_id)
                if run:
                    run.status = state.status
                    run.results = state.accumulated_context
                    run.completed_at = datetime.now(timezone.utc)
                    if state.error:
                        run.error_message = state.error

                    # ── Save cost tracking data from ExecutionState ────────────
                    run.total_input_tokens = state.total_input_tokens
                    run.total_output_tokens = state.total_output_tokens
                    run.estimated_cost_usd = state.total_cost_usd

                    # ── Save post-workflow scores ──────────────────────────────
                    run.security_score = state.security_score
                    run.accuracy_score = state.accuracy_score
                    run.semgrep_results = state.semgrep_results

                    # ── Create ModuleRun records for per-module tracking ───────
                    for i, mod_cfg in enumerate(workflow_config.get("modules", [])):
                        mod_id = mod_cfg["id"]
                        usage = state.module_token_usage.get(mod_id, {})
                        module_run = ModuleRun(
                            workflow_run_id=run_id,
                            module_id=mod_id,
                            status="complete" if mod_id in state.accumulated_context else "failed",
                            output=state.accumulated_context.get(mod_id, ""),
                            llm_provider=usage.get("provider", mod_cfg.get("llm", "")),
                            retry_count=state.retry_counts.get(mod_id, 0),
                            input_tokens=usage.get("input_tokens", 0),
                            output_tokens=usage.get("output_tokens", 0),
                        )
                        session.add(module_run)

                    await session.commit()

        except Exception as e:
            log.error("background_execution_error", run_id=run_id, error=str(e))
            try:
                async with AsyncSessionLocal() as session:
                    run = await session.get(WorkflowRun, run_id)
                    if run:
                        run.status = RunStatus.FAILED
                        run.error_message = str(e)
                        run.completed_at = datetime.now(timezone.utc)
                        await session.commit()
            except Exception:
                pass
        finally:
            # Signal the SSE stream that we're done
            if queue:
                await queue.put(None)  # Sentinel value

    async def get_run(self, run_id: int) -> WorkflowRun | None:
        result = await self.db.execute(
            select(WorkflowRun)
            .options(selectinload(WorkflowRun.module_runs))
            .where(WorkflowRun.id == run_id)
        )
        return result.scalar_one_or_none()

    async def list_runs(self, workflow_id: int) -> list[WorkflowRun]:
        result = await self.db.execute(
            select(WorkflowRun)
            .options(selectinload(WorkflowRun.module_runs))
            .where(WorkflowRun.workflow_id == workflow_id)
            .order_by(WorkflowRun.created_at.desc())
        )
        return result.scalars().all()

    async def stream_run_logs(self, run_id: int):
        """
        Async generator that yields log entries as they are emitted.
        Used by the SSE endpoint.
        WHY GENERATOR: The SSE endpoint iterates this generator and sends
        each yielded entry to the browser.
        """
        queue = _run_queues.get(run_id)
        if not queue:
            # Run may have already completed — return nothing
            return

        while True:
            entry = await queue.get()
            if entry is None:  # Sentinel — execution complete
                break
            yield entry

        # Cleanup
        _run_queues.pop(run_id, None)

    async def cancel_run(self, run_id: int):
        """Request cancellation by putting a sentinel in the queue."""
        run = await self.get_run(run_id)
        if run and run.status == RunStatus.RUNNING:
            run.status = RunStatus.CANCELLED

    async def delete_run(self, run_id: int) -> bool:
        """Delete a single run record and its module runs."""
        run = await self.get_run(run_id)
        if not run:
            return False
        await self.db.delete(run)
        return True

    @staticmethod
    def approve_run(run_id: int):
        """Signal the execution engine to proceed past a human approval gate."""
        event = _approval_events.get(run_id)
        if event:
            event.set()

    @staticmethod
    def reject_run(run_id: int, feedback: str = ""):
        """Signal the execution engine to retry at a human approval gate."""
        _rejection_flags[run_id] = True
        _rejection_feedback[run_id] = feedback
        event = _approval_events.get(run_id)
        if event:
            event.set()
