"""
models/workflow_run.py — Workflow Execution Run Model

WHY THIS FILE:
  Records each EXECUTION of a workflow (not the definition — see workflow.py).
  A run captures:
  - When it started/finished
  - What input was provided
  - The final status (running/complete/failed)
  - Total token usage and estimated cost (for billing/tracking)
  - Error message if it failed

  WHY SEPARATE FROM workflow.py:
  Single responsibility. Workflows define WHAT to run.
  Runs record WHAT HAPPENED when you ran it.

  AUDIT VALUE: Every run is permanently stored. You can audit exactly
  what threat model was generated for a project 6 months ago.
"""

from datetime import datetime
from sqlalchemy import Integer, String, Text, DateTime, Float, ForeignKey, JSON, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.database import Base
from sqlalchemy import DateTime


class RunStatus:
    PENDING = "pending"
    RUNNING = "running"
    COMPLETE = "complete"
    FAILED = "failed"
    CANCELLED = "cancelled"


class WorkflowRun(Base):
    __tablename__ = "workflow_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    workflow_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("workflows.id", ondelete="SET NULL"), nullable=True
    )

    status: Mapped[str] = mapped_column(String(20), default=RunStatus.PENDING)

    # Input provided for this specific run
    project_input: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    # Accumulated outputs from all modules (JSON dict: module_id → output)
    results: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    # Error message if status == FAILED
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Cost tracking
    total_input_tokens: Mapped[int] = mapped_column(Integer, default=0)
    total_output_tokens: Mapped[int] = mapped_column(Integer, default=0)
    estimated_cost_usd: Mapped[float] = mapped_column(Float, default=0.0)

    # Post-workflow scoring
    security_score: Mapped[float | None] = mapped_column(Float, nullable=True)       # 0-100 from Semgrep SAST
    accuracy_score: Mapped[float | None] = mapped_column(Float, nullable=True)       # 0-100 from judge evaluation
    semgrep_results: Mapped[dict | None] = mapped_column(JSON, nullable=True)        # Raw Semgrep findings

    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    # ── Relationships ──────────────────────────────────────────────────────────
    workflow: Mapped["Workflow"] = relationship("Workflow", back_populates="runs")
    module_runs: Mapped[list["ModuleRun"]] = relationship(
        "ModuleRun",
        back_populates="workflow_run",
        cascade="all, delete-orphan",
    )
