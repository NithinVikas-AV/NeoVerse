"""
workflow_routes.py — Workflow CRUD API

WHY THIS FILE:
  Exposes REST endpoints for creating, reading, updating, and deleting
  workflow DEFINITIONS (not runs — that's execution_routes.py).

  A workflow definition is the blueprint: which modules, in what order,
  with what LLM and retry config. It's saved to the DB so users can
  run the same workflow multiple times.

ENDPOINTS:
  GET    /workflows          — list all saved workflows
  POST   /workflows          — create a new workflow
  GET    /workflows/{id}     — get single workflow with its modules
  PUT    /workflows/{id}     — update workflow config
  DELETE /workflows/{id}     — delete workflow
  GET    /workflows/{id}/export — export as portable JSON
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.dependencies import get_db
from app.services.workflow_service import WorkflowService
from app.schemas.workflow_schema import WorkflowCreate, WorkflowUpdate, WorkflowResponse

router = APIRouter()


@router.get("/", response_model=list[WorkflowResponse])
async def list_workflows(db: AsyncSession = Depends(get_db)):
    svc = WorkflowService(db)
    return await svc.list_workflows()


@router.post("/", response_model=WorkflowResponse, status_code=201)
async def create_workflow(payload: WorkflowCreate, db: AsyncSession = Depends(get_db)):
    svc = WorkflowService(db)
    return await svc.create_workflow(payload)


@router.get("/{workflow_id}", response_model=WorkflowResponse)
async def get_workflow(workflow_id: int, db: AsyncSession = Depends(get_db)):
    svc = WorkflowService(db)
    wf = await svc.get_workflow(workflow_id)
    if not wf:
        raise HTTPException(status_code=404, detail="Workflow not found")
    return wf


@router.put("/{workflow_id}", response_model=WorkflowResponse)
async def update_workflow(
    workflow_id: int, payload: WorkflowUpdate, db: AsyncSession = Depends(get_db)
):
    svc = WorkflowService(db)
    wf = await svc.update_workflow(workflow_id, payload)
    if not wf:
        raise HTTPException(status_code=404, detail="Workflow not found")
    return wf


@router.delete("/{workflow_id}", status_code=204)
async def delete_workflow(workflow_id: int, db: AsyncSession = Depends(get_db)):
    svc = WorkflowService(db)
    deleted = await svc.delete_workflow(workflow_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Workflow not found")


@router.get("/{workflow_id}/export")
async def export_workflow(workflow_id: int, db: AsyncSession = Depends(get_db)):
    """
    Export workflow as portable JSON.
    WHY: Enables version control, sharing between teams, and CI/CD import.
    """
    svc = WorkflowService(db)
    return await svc.export_workflow(workflow_id)


@router.post("/import", response_model=WorkflowResponse, status_code=201)
async def import_workflow(payload: dict, db: AsyncSession = Depends(get_db)):
    """
    Import workflow from exported JSON.
    Accepts the JSON produced by the /export endpoint.
    """
    svc = WorkflowService(db)
    return await svc.import_workflow(payload)
