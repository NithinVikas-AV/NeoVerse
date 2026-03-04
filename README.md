# 🛡️ SecureFlow — AI-Driven Secure SDLC Prototype

A full-stack prototype demonstrating an AI-assisted Secure SDLC pipeline.
**Stack:** Python (FastAPI) backend + React (Vite) frontend.

---

## Project Structure

```
secureflow/
├── backend/                     # Python FastAPI
│   ├── main.py                  # API entry point
│   ├── requirements.txt
│   ├── mock/
│   │   └── mock_engine.py       # ← Swap mock data for real APIs here
│   └── pipeline/
│       ├── orchestrator.py      # Runs all stages in sequence
│       └── stages/              # One file per SDLC stage
│           ├── requirement.py
│           ├── design.py
│           ├── codegen.py
│           ├── scanner.py
│           ├── stride.py
│           ├── attackpath.py
│           ├── risk.py
│           └── gate.py
│
└── frontend/                    # React + Vite
    ├── vite.config.js
    ├── src/
    │   ├── api/secureflow.js    # ← All HTTP calls in one place
    │   ├── hooks/usePipeline.js # Pipeline state management
    │   ├── components/
    │   │   ├── Pipeline/        # Sidebar progress tracker
    │   │   └── stages/          # One component per stage
    │   └── styles/global.css
```

---

## Quick Start

### 1. Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate       # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

Backend runs at: http://localhost:8000
API docs at:     http://localhost:8000/docs

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

Frontend runs at: http://localhost:5173

---

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Health check |
| POST | `/api/pipeline/run` | Run full pipeline |
| POST | `/api/pipeline/stage/{name}` | Run a single stage |

**Example request:**
```json
POST /api/pipeline/run
{ "requirement": "Build a secure login API with JWT authentication" }
```

---

## Pipeline Stages

| # | Stage | Description |
|---|-------|-------------|
| 1 | Requirement | Parse and identify system components |
| 2 | Secure Design | Generate architecture diagram + security controls |
| 3 | Code Generation | Generate secure implementation scaffold |
| 4 | Security Scanning | Run Semgrep + dependency audit (simulated) |
| 5 | STRIDE | Map vulnerabilities to STRIDE categories |
| 6 | Attack Path Analysis | Identify chained exploit paths |
| 7 | Risk Scoring (DREAD) | Score vulnerabilities by DREAD dimensions |
| 8 | Deployment Gate | Approve or block deployment |

---

## Swapping Mock → Real APIs

All simulated responses live in `backend/mock/mock_engine.py`.
Each method maps 1-to-1 to a real provider:

| Method | Real Provider |
|--------|--------------|
| `generate_architecture()` | Anthropic Claude API |
| `generate_code()` | Anthropic Claude API |
| `run_security_scan()` | Semgrep Cloud / pip-audit |
| `run_stride()` | Claude API (structured output) |
| `analyse_attack_paths()` | Claude API |
| `calculate_risk()` | Claude API |
| `evaluate_gate()` | Rule-based or Claude API |

Replace a method body — no other file changes needed.

---

## Environment Variables

Create `backend/.env`:
```
# For future Anthropic API integration
ANTHROPIC_API_KEY=sk-ant-...
```
