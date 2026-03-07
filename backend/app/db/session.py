"""
session.py — Async Session Factory

WHY THIS FILE:
  Provides the AsyncSessionLocal factory used by the dependency injector
  (dependencies.py). Separated from database.py to avoid circular imports
  (models import Base from database.py; sessions don't need models).
"""

from sqlalchemy.ext.asyncio import async_sessionmaker, AsyncSession
from app.db.database import engine


AsyncSessionLocal: async_sessionmaker[AsyncSession] = async_sessionmaker(
    engine,
    expire_on_commit=False,
    # WHY expire_on_commit=False:
    # By default SQLAlchemy expires all attributes after commit, forcing
    # a reload on next access. In async code, this causes DetachedInstanceError.
    # Setting False lets us safely return committed objects to route handlers.
)
