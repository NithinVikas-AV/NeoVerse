"""
semgrep_runner.py — Semgrep Static Analysis Runner

WHY THIS FILE:
  Semgrep is a fast, syntax-aware static analysis tool with 3000+ rules
  covering 30+ languages. It uses pattern matching on the AST (not just
  regex) so it understands code structure and avoids false positives.

  WHY SHELL OUT (subprocess) vs Python API:
  - Semgrep is written in OCaml. The Python package is a CLI wrapper.
  - The CLI is the primary interface — subprocess is the correct approach.
  - We capture JSON output for structured parsing.

WHAT IT DOES:
  Runs `semgrep --config=auto --json` on a directory of extracted code files.
  Parses the JSON findings and normalizes them to our standard finding format.
"""

import asyncio
import json
import subprocess
import sys
from app.utils.logger import get_logger

log = get_logger(__name__)


class SemgrepRunner:
    """
    Runs Semgrep on a directory and returns normalized security findings.
    """

    async def run(self, directory: str) -> list[dict]:
        """
        Execute Semgrep and parse findings.

        Args:
            directory: Path to directory containing code files to scan

        Returns:
            List of normalized finding dicts with severity, message, file, line, cwe
        """
        try:
            # Run Semgrep in a thread pool to avoid blocking the event loop
            # WHY: subprocess.run is synchronous — asyncio.to_thread prevents blocking
            result = await asyncio.to_thread(
                self._run_semgrep, directory
            )
            return self._parse_results(result)
        except Exception as e:
            log.error("semgrep_error", error=str(e))
            return []

    def _run_semgrep(self, directory: str) -> dict:
        """Synchronous Semgrep execution (called in thread pool)."""
        # Try to find semgrep executable
        import shutil
        semgrep_cmd = shutil.which('semgrep')
        if not semgrep_cmd:
            # Fallback to python module approach
            cmd = [
                sys.executable, "-c", 
                "import semgrep; semgrep.main()",
                "--config=p/owasp-top-ten",  # OWASP Top 10 vulnerability rules
                "--config=p/python",          # Python-specific security rules
                "--json",                     # Machine-parseable output
                "--no-git-ignore",            # Scan temp files even if gitignored
                "--quiet",
                directory,
            ]
        else:
            cmd = [
                semgrep_cmd,
                "--config=p/owasp-top-ten",  # OWASP Top 10 vulnerability rules
                "--config=p/python",          # Python-specific security rules
                "--json",                     # Machine-parseable output
                "--no-git-ignore",            # Scan temp files even if gitignored
                "--quiet",
                directory,
            ]
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=120,  # 120s max — OWASP rules can take longer
        )
        try:
            return json.loads(result.stdout) if result.stdout else {}
        except json.JSONDecodeError:
            log.warning("semgrep_json_parse_error", stdout=result.stdout[:200])
            return {}

    def _parse_results(self, raw: dict) -> list[dict]:
        """Normalize Semgrep JSON output to standard finding format."""
        findings = []
        for result in raw.get("results", []):
            severity_map = {
                "ERROR": "HIGH",
                "WARNING": "MEDIUM",
                "INFO": "LOW",
            }
            raw_severity = result.get("extra", {}).get("severity", "WARNING")

            # Extract CWE from metadata if available
            metadata = result.get("extra", {}).get("metadata", {})
            cwe = None
            if isinstance(metadata.get("cwe"), list):
                cwe_raw = metadata["cwe"][0] if metadata["cwe"] else ""
                cwe = cwe_raw.replace("CWE-", "") if cwe_raw else None

            findings.append({
                "tool": "semgrep",
                "severity": severity_map.get(raw_severity, "MEDIUM"),
                "message": result.get("extra", {}).get("message", "Security issue detected"),
                "file": result.get("path", "unknown"),
                "line": result.get("start", {}).get("line", 0),
                "rule_id": result.get("check_id", ""),
                "cwe": cwe,
            })

        log.info("semgrep_findings", count=len(findings))
        return findings
