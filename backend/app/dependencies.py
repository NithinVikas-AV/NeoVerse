"""
dependencies.py — FastAPI Dependency Injection

WHY THIS FILE:
  FastAPI's dependency injection system (Depends()) lets you declare
  shared resources (DB sessions, current user, etc.) as reusable functions
  instead of instantiating them in every route handler.

  Benefits:
  - DB sessions are always properly closed (via try/finally in the generator)
  - Easy to swap implementations in tests (override dependencies)
  - Keeps route handlers thin and focused on business logic

WHAT IT DOES:
  Provides get_db() — a generator that yields an async DB session and
  guarantees cleanup even if an exception is raised.
"""

from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import AsyncSessionLocal


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Dependency that provides an async SQLAlchemy session per request.

    WHY ASYNC: Our FastAPI app uses async route handlers. Synchronous
    DB calls would block the event loop, killing throughput.
    asyncpg + async SQLAlchemy keeps I/O non-blocking.

    Usage in routes:
        @router.get("/workflows")
        async def list_workflows(db: AsyncSession = Depends(get_db)):
            ...
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
