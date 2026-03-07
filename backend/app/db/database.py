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
    WHY: Simpler than always requiring Alembic for fresh installs.
    Production should still use `alembic upgrade head` for proper migrations.
    """
    # Import all models so Base.metadata knows about them
    from app.models import workflow, workflow_module, workflow_run, module_run, custom_module  # noqa

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
