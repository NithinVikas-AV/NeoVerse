"""
main.py — FastAPI Application Entry Point

WHY THIS FILE:
  Single boot file that wires everything together. Registers all routers,
  configures CORS (so the React frontend can talk to the API), sets up
  lifespan events (DB init, cleanup), and starts Uvicorn.

WHAT IT DOES:
  1. Creates the FastAPI app instance with metadata (feeds the /docs page).
  2. Runs DB table creation on startup via lifespan context.
  3. Adds CORS middleware — required for browser-to-API calls.
  4. Mounts all route modules under /api/v1.
  5. Adds a root health redirect.
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.db.database import init_db
from app.logging_config import configure_logging


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan context manager: code before yield runs on startup,
    code after yield runs on shutdown.
    Using lifespan instead of @app.on_event is the modern FastAPI pattern.
    """
    configure_logging()
    await init_db()
    # Re-register all custom modules from DB into the execution registry
    # WHY: ModuleRegistry is in-memory; it loses custom modules on restart
    from app.db.session import AsyncSessionLocal
    from app.services.module_service import ModuleService
    async with AsyncSessionLocal() as session:
        svc = ModuleService(session)
        await svc.load_all_into_registry()
    yield
    # Cleanup (close DB connections, etc.) can go here


app = FastAPI(
    title="Agentic SSDLC Platform",
    description="AI-powered Secure Software Development Lifecycle workflow builder",
    version="0.1.0",
    lifespan=lifespan,
)

# ─── CORS ──────────────────────────────────────────────────────────────────────
# WHY: Browsers block cross-origin requests by default (CORS policy).
# The React frontend (port 5173) calls the API (port 8000) — different origins.
# We explicitly allow the frontend origin here.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── ROUTES ───────────────────────────────────────────────────────────────────
# All routes are mounted under /api/v1 via the central router.
# Versioning (/v1) allows future breaking changes without breaking existing clients.
app.include_router(api_router, prefix="/api/v1")
