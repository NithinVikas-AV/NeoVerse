# ai_engine.py
# ─────────────────────────────────────────────────────────────────────────────
# Gemini-powered engine using the NEW google-genai SDK (v1.0+)
# Model: gemini-1.5-flash (free tier)
# Get key: https://aistudio.google.com/app/apikey
# ─────────────────────────────────────────────────────────────────────────────

from __future__ import annotations
import os, json, re
from google import genai
from google.genai import types
from dotenv import load_dotenv

load_dotenv()

CLIENT = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
MODEL  = "gemini-2.5-flash"


# ── Core helpers ──────────────────────────────────────────────────────────────

def _ask(prompt: str, max_tokens: int = 2048) -> str:
    """Single Gemini call → raw text."""
    response = CLIENT.models.generate_content(
        model=MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            max_output_tokens=max_tokens,
            temperature=0.2,
        ),
    )
    return response.text.strip()


def _extract_json(raw: str) -> str:
    """Robustly pull JSON out of Gemini response regardless of formatting."""
    # Strip all markdown fences
    cleaned = re.sub(r"```(?:json)?\s*", "", raw).replace("```", "").strip()

    if cleaned.startswith("{") or cleaned.startswith("["):
        return cleaned

    # Find outermost { } or [ ]
    obj = re.search(r"\{.*\}", cleaned, re.DOTALL)
    arr = re.search(r"\[.*\]", cleaned, re.DOTALL)

    if obj and arr:
        return obj.group() if obj.start() < arr.start() else arr.group()
    if obj:
        return obj.group()
    if arr:
        return arr.group()
    return cleaned


def _ask_json(prompt: str, max_tokens: int = 2048) -> dict | list:
    # Try with requested tokens, then retry with 4096 if JSON is truncated
    for attempt_tokens in [max_tokens, 4096, 8192]:
        raw     = _ask(prompt, attempt_tokens)
        cleaned = _extract_json(raw)
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            if attempt_tokens == 8192:
                raise ValueError(f"Invalid JSON from Gemini after retries.\nRaw:\n{raw[:800]}")
            # JSON truncated — retry with more tokens
            continue


# ── Stage 2: Architecture Generation ─────────────────────────────────────────

def generate_architecture(requirement: str) -> dict:
    prompt = f"""You are a senior security architect.
Output ONLY raw JSON. No markdown. No code fences. No explanation.

{{
  "diagram": "graph TD\\n    Client[\\"👤 Client\\"]\\n    API[\\"🔀 API Gateway\\"]\\n    Client -->|HTTPS| API",
  "controls": [
    {{"id": "C1", "control": "JWT Authentication", "category": "Identity", "priority": "HIGH"}}
  ]
}}

Generate secure architecture for: {requirement}
- Mermaid graph TD with emoji labels, use \\n for newlines inside the JSON string
- 6-8 security controls, priority = HIGH | MEDIUM | LOW
RAW JSON ONLY."""

    data = _ask_json(prompt, max_tokens=1500)
    return {"diagram": data["diagram"], "controls": data["controls"]}


# ── Stage 3: Code Generation ──────────────────────────────────────────────────

def generate_code(requirement: str) -> dict:
    # Ask for raw code directly — never embed code inside JSON
    prompt = f"""You are a senior secure software engineer.
Write secure Python FastAPI code for: {requirement}

Requirements:
- Input validation, auth middleware, logging, error handling
- Include 2-3 intentional security flaws labelled with # SECURITY-ISSUE comments
- Output ONLY the raw Python source code
- No explanations, no markdown, no code fences, just Python starting with imports"""

    code = _ask(prompt, max_tokens=2048)
    code = re.sub(r"^```(?:python)?\s*", "", code, flags=re.MULTILINE)
    code = re.sub(r"```\s*$", "", code, flags=re.MULTILINE).strip()
    words    = re.findall(r"[a-z]+", requirement.lower())
    filename = "_".join(words[:3]) + ".py" if words else "service.py"
    return {"language": "python", "filename": filename, "code": code}

def run_security_scan(code: str) -> dict:
    snippet = code[:2500]
    prompt = f"""You are a security scanner (Semgrep + pip-audit).
Output ONLY raw JSON. No markdown. No code fences. No explanation.

{{
  "semgrep": [
    {{"tool":"semgrep","rule_id":"python.security.hardcoded-secret","severity":"CRITICAL","title":"Hardcoded Secret","message":"Secret key is hardcoded","line":5,"cwe":"CWE-798"}}
  ],
  "dependencies": [
    {{"tool":"pip-audit","package":"requests","version":"2.25.0","severity":"HIGH","title":"SSRF vulnerability","cve":"CVE-2023-1234","fixed_in":"2.31.0"}}
  ],
  "summary": {{"critical":1,"high":1,"medium":0,"low":0}}
}}

Scan this Python code. Find all # SECURITY-ISSUE comments and real vulnerabilities:

{snippet}

RAW JSON ONLY."""

    data = _ask_json(prompt, max_tokens=2500)
    semgrep = data.get("semgrep", [])
    deps    = data.get("dependencies", [])
    all_f   = semgrep + deps
    return {
        "semgrep": semgrep,
        "dependencies": deps,
        "summary": {
            "critical": sum(1 for f in all_f if f.get("severity") == "CRITICAL"),
            "high":     sum(1 for f in all_f if f.get("severity") == "HIGH"),
            "medium":   sum(1 for f in all_f if f.get("severity") == "MEDIUM"),
            "low":      sum(1 for f in all_f if f.get("severity") == "LOW"),
        },
    }


# ── Stage 5: STRIDE Threat Modelling ─────────────────────────────────────────

