"""
database.py — SQLAlchemy Engine + Table Creation

WHY THIS FILE:
  Sets up the async SQLAlchemy engine and declarative base.
  Provides init_db() which is called on app startup to ensure
  all tables exist.

  WHY ASYNC SQLALCHEMY:
  Synchronous SQLAlchemy blocks the event loop during DB queries.
  In an async FastAPI app, blocking the event loop kills throughput —
  all concurrent requests queue behind the blocked DB call.
  asyncpg + async SQLAlchemy keeps DB I/O non-blocking.
"""

from sqlalchemy.ext.asyncio import create_async_engine, AsyncEngine
from sqlalchemy.orm import DeclarativeBase
from app.config import settings


class Base(DeclarativeBase):
    """
    Declarative base for all SQLAlchemy models.
    All models in models/ inherit from this.
    WHY: Provides the metadata registry that Alembic uses for migrations.
    """
    pass


# ── Async Engine ───────────────────────────────────────────────────────────────
# echo=True logs all SQL in development — helps debug query issues
engine: AsyncEngine = create_async_engine(
    settings.database_url,
    echo=settings.app_env == "development",
    pool_size=10,         # Connection pool size
    max_overflow=20,      # Allow burst up to 30 total connections
    pool_pre_ping=True,   # Verify connections before using (handles DB restarts)
)


async def init_db():
    """
    Create all tables on startup if they don't exist.
    Also runs lightweight migration for new columns.
    """
    # Import all models so Base.metadata knows about them
    from app.models import workflow, workflow_module, workflow_run, module_run, custom_module  # noqa

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # ── Lightweight migrations (add columns that create_all won't add) ────────
    # WHY separate transactions: In PostgreSQL, a failed statement aborts the
    # entire transaction. Each ALTER must be in its own begin() block so a
    # "column already exists" error on one doesn't prevent the rest from running.
    from sqlalchemy import text
    migration_sqls = [
        "ALTER TABLE workflow_modules ADD COLUMN require_approval BOOLEAN DEFAULT FALSE",
        "ALTER TABLE workflow_runs ADD COLUMN security_score FLOAT",
        "ALTER TABLE workflow_runs ADD COLUMN accuracy_score FLOAT",
        "ALTER TABLE workflow_runs ADD COLUMN semgrep_results JSON",
    ]
    for sql in migration_sqls:
        try:
            async with engine.begin() as conn:
                await conn.execute(text(sql))
        except Exception:
            pass  # Column already exists
