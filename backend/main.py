# main.py
# ─────────────────────────────────────────────────────────────────────────────
# SecureFlow FastAPI Backend
# Run with:  uvicorn main:app --reload --port 8000
# ─────────────────────────────────────────────────────────────────────────────

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, field_validator

from pipeline.orchestrator import PipelineOrchestrator


app = FastAPI(
    title="SecureFlow API",
    description="AI-Driven Secure SDLC Pipeline",
    version="1.0.0",
)

# Allow React dev server
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

orchestrator = PipelineOrchestrator()


# ── Request / Response Models ─────────────────────────────────────────────────

class PipelineRequest(BaseModel):
    requirement: str

    @field_validator("requirement")
    @classmethod
    def not_empty(cls, v: str) -> str:
        v = v.strip()
        if len(v) < 10:
            raise ValueError("Requirement must be at least 10 characters.")
        if len(v) > 2000:
            raise ValueError("Requirement must be under 2000 characters.")
        return v


# ── Routes ────────────────────────────────────────────────────────────────────

@app.get("/health")
def health():
    return {"status": "ok", "service": "SecureFlow API"}


@app.post("/api/pipeline/run")
def run_pipeline(body: PipelineRequest):
    """
    Execute the full SecureFlow SDLC pipeline for a given requirement.
    Returns results for all 8 stages.
    """
    try:
        result = orchestrator.run(body.requirement)
        return result
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/api/pipeline/stage/{stage_name}")
def run_single_stage(stage_name: str, body: PipelineRequest):
    """
    Run a single named stage (useful for re-running or testing).
    Supported: requirement | design | codegen | scanner | stride | attackpath | risk | gate
    """
    full = orchestrator.run(body.requirement)
    if stage_name not in full["stages"]:
        raise HTTPException(status_code=404, detail=f"Stage '{stage_name}' not found.")
    return full["stages"][stage_name]