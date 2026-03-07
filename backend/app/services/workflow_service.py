"""
services/workflow_service.py — Workflow Business Logic

WHY THIS FILE:
  Bridges the API routes and the workflow manager (DB layer).
  Handles conversion between Pydantic schemas and ORM models.
"""

from sqlalchemy.ext.asyncio import AsyncSession
from app.core.workflow_manager import WorkflowManager
from app.schemas.workflow_schema import WorkflowCreate, WorkflowUpdate
from datetime import datetime, timezone


class WorkflowService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.manager = WorkflowManager(db)

    async def create_workflow(self, payload: WorkflowCreate):
        return await self.manager.create(
            name=payload.name,
            description=payload.description,
            modules=[m.model_dump() for m in payload.modules],
        )

    async def get_workflow(self, workflow_id: int):
        return await self.manager.get(workflow_id)

    async def list_workflows(self):
        return await self.manager.list_all()

    async def update_workflow(self, workflow_id: int, payload: WorkflowUpdate):
        updates = payload.model_dump(exclude_none=True)
        if "modules" in updates:
            updates["modules"] = [m for m in updates["modules"]]
        return await self.manager.update(workflow_id, updates)

    async def delete_workflow(self, workflow_id: int):
        return await self.manager.delete(workflow_id)

    async def export_workflow(self, workflow_id: int) -> dict:
        """Export workflow as portable JSON for version control / sharing."""
        wf = await self.manager.get(workflow_id)
        if not wf:
            return {}
        return {
            "schema_version": "1.0",
            "exported_at": datetime.now(timezone.utc).isoformat(),
            "workflow": {
                "name": wf.name,
                "description": wf.description,
                "modules": [
                    {
                        "id": m.module_id,
                        "position": m.position,
                        "llm": m.llm_provider,
                        "retries": m.retry_limit,
                    }
                    for m in wf.modules
                ],
            },
        }
