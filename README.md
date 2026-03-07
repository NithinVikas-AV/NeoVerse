# Agentic SSDLC Workflow Builder

## Quick Start (Local)

```bash
# 1. Set up Python environment
cd backend
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Mac/Linux

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure environment
cp ../.env.example .env
# Edit .env and add your GEMINI_API_KEY, GROQ_API_KEY, etc.

# 4. Set up database
# Option A: PostgreSQL (production)
# Make sure PostgreSQL is running, then:
alembic upgrade head

# Option B: SQLite (development, no PostgreSQL needed)
# Change DATABASE_URL in .env to:
# DATABASE_URL=sqlite+aiosqlite:///./ssdlc.db
# pip install aiosqlite

# 5. Run the server
uvicorn main:app --reload
# → API at http://localhost:8000
# → Docs at http://localhost:8000/docs
```

## Run the Frontend

```bash
cd frontend
npm install
npm run dev
# → UI at http://localhost:5173
```

## Correct uvicorn commands

```bash
# From backend/ directory:
uvicorn main:app --reload          ✓

# OR
uvicorn app.main:app --reload      ✓

# NOT from project root:
# uvicorn backend.app.main:app     ✗ (won't find modules)
```

## What's in the box

- **Workflow Builder** — compose SSDLC pipelines from modules
- **Custom Module Builder** — create your own prompt-based modules
- **Execution View** — live log streaming from the backend
- **Architecture Tab** — system diagram and file guide
- **6 built-in modules**: Requirements → Design → Threat Model → Secure Code → SAST → Report

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `GEMINI_API_KEY` | Yes (for most modules) | Google Generative AI key |
| `GROQ_API_KEY` | Yes (for SecureCode module) | Groq API key |
| `TAVILY_API_KEY` | Yes (for Threat Model) | Tavily search key |
| `DATABASE_URL` | Yes | PostgreSQL or SQLite URL |
| `OLLAMA_BASE_URL` | No | Ollama server URL (default: http://localhost:11434) |
