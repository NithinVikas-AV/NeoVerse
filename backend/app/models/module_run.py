"""
models/module_run.py — Individual Module Execution Record

WHY THIS FILE:
  Records the execution of each individual module within a workflow run.
  This granular tracking enables:
  - Seeing exactly which module failed and why
  - Per-module token usage for cost attribution
  - Retry count tracking
  - Replay of individual modules without re-running the whole pipeline

  Combined with WorkflowRun, this gives a full audit trail at both
  workflow and module levels.
"""

from datetime import datetime
from sqlalchemy import Integer, String, Text, DateTime, Float, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.database import Base


class ModuleRun(Base):
    __tablename__ = "module_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    workflow_run_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("workflow_runs.id", ondelete="CASCADE"), nullable=False
    )

    module_id: Mapped[str] = mapped_column(String(100), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="pending")

    # The actual text output produced by this module
    output: Mapped[str | None] = mapped_column(Text, nullable=True)

    # LLM provider used for this run (may differ from workflow default)
    llm_provider: Mapped[str | None] = mapped_column(String(50), nullable=True)

    # How many retries were needed (0 = passed on first attempt)
    retry_count: Mapped[int] = mapped_column(Integer, default=0)

    # Token usage for cost tracking
    input_tokens: Mapped[int] = mapped_column(Integer, default=0)
    output_tokens: Mapped[int] = mapped_column(Integer, default=0)

    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # ── Relationship ───────────────────────────────────────────────────────────
    workflow_run: Mapped["WorkflowRun"] = relationship(
        "WorkflowRun", back_populates="module_runs"
    )
