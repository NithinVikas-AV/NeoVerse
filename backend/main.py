# backend/main.py
# 
# WHY THIS FILE EXISTS:
#   When you run `uvicorn main:app` from the backend/ directory,
#   Python looks for main.py in the current working directory.
#   The actual app is defined in app/main.py but that requires
#   running as `uvicorn app.main:app`.
#
#   This shim lets you use EITHER command:
#     uvicorn main:app           (from backend/)
#     uvicorn app.main:app       (from backend/)
#
# USAGE:
#   cd backend/
#   uvicorn main:app --reload
#
from app.main import app  # noqa: F401 — re-export for uvicorn

__all__ = ["app"]
