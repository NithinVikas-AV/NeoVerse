"""schemas/input_schema.py — Input API Schemas"""

from pydantic import BaseModel, HttpUrl


class TextInput(BaseModel):
    description: str


class FormInput(BaseModel):
    project_name: str
    description: str
    tech_stack: str | None = None
    security_requirements: list[str] = []


class GitHubInput(BaseModel):
    repo_url: str


class ProjectContext(BaseModel):
    """Normalized project context — output of all input normalizers."""
    project_name: str
    description: str
    tech_stack: str
    security_requirements: list[str] = []
    repo_path: str | None = None
    input_type: str = "text"
