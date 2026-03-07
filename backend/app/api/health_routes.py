"""
health_routes.py — Health Check Endpoints

WHY THIS FILE:
  Docker, Kubernetes, and load balancers need a lightweight endpoint to
  check if the service is alive. /health/live checks the process is running.
  /health/ready checks DB connectivity so traffic isn't routed to an
  instance that can't serve requests.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from app.dependencies import get_db

router = APIRouter()


@router.get("/live")
async def liveness():
    """Process is running (no DB check — pure process health)."""
    return {"status": "alive"}


@router.get("/ready")
async def readiness(db: AsyncSession = Depends(get_db)):
    """Process + DB connection is healthy."""
    await db.execute(text("SELECT 1"))
    return {"status": "ready", "db": "connected"}
