# System Architecture

## Overview

The SSDLC Platform is a multi-tier application:

```
Browser (React) ←→ FastAPI (Python) ←→ PostgreSQL
                          ↓
                   LangGraph Engine
                          ↓
              ┌────────────────────────┐
              │    Module Pipeline     │
              │  Requirements          │
              │  Design                │
              │  Threat Model ←Tavily  │
              │  Secure Code           │
              │  SAST (Semgrep+Bandit) │
              │  Report                │
              └────────────────────────┘
                    ↓ after each module
              Ollama Judge (local)
```

## Key Design Decisions

### Why LangGraph?
LangGraph provides a proper state machine for multi-step LLM workflows:
- Explicit state passing between nodes (no global mutable state)
- Conditional edges (retry on FAIL, proceed on PASS)
- Future parallel execution of independent branches
- Debuggable execution history

### Why Separate LLM Providers?
Different tasks have different requirements:
- **Analysis (Gemini Flash)**: Large context window (1M tokens), good reasoning
- **Code (Groq LLaMA)**: 10x faster inference for speed-critical code generation
- **Judging (Ollama local)**: Zero cost for high-frequency quality checks

### Why SSE over WebSockets?
Log streaming is unidirectional (server → client).
SSE is simpler, auto-reconnects, and works over standard HTTP/2.
WebSockets add complexity without benefit for this use case.

## Data Model

```
Workflow (1) ──< WorkflowModule (many)
Workflow (1) ──< WorkflowRun (many)
WorkflowRun (1) ──< ModuleRun (many)
```

A Workflow is a reusable template. A WorkflowRun is one execution of that template.
ModuleRun records the output of each individual module within a run.
