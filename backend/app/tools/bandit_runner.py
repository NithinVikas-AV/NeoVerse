"""
bandit_runner.py — Bandit Python AST Security Runner

WHY THIS FILE:
  Bandit is PyCQA's Python-specific security linter. Unlike Semgrep's
  pattern matching, Bandit builds the full Python AST and analyzes:
  - Dangerous function calls (eval, exec, input in Python 2)
  - Subprocess calls with shell=True
  - Hardcoded passwords/secrets via string analysis
  - Unsafe YAML loading (yaml.load vs yaml.safe_load)
  - Use of assert for security checks (removed in optimized builds)
  - SQL query string formatting

  WHY RUN BOTH SEMGREP AND BANDIT:
  They have overlapping but not identical rule sets. Semgrep has broader
  language coverage; Bandit has deeper Python-specific analysis.
  Running both maximizes coverage.

WHAT IT DOES:
  Runs `bandit -r -f json` on Python files, parses severity/confidence matrix.
"""

import asyncio
import json
import subprocess
from app.utils.logger import get_logger

log = get_logger(__name__)


class BanditRunner:
    """
    Runs Bandit on Python files and returns normalized security findings.
    """

    async def run(self, directory: str) -> list[dict]:
        try:
            result = await asyncio.to_thread(self._run_bandit, directory)
            return self._parse_results(result)
        except Exception as e:
            log.error("bandit_error", error=str(e))
            return []

    def _run_bandit(self, directory: str) -> dict:
        """Synchronous Bandit execution (called in thread pool)."""
        result = subprocess.run(
            [
                "bandit",
                "-r",           # Recursive
                "-f", "json",   # JSON output format
                "-ll",          # Only medium and high severity (filter noise)
                directory,
            ],
            capture_output=True,
            text=True,
            timeout=60,
        )
        try:
            return json.loads(result.stdout) if result.stdout else {}
        except json.JSONDecodeError:
            return {}

    def _parse_results(self, raw: dict) -> list[dict]:
        """Normalize Bandit JSON output to standard finding format."""
        findings = []
        for result in raw.get("results", []):
            # Bandit severity: HIGH, MEDIUM, LOW
            # Bandit confidence: HIGH, MEDIUM, LOW
            # We only report if BOTH severity AND confidence are MEDIUM+ 
            # WHY: Reduces false positives — low-confidence findings are noisy
            severity = result.get("issue_severity", "LOW")
            confidence = result.get("issue_confidence", "LOW")
            severity_rank = {"HIGH": 2, "MEDIUM": 1, "LOW": 0}

            if severity_rank.get(severity, 0) < 1 or severity_rank.get(confidence, 0) < 1:
                continue  # Skip low severity or low confidence

            # Extract CWE from Bandit's test metadata
            cwe_obj = result.get("issue_cwe", {})
            cwe = str(cwe_obj.get("id")) if cwe_obj else None

            findings.append({
                "tool": "bandit",
                "severity": severity,
                "message": result.get("issue_text", "Security issue detected"),
                "file": result.get("filename", "unknown"),
                "line": result.get("line_number", 0),
                "rule_id": result.get("test_id", ""),
                "cwe": cwe,
            })

        log.info("bandit_findings", count=len(findings))
        return findings