def run_stride(scan_results: dict) -> list[dict]:
    # scan_results may be the full stage dict (with stage/status keys) or raw findings list
    if isinstance(scan_results, list):
        findings = scan_results
    else:
        findings = scan_results.get("semgrep", []) + scan_results.get("dependencies", [])
    prompt = f"""You are a STRIDE threat modelling expert.
Output ONLY a raw JSON array. No markdown. No code fences. No explanation.

[
  {{
    "vulnerability": "Hardcoded Secret",
    "stride": "Spoofing",
    "description": "Attacker forges tokens using the exposed secret",
    "affected_component": "Auth Service",
    "severity": "CRITICAL"
  }}
]

Map each finding to a STRIDE category:
Spoofing / Tampering / Repudiation / Information Disclosure / Denial of Service / Elevation of Privilege

Findings:
{json.dumps(findings, indent=2)}

RAW JSON ARRAY ONLY."""

    result = _ask_json(prompt, max_tokens=2500)
    # Unwrap if Gemini returns an object instead of array
    if isinstance(result, dict):
        for key in ("threats", "stride_threats", "results", "items", "data"):
            if isinstance(result.get(key), list):
                return result[key]
        for v in result.values():
            if isinstance(v, list):
                return v
        return []
    return result if isinstance(result, list) else []


# ── Stage 6: Attack Path Analysis ────────────────────────────────────────────

def analyse_attack_paths(stride_threats: list[dict]) -> dict:
    prompt = f"""You are a penetration tester finding chained attack paths.
Output ONLY raw JSON. No markdown. No code fences. No explanation.

{{
  "attack_paths": [
    {{
      "id": "AP-001",
      "severity": "CRITICAL",
      "title": "Full Auth Bypass",
      "steps": ["Step 1: Attacker finds exposed secret", "Step 2: Forges JWT token", "Step 3: Gains admin access"],
      "entry_point": "Login Endpoint",
      "target": "All Protected Resources",
      "cvss": 9.8
    }}
  ],
  "critical_count": 1,
  "high_count": 0
}}

Find 2-3 chained attack paths from these STRIDE threats:
{json.dumps(stride_threats, indent=2)}

RAW JSON ONLY."""

    data = _ask_json(prompt, max_tokens=2500)
    paths = data.get("attack_paths", [])
    return {
        "attack_paths":   paths,
        "critical_count": sum(1 for p in paths if p.get("severity") == "CRITICAL"),
        "high_count":     sum(1 for p in paths if p.get("severity") == "HIGH"),
    }


# ── Stage 7: Risk Scoring (DREAD) ────────────────────────────────────────────

def calculate_risk(attack_paths: dict) -> dict:
    prompt = f"""You are a risk analyst using DREAD scoring.
Output ONLY raw JSON. No markdown. No code fences. No explanation.

{{
  "scores": [
    {{
      "id": "AP-001",
      "title": "Full Auth Bypass",
      "dread": {{"damage":9,"reproducibility":8,"exploitability":9,"affected_users":10,"discoverability":7}},
      "dread_score": 8.6,
      "exploitability_score": 0.9,
      "combined_score": 17.6,
      "risk_level": "CRITICAL"
    }}
  ],
  "overall_score": 25,
  "overall_risk": "CRITICAL"
}}

Score these attack paths:
{json.dumps(attack_paths.get("attack_paths", []), indent=2)}

Rules: each DREAD dimension 1-10, dread_score=average of 5,
exploitability_score=exploitability/10, combined_score=dread_score+(exploitability_score*10),
overall_score=0-100 (100=perfectly secure), overall_risk=worst risk level.
RAW JSON ONLY."""

    return _ask_json(prompt, max_tokens=2000)


# ── Stage 8: Deployment Gate ──────────────────────────────────────────────────

def evaluate_gate(risk_data: dict, attack_path_data: dict) -> dict:
    overall_score  = risk_data.get("overall_score", 0)
    overall_risk   = risk_data.get("overall_risk", "CRITICAL")
    critical_count = attack_path_data.get("critical_count", 0)
    high_count     = attack_path_data.get("high_count", 0)

    # Always compute locally — reliable, no extra API call needed
    blocked = overall_risk in ("CRITICAL", "HIGH") or critical_count > 0 or overall_score < 75

    reasons = []
    if critical_count > 0:
        reasons.append(f"{critical_count} critical attack path(s) detected")
    if overall_risk in ("CRITICAL", "HIGH"):
        reasons.append(f"Overall risk level is {overall_risk}")
    if overall_score < 75:
        reasons.append(f"Security score {overall_score}/100 is below the 75 threshold")
    if not reasons and not blocked:
        reasons.append("All security checks passed")

    # Ask Gemini only for the recommendations
    try:
        prompt = f"""You are a DevSecOps security expert.
Output ONLY a raw JSON array of 4 specific remediation recommendations. No markdown. No code fences.

["Fix 1", "Fix 2", "Fix 3", "Fix 4"]

Based on this security analysis (overall risk: {overall_risk}, score: {overall_score}/100,
critical paths: {critical_count}), list 4 specific actionable fixes.
RAW JSON ARRAY ONLY."""

        recs = _ask_json(prompt, max_tokens=800)
        if not isinstance(recs, list):
            raise ValueError("Not a list")
        recommendations = [r for r in recs if isinstance(r, str)]
    except Exception:
        recommendations = [
            "Remove all hardcoded secrets — use environment variables or a secrets vault",
            "Upgrade all dependencies to their latest patched versions",
            "Add parameterised queries / ORM to prevent SQL injection",
            "Implement token expiry, rotation, and refresh policies",
        ]

    return {
        "security_score":    overall_score,
        "decision":          "BLOCKED" if blocked else "APPROVED",
        "blocked":           blocked,
        "reasons":           reasons,
        "recommendations":   recommendations,
    }