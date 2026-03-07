"""
models/workflow.py — Workflow ORM Model

WHY THIS FILE:
  Defines the database schema for workflow definitions.
  A workflow is a reusable template: name, description, and an ordered
  list of modules with their configurations.

  Workflows are SEPARATE from runs. One workflow can be run many times.
  Think: workflow = recipe, run = a cooked meal.
"""

from datetime import datetime
from sqlalchemy import Integer, String, Text, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.database import Base


class Workflow(Base):
    __tablename__ = "workflows"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )

    # ── Relationships ──────────────────────────────────────────────────────────
    # WHY lazy="selectin" pattern via selectinload in queries:
    # Modules are always needed with workflows. We use selectinload in queries
    # to load them efficiently in one additional SELECT (not N+1).
    modules: Mapped[list["WorkflowModule"]] = relationship(
        "WorkflowModule",
        back_populates="workflow",
        order_by="WorkflowModule.position",
        cascade="all, delete-orphan",
    )

    runs: Mapped[list["WorkflowRun"]] = relationship(
        "WorkflowRun",
        back_populates="workflow",
    )
