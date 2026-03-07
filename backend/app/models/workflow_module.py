"""
models/workflow_module.py — Workflow Module Configuration Model

WHY THIS FILE:
  Stores the per-module configuration within a workflow:
  which module (by ID), at which position, with which LLM,
  retry limit, and optional custom completion criteria.

  This is the join table between workflows and module definitions.
  It stores CONFIG, not execution state (that's in module_run.py).
"""

from sqlalchemy import Integer, String, Text, Boolean, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.database import Base


class WorkflowModule(Base):
    __tablename__ = "workflow_modules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    workflow_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("workflows.id", ondelete="CASCADE"), nullable=False
    )
    module_id: Mapped[str] = mapped_column(
        String(100), nullable=False
    )  # e.g. "requirements", "sast", "custom_gdpr_check"

    position: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0
    )  # Order in the pipeline

    llm_provider: Mapped[str | None] = mapped_column(
        String(50), nullable=True
    )  # "gemini", "groq", "ollama"

    retry_limit: Mapped[int] = mapped_column(Integer, default=2)

    completion_criteria: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )  # Custom judge criteria; null = use defaults

    require_approval: Mapped[bool] = mapped_column(
        Boolean, default=False
    )  # Human approval gate after this module

    # ── Relationship ───────────────────────────────────────────────────────────
    workflow: Mapped["Workflow"] = relationship("Workflow", back_populates="modules")
