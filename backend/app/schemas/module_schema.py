"""schemas/module_schema.py — Module API Schemas"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class CustomModuleCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    icon: Optional[str] = Field(None, max_length=10)
    color: Optional[str] = Field(None, max_length=20)
    prompt_template: str = Field(..., min_length=10,
        description="Prompt with optional {project_context} and {previous_outputs} placeholders")
    llm_provider: str = Field("gemini", pattern="^(gemini|groq|ollama)$")
    completion_criteria: Optional[str] = None
    use_full_context: Optional[bool] = True
    tags: Optional[list[str]] = []


class CustomModuleUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    icon: Optional[str] = None
    color: Optional[str] = None
    prompt_template: Optional[str] = None
    llm_provider: Optional[str] = None
    completion_criteria: Optional[str] = None
    use_full_context: Optional[bool] = None
    tags: Optional[list[str]] = None


class CustomModuleResponse(BaseModel):
    id: int
    slug: str
    name: str
    description: Optional[str]
    icon: str
    color: str
    prompt_template: str
    llm_provider: str
    completion_criteria: Optional[str]
    use_full_context: bool
    tags: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}
