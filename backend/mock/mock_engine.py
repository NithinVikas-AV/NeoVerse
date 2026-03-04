# mock/mock_engine.py
# ─────────────────────────────────────────────────────────────────────────────
# Central mock data source. Each method mirrors the interface a real provider
# (Anthropic API, Semgrep Cloud, etc.) would expose. Swap a method here and
# no stage logic needs changing.
# ─────────────────────────────────────────────────────────────────────────────

from __future__ import annotations


class MockEngine:
    """Simulates external AI and scanning services."""

    # ── Stage 2: Architecture Generation ─────────────────────────────────────

    def generate_architecture(self, requirement: str) -> dict:
        diagram = (
            "graph TD\n"
            '    Client["👤 Client / Browser"]\n'
            '    Gateway["🔀 API Gateway\\n(Rate Limiting + WAF)"]\n'
            '    AuthSvc["🔐 Auth Service\\n(JWT Issuer)"]\n'
            '    AppSvc["⚙️ App Service\\n(Business Logic)"]\n'
            '    DB[("🗄️ Database\\n(Encrypted at Rest)")]\n'
            '    Cache["⚡ Redis Cache\\n(Session Store)"]\n'
            '    Logger["📋 Audit Logger"]\n\n'
            "    Client -->|HTTPS| Gateway\n"
            "    Gateway -->|Validate Token| AuthSvc\n"
            "    Gateway -->|Route Request| AppSvc\n"
            "    AuthSvc -->|Verify Credentials| DB\n"
            "    AppSvc -->|Read/Write| DB\n"
            "    AppSvc -->|Session Lookup| Cache\n"
            "    AuthSvc -->|Log Auth Events| Logger\n"
            "    AppSvc -->|Log Actions| Logger"
        )
        controls = [
            {"id": "C1", "control": "JWT Authentication",           "category": "Identity",      "priority": "HIGH"},
            {"id": "C2", "control": "HTTPS / TLS 1.3",              "category": "Transport",     "priority": "HIGH"},
            {"id": "C3", "control": "Input Validation & Sanitization","category": "Input",        "priority": "HIGH"},
            {"id": "C4", "control": "Rate Limiting (100 req/min)",   "category": "Availability", "priority": "MEDIUM"},
            {"id": "C5", "control": "Audit Logging",                 "category": "Monitoring",   "priority": "MEDIUM"},
            {"id": "C6", "control": "Database Encryption at Rest",   "category": "Data",         "priority": "HIGH"},
            {"id": "C7", "control": "CORS Policy Enforcement",       "category": "Access",       "priority": "MEDIUM"},
            {"id": "C8", "control": "Secrets Management (Vault)",    "category": "Secrets",      "priority": "HIGH"},
        ]
        return {"diagram": diagram, "controls": controls}

    # ── Stage 3: Code Generation ──────────────────────────────────────────────

    def generate_code(self, requirement: str) -> dict:
        code = '''\
# auth_service.py  —  AI-Generated Secure Implementation
# SecureFlow scaffolded this based on your requirements.

from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from slowapi import Limiter
from slowapi.util import get_remote_address
from pydantic import BaseModel, constr
from passlib.context import CryptContext
from jose import JWTError, jwt
from datetime import datetime, timedelta
import logging

# ── Config ────────────────────────────────────────────────────
SECRET_KEY  = "REPLACE_WITH_VAULT_SECRET"   # Load from env/Vault
ALGORITHM   = "HS256"
TOKEN_TTL   = 30  # minutes

app     = FastAPI()
limiter = Limiter(key_func=get_remote_address)
pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")
logger  = logging.getLogger("secureflow.auth")

# ── Input Models ──────────────────────────────────────────────
class LoginRequest(BaseModel):
    username: constr(min_length=3, max_length=64, pattern=r"^[a-zA-Z0-9_]+$")
    password: constr(min_length=8, max_length=128)

# ── POST /login ───────────────────────────────────────────────
@app.post("/login")
@limiter.limit("10/minute")
async def login(form: LoginRequest):
    user = await db.find_user(form.username)      # Parameterised query
    if not user or not pwd_ctx.verify(form.password, user.password_hash):
        logger.warning("Failed login attempt for %s", form.username)
        raise HTTPException(status_code=401, detail="Invalid credentials")

    token = jwt.encode(
        {"sub": user.id, "exp": datetime.utcnow() + timedelta(minutes=TOKEN_TTL)},
        SECRET_KEY, algorithm=ALGORITHM,
    )
    logger.info("Successful login: %s", user.id)
    return {"access_token": token, "token_type": "bearer"}
'''
        return {"language": "python", "filename": "auth_service.py", "code": code}

    # ── Stage 4: Security Scanning ────────────────────────────────────────────

    def run_security_scan(self, code: str) -> dict:
        semgrep_findings = [
            {
                "tool":     "semgrep",
                "rule_id":  "python.django.security.injection.tainted-sql-string",
                "severity": "HIGH",
                "title":    "Potential SQL Injection",
                "message":  "User-controlled data used in raw SQL query without parameterisation.",
                "line":     42,
                "cwe":      "CWE-89",
            },
            {
                "tool":     "semgrep",
                "rule_id":  "python.jwt.security.jwt-hardcoded-secret",
                "severity": "CRITICAL",
                "title":    "Hardcoded JWT Secret",
                "message":  "SECRET_KEY appears to be a hardcoded string. Use environment variables or a secrets manager.",
                "line":     10,
                "cwe":      "CWE-798",
            },
        ]
        dependency_findings = [
            {
                "tool":        "pip-audit",
                "package":     "python-jose",
                "version":     "3.3.0",
                "severity":    "HIGH",
                "title":       "Algorithm Confusion Attack",
                "cve":         "CVE-2024-33664",
                "fixed_in":    "3.3.1",
            },
            {
                "tool":        "pip-audit",
                "package":     "passlib",
                "version":     "1.7.4",
                "severity":    "MEDIUM",
                "title":       "Bcrypt Truncation Issue",
                "cve":         "CVE-2023-36053",
                "fixed_in":    "1.7.5",
            },
        ]
        return {
            "semgrep":      semgrep_findings,
            "dependencies": dependency_findings,
            "summary": {
                "critical": 1,
                "high":     2,
                "medium":   1,
                "low":      0,
            },
        }

    # ── Stage 5: STRIDE Threat Modelling ─────────────────────────────────────

    def run_stride(self, scan_results: dict) -> list[dict]:
        return [
            {
                "vulnerability": "SQL Injection",
                "stride":        "Tampering",
                "description":   "Attacker modifies database queries to access or corrupt data.",
                "affected_component": "Database Layer",
                "severity":      "HIGH",
            },
            {
                "vulnerability": "Hardcoded JWT Secret",
                "stride":        "Spoofing",
                "description":   "Attacker forges JWT tokens to impersonate any user.",
                "affected_component": "Auth Service",
                "severity":      "CRITICAL",
            },
            {
                "vulnerability": "CVE-2024-33664 (python-jose)",
                "stride":        "Elevation of Privilege",
                "description":   "Algorithm confusion allows privilege escalation via crafted tokens.",
                "affected_component": "Token Validation",
                "severity":      "HIGH",
            },
            {
                "vulnerability": "Missing Token Expiry Enforcement",
                "stride":        "Repudiation",
                "description":   "Long-lived tokens allow denied actions to remain unattributable.",
                "affected_component": "Session Management",
                "severity":      "MEDIUM",
            },
        ]

    # ── Stage 6: Attack Path Analysis ────────────────────────────────────────

    def analyse_attack_paths(self, stride_threats: list[dict]) -> dict:
        paths = [
            {
                "id":       "AP-001",
                "severity": "CRITICAL",
                "title":    "Full Authentication Bypass via Token Forgery",
                "steps": [
                    "Attacker discovers hardcoded JWT secret in source code (CWE-798)",
                    "Attacker crafts a forged JWT token with admin privileges",
                    "Forged token accepted by Auth Service (CVE-2024-33664)",
                    "Attacker gains full administrative access to the application",
                ],
                "entry_point":  "Public Login Endpoint",
                "target":       "All Protected Resources",
                "cvss":         9.8,
            },
            {
                "id":       "AP-002",
                "severity": "HIGH",
                "title":    "Data Exfiltration via SQL Injection",
                "steps": [
                    "Attacker sends crafted payload to login endpoint",
                    "Unsanitised input reaches raw SQL query",
                    "Attacker extracts full user table including password hashes",
                    "Offline cracking of hashes leads to credential compromise",
                ],
                "entry_point":  "Login Form / API",
                "target":       "User Database",
                "cvss":         8.6,
            },
        ]
        return {"attack_paths": paths, "critical_count": 1, "high_count": 1}

    # ── Stage 7: Risk Scoring (DREAD) ─────────────────────────────────────────

    def calculate_risk(self, attack_paths: dict) -> dict:
        scores = [
            {
                "id":    "AP-001",
                "title": "Full Authentication Bypass",
                "dread": {
                    "damage":         9,
                    "reproducibility":8,
                    "exploitability": 9,
                    "affected_users": 10,
                    "discoverability":7,
                },
                "dread_score":        8.6,
                "exploitability_score": 0.86,
                "combined_score":     17.2,
                "risk_level":         "CRITICAL",
            },
            {
                "id":    "AP-002",
                "title": "SQL Injection Data Exfiltration",
                "dread": {
                    "damage":         8,
                    "reproducibility":7,
                    "exploitability": 7,
                    "affected_users": 9,
                    "discoverability":6,
                },
                "dread_score":        7.4,
                "exploitability_score": 0.74,
                "combined_score":     14.8,
                "risk_level":         "HIGH",
            },
        ]
        overall_score = 100 - int((scores[0]["dread_score"] * 10 + scores[1]["dread_score"] * 5) / 2)
        return {
            "scores":          scores,
            "overall_score":   max(overall_score, 0),
            "overall_risk":    "CRITICAL",
        }

    # ── Stage 8: Deployment Gate ──────────────────────────────────────────────

    def evaluate_gate(self, risk_data: dict, attack_path_data: dict) -> dict:
        score   = risk_data["overall_score"]
        blocked = risk_data["overall_risk"] in ("CRITICAL", "HIGH") or attack_path_data["critical_count"] > 0
        reasons = []
        if attack_path_data["critical_count"] > 0:
            reasons.append(f"{attack_path_data['critical_count']} critical attack path(s) detected")
        if risk_data["overall_risk"] == "CRITICAL":
            reasons.append("Overall risk level is CRITICAL")
        return {
            "security_score":       score,
            "decision":             "BLOCKED" if blocked else "APPROVED",
            "blocked":              blocked,
            "reasons":              reasons,
            "recommendations": [
                "Remove hardcoded JWT secret — load from environment variable or Vault",
                "Upgrade python-jose to ≥ 3.3.1 (fixes CVE-2024-33664)",
                "Replace raw SQL with parameterised queries / ORM",
                "Add token expiry and refresh rotation policy",
            ],
        }


# Singleton used by all stages
mock_engine = MockEngine()
