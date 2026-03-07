"""
router.py — Central API Router

WHY THIS FILE:
  Instead of registering every route module directly in main.py, we use
  a single APIRouter here that aggregates all sub-routers. main.py only
  needs to include one router. This pattern keeps main.py clean and makes
  it easy to add/remove feature modules.

WHAT IT DOES:
  Imports each feature router and mounts it with a prefix and tags.
  Tags group endpoints in the /docs Swagger UI.
"""

from fastapi import APIRouter
from app.api import (
    workflow_routes,
    execution_routes,
    module_routes,
    input_routes,
    health_routes,
)

api_router = APIRouter()

# ── Health ────────────────────────────────────────────────────────────────────
# First route checked by Docker healthchecks and load balancers
api_router.include_router(health_routes.router, prefix="/health", tags=["Health"])

# ── Workflows ─────────────────────────────────────────────────────────────────
# CRUD for workflow definitions (not executions — see executions below)
api_router.include_router(workflow_routes.router, prefix="/workflows", tags=["Workflows"])

# ── Executions ────────────────────────────────────────────────────────────────
# Trigger runs, poll status, stream logs
api_router.include_router(execution_routes.router, prefix="/executions", tags=["Executions"])

# ── Modules ───────────────────────────────────────────────────────────────────
# List available built-in modules and manage custom modules
api_router.include_router(module_routes.router, prefix="/modules", tags=["Modules"])

# ── Input ─────────────────────────────────────────────────────────────────────
# Normalize user input (text, form, GitHub URL, ZIP) into a project object
api_router.include_router(input_routes.router, prefix="/input", tags=["Input"])
