"""
bandit_runner.py — Bandit Static Analysis Runner

WHY THIS FILE:
  Bandit is a Python-native SAST tool designed to find common security
  issues in Python code. It works reliably on Windows and Linux, installs
  with pip, and produces structured JSON output.

WHAT IT DOES:
  Runs `python -m bandit -r -f json` on a directory of extracted code files.
  Parses the JSON findings and normalizes them to our standard finding format.
"""

import asyncio
import json
import subprocess
import sys
from app.utils.logger import get_logger

log = get_logger(__name__)


class BanditRunner:
    """
    Runs Bandit on a directory and returns normalized security findings.
    """

    async def run(self, directory: str) -> list[dict]:
        """
        Execute Bandit and parse findings.

        Args:
            directory: Path to directory containing code files to scan

        Returns:
            List of normalized finding dicts with severity, message, file, line, cwe
        """
        try:
            # Run Bandit in a thread pool to avoid blocking the event loop
            result = await asyncio.to_thread(
                self._run_bandit, directory
            )
            return self._parse_results(result)
        except Exception as e:
            log.error("bandit_error", error=str(e))
            return []

    def _run_bandit(self, directory: str) -> dict:
        """Synchronous Bandit execution (called in thread pool)."""
        cmd = [
            sys.executable, "-m", "bandit",
            "-r",                # Recursive scan
            "-f", "json",        # Machine-parseable output
            "-q",                # Quiet mode
            directory,
        ]

        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=120,
        )
        try:
            return json.loads(result.stdout) if result.stdout.strip() else {}
        except json.JSONDecodeError:
            log.warning("bandit_json_parse_error", stdout=result.stdout[:200] if result.stdout else "empty")
            return {}

    def _parse_results(self, raw: dict) -> list[dict]:
        """Normalize Bandit JSON output to standard finding format."""
        findings = []
        for result in raw.get("results", []):
            severity = result.get("issue_severity", "MEDIUM").upper()

            # Extract CWE from issue_cwe if available
            cwe_data = result.get("issue_cwe", {})
            cwe = str(cwe_data.get("id", "")) if isinstance(cwe_data, dict) else None

            findings.append({
                "tool": "bandit",
                "severity": severity,
                "confidence": result.get("issue_confidence", "MEDIUM"),
                "message": result.get("issue_text", "Security issue detected"),
                "file": result.get("filename", "unknown"),
                "line": result.get("line_number", 0),
                "rule_id": result.get("test_id", ""),
                "cwe": cwe,
            })

        log.info("bandit_findings", count=len(findings))
        return findings
