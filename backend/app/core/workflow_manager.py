"""
workflow_manager.py — Workflow CRUD Operations

WHY THIS FILE:
  Separates data persistence logic from execution logic.
  The execution engine doesn't touch the DB — it just runs modules.
  This manager handles everything DB-related for workflows.

  WHY SEPARATE FROM execution_engine.py:
  - Single responsibility: this file only knows about data, not execution
  - Tests can mock this without needing a DB
  - Future: could be a separate microservice

WHAT IT DOES:
  CRUD for Workflow and WorkflowModule records in PostgreSQL.
  Returns domain model objects, not raw SQLAlchemy rows.
"""

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from sqlalchemy.orm import selectinload
from app.utils.logger import get_logger

from app.models.workflow import Workflow
from app.models.workflow_module import WorkflowModule

from sqlalchemy import select
from sqlalchemy.orm import selectinload

log = get_logger(__name__)


class WorkflowManager:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, name: str, description: str, modules: list[dict]) -> Workflow:
        """
        Creates a workflow with its ordered module list.
        Modules are stored with position ordering so they execute in the right sequence.
        """
        workflow = Workflow(name=name, description=description)
        self.db.add(workflow)
        await self.db.flush()  # Get the ID without committing

        for i, mod_config in enumerate(modules):
            wm = WorkflowModule(
                workflow_id=workflow.id,
                module_id=mod_config["id"],
                position=i,
                llm_provider=mod_config.get("llm"),
                retry_limit=mod_config.get("retries", 2),
                completion_criteria=mod_config.get("completion_criteria"),
                require_approval=mod_config.get("require_approval", False),
            )
            self.db.add(wm)

        await self.db.flush()
        log.info("workflow_created", workflow_id=workflow.id, name=name)
        result = await self.db.execute(
            select(Workflow)
            .options(selectinload(Workflow.modules))
            .where(Workflow.id == workflow.id)
        )

        workflow = result.scalar_one()
        return workflow

    async def get(self, workflow_id: int) -> Workflow | None:
        """
        Loads workflow with all its modules (eager load to avoid N+1 queries).
        WHY selectinload: Lazy loading in async SQLAlchemy causes MissingGreenlet errors.
        """
        result = await self.db.execute(
            select(Workflow)
            .options(selectinload(Workflow.modules))
            .where(Workflow.id == workflow_id)
        )
        return result.scalar_one_or_none()

    async def list_all(self) -> list[Workflow]:
        result = await self.db.execute(
            select(Workflow)
            .options(selectinload(Workflow.modules))
            .order_by(Workflow.created_at.desc())
        )
        return result.scalars().all()

    async def update(self, workflow_id: int, updates: dict) -> Workflow | None:
        workflow = await self.get(workflow_id)
        if not workflow:
            return None

        if "name" in updates:
            workflow.name = updates["name"]
        if "description" in updates:
            workflow.description = updates["description"]

        # If modules are being updated, replace all of them
        if "modules" in updates:
            await self.db.execute(
                delete(WorkflowModule).where(WorkflowModule.workflow_id == workflow_id)
            )
            for i, mod_config in enumerate(updates["modules"]):
                wm = WorkflowModule(
                    workflow_id=workflow_id,
                    module_id=mod_config["id"],
                    position=i,
                    llm_provider=mod_config.get("llm"),
                    retry_limit=mod_config.get("retries", 2),
                    completion_criteria=mod_config.get("completion_criteria"),
                    require_approval=mod_config.get("require_approval", False),
                )
                self.db.add(wm)

        await self.db.flush()
        return workflow

    async def delete(self, workflow_id: int) -> bool:
        workflow = await self.get(workflow_id)
        if not workflow:
            return False
        await self.db.delete(workflow)
        return True
