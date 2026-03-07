"""
schemas/execution_schema.py — Execution Run API Schemas
"""

from datetime import datetime
from pydantic import BaseModel


class RunRequest(BaseModel):
    """Request body to start a workflow run."""
    project_input: dict  # Normalized project context
    # Optional: override module configs for this specific run
    module_overrides: dict[str, dict] | None = None


class ModuleRunResponse(BaseModel):
    id: int
    module_id: str
    status: str
    output: str | None
    llm_provider: str | None
    retry_count: int
    input_tokens: int
    output_tokens: int
    error_message: str | None
    started_at: datetime | None
    completed_at: datetime | None

    model_config = {"from_attributes": True}


class RunResponse(BaseModel):
    id: int
    workflow_id: int | None
    status: str
    project_input: dict | None
    results: dict | None
    error_message: str | None
    total_input_tokens: int
    total_output_tokens: int
    estimated_cost_usd: float
    security_score: float | None = None
    accuracy_score: float | None = None
    semgrep_results: dict | None = None
    started_at: datetime | None
    completed_at: datetime | None
    created_at: datetime
    module_runs: list[ModuleRunResponse] = []

    model_config = {"from_attributes": True}
