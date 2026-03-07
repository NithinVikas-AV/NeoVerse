"""
input_routes.py — Input Normalization API

WHY THIS FILE:
  Users can provide project context in 4 different ways:
  1. Plain text description
  2. Structured form (name, stack, description, security requirements)
  3. GitHub repository URL (we clone and summarize)
  4. ZIP file upload (we extract and summarize)

  This endpoint normalizes ALL formats into a single ProjectContext object
  that every module can consume identically.

ENDPOINTS:
  POST /input/normalize      — normalize any input type → ProjectContext
  POST /input/upload         — handle ZIP file uploads
  POST /input/github         — fetch and summarize a GitHub repo
"""

from fastapi import APIRouter, Depends, UploadFile, File
from app.core.input_normalizer import InputNormalizer
from app.schemas.input_schema import (
    TextInput,
    FormInput,
    GitHubInput,
    ProjectContext,
)

router = APIRouter()


@router.post("/normalize", response_model=ProjectContext)
async def normalize_text(payload: TextInput):
    """
    Normalize plain text project description.
    WHY: Raw text needs sanitization before being injected into LLM prompts
    (prevent prompt injection, ensure consistent structure).
    """
    normalizer = InputNormalizer()
    return normalizer.from_text(payload.description)


@router.post("/normalize/form", response_model=ProjectContext)
async def normalize_form(payload: FormInput):
    """Normalize structured form input."""
    normalizer = InputNormalizer()
    return normalizer.from_form(payload)


@router.post("/normalize/github", response_model=ProjectContext)
async def normalize_github(payload: GitHubInput):
    """
    Fetch README and key files from a GitHub repo to build project context.
    WHY: Existing projects need threat modeling too — not just greenfield.
    """
    normalizer = InputNormalizer()
    return await normalizer.from_github(payload.repo_url)


@router.post("/upload", response_model=ProjectContext)
async def normalize_zip(file: UploadFile = File(...)):
    """
    Accept ZIP upload, extract key files, generate project context.
    WHY: CI/CD pipelines can upload the entire codebase for SAST + threat analysis.
    """
    normalizer = InputNormalizer()
    contents = await file.read()
    return await normalizer.from_zip(contents, file.filename)
