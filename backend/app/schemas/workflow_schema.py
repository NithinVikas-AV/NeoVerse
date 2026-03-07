"""
schemas/workflow_schema.py — Workflow API Request/Response Schemas

WHY THIS FILE:
  Pydantic schemas define what the API ACCEPTS (request bodies) and
  what it RETURNS (response bodies). They're separate from ORM models.

  WHY SEPARATE FROM ORM models:
  - ORM models define DB structure; schemas define API contracts
  - You may want to expose only a subset of DB columns
  - Input validation (field constraints) doesn't belong in ORM models
  - Response schemas can include computed fields or nested structures
"""

from datetime import datetime
from pydantic import BaseModel, Field


class ModuleConfig(BaseModel):
    """Configuration for a single module within a workflow."""
    id: str = Field(..., description="Module ID (e.g. 'requirements', 'sast')")
    llm: str | None = Field(None, description="LLM provider ('gemini', 'groq')")
    retries: int = Field(2, ge=1, le=10)
    completion_criteria: str | None = None
    require_approval: bool = False


class WorkflowCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: str | None = None
    modules: list[ModuleConfig] = Field(..., min_length=1)


class WorkflowUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=255)
    description: str | None = None
    modules: list[ModuleConfig] | None = None


class WorkflowModuleResponse(BaseModel):
    id: int
    module_id: str
    position: int
    llm_provider: str | None
    retry_limit: int
    completion_criteria: str | None = None
    require_approval: bool = False

    model_config = {"from_attributes": True}


class WorkflowResponse(BaseModel):
    id: int
    name: str
    description: str | None
    created_at: datetime
    modules: list[WorkflowModuleResponse] = []

    model_config = {"from_attributes": True}
