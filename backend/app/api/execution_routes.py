"""
execution_routes.py — Workflow Run API

WHY THIS FILE:
  Separate from workflow_routes.py because "running" a workflow is a
  fundamentally different operation from "defining" one. Runs have their
  own lifecycle: pending → running → complete/failed.

  The /stream endpoint uses Server-Sent Events (SSE) so the React
  frontend can display live log output without polling.

ENDPOINTS:
  POST /executions/{workflow_id}/run   — start a new run
  GET  /executions/{run_id}            — get run status + results
  GET  /executions/{run_id}/stream     — SSE stream of live logs
  GET  /executions/workflow/{id}       — all runs for a workflow
  POST /executions/{run_id}/cancel     — cancel a running workflow
"""

import asyncio
import json
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from app.dependencies import get_db
from app.services.execution_service import ExecutionService
from app.schemas.execution_schema import RunRequest, RunResponse

router = APIRouter()


@router.post("/{workflow_id}/run", response_model=RunResponse, status_code=202)
async def start_run(
    workflow_id: int,
    payload: RunRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Triggers async workflow execution.
    Returns 202 Accepted immediately — the run happens in the background.
    WHY 202: LLM workflows take 10-60 seconds. Client polls /status or streams /logs.
    """
    svc = ExecutionService(db)
    run = await svc.start_run(workflow_id, payload)
    return run


@router.get("/{run_id}", response_model=RunResponse)
async def get_run(run_id: int, db: AsyncSession = Depends(get_db)):
    svc = ExecutionService(db)
    run = await svc.get_run(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    return run


@router.get("/{run_id}/stream")
async def stream_logs(run_id: int, db: AsyncSession = Depends(get_db)):
    """
    Server-Sent Events stream of live execution logs.

    WHY SSE over WebSockets:
    - SSE is unidirectional (server → client) which is all we need for logs
    - Works over plain HTTP/2, no protocol upgrade needed
    - Browsers handle reconnection automatically
    - Simpler than WebSockets for this use case
    """
    svc = ExecutionService(db)

    async def event_generator():
        async for log_entry in svc.stream_run_logs(run_id):
            yield f"data: {json.dumps(log_entry)}\n\n"
        yield "data: {\"type\": \"done\"}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",  # Disables Nginx buffering for real-time streaming
        },
    )


@router.get("/workflow/{workflow_id}", response_model=list[RunResponse])
async def list_runs_for_workflow(workflow_id: int, db: AsyncSession = Depends(get_db)):
    svc = ExecutionService(db)
    return await svc.list_runs(workflow_id)


@router.post("/{run_id}/cancel", status_code=202)
async def cancel_run(run_id: int, db: AsyncSession = Depends(get_db)):
    svc = ExecutionService(db)
    await svc.cancel_run(run_id)
    return {"status": "cancellation_requested"}


@router.delete("/{run_id}", status_code=204)
async def delete_run(run_id: int, db: AsyncSession = Depends(get_db)):
    """Delete a single execution run and its module runs."""
    svc = ExecutionService(db)
    deleted = await svc.delete_run(run_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Run not found")


@router.post("/{run_id}/approve", status_code=202)
async def approve_run(run_id: int):
    """Human approval: signal the execution engine to proceed."""
    ExecutionService.approve_run(run_id)
    return {"status": "approved"}


@router.post("/{run_id}/reject", status_code=202)
async def reject_run(run_id: int, body: dict | None = None):
    """Human rejection: signal the execution engine to retry with feedback."""
    feedback = (body or {}).get("feedback", "")
    ExecutionService.reject_run(run_id, feedback=feedback)
    return {"status": "rejected"}
