"""
models/custom_module.py — Custom Module Persistent Storage

WHY THIS FILE:
  Custom modules are user-defined: they have their own prompt template,
  LLM choice, completion criteria, and position context. Unlike built-in
  modules which are defined in Python code, custom modules need to be
  persisted in the DB so they survive server restarts and are available
  across all workflow configurations.

  A custom module can be inserted at ANY position in ANY workflow pipeline.
  Example use cases:
  - GDPR Compliance Check (after design)
  - Internal Policy Gate (before code generation)
  - License Compatibility Check (after requirements)
  - Custom DAST scan prompt
  - Regulatory mapping (PCI-DSS, HIPAA, SOC2)
"""

from datetime import datetime
from sqlalchemy import Integer, String, Text, DateTime, Boolean, func
from sqlalchemy.orm import Mapped, mapped_column
from app.db.database import Base


class CustomModule(Base):
    __tablename__ = "custom_modules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # The unique slug used to reference this module in workflow configs
    # e.g. "gdpr_check", "license_audit", "internal_policy"
    slug: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    icon: Mapped[str] = mapped_column(String(10), default="🔧")
    color: Mapped[str] = mapped_column(String(20), default="#8b949e")

    # The full prompt template. Supports these placeholders:
    #   {project_context}    — normalized project info
    #   {previous_outputs}   — all accumulated module outputs so far
    #   {custom_input}       — any extra context the user provides at run-time
    prompt_template: Mapped[str] = mapped_column(Text, nullable=False)

    # Which LLM to use by default (can be overridden per workflow config)
    llm_provider: Mapped[str] = mapped_column(String(50), default="gemini")

    # The Ollama judge criteria. If null, uses a generic completeness check.
    completion_criteria: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Whether this module uses the full accumulated context from ALL previous
    # modules, or just the immediately preceding module's output.
    use_full_context: Mapped[bool] = mapped_column(Boolean, default=True)

    # Tags for filtering/search (comma-separated e.g. "compliance,gdpr,legal")
    tags: Mapped[str | None] = mapped_column(String(500), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )
