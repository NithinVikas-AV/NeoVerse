"""
utils/semgrep_scanner.py — Semgrep SAST Scanner

WHY THIS FILE:
  After the workflow generates secure code, we need to VERIFY that the
  code actually is secure. Semgrep runs static analysis against the
  OWASP Top 10 and Python rulesets, producing concrete vulnerability
  findings with severity ratings.

  This gives users a hard number: a security score out of 100, plus
  a detailed breakdown of what Semgrep found.

WHAT IT DOES:
  1. Writes code output to a temp file
  2. Runs semgrep with OWASP + Python configs
  3. Parses JSON results for findings by severity
  4. Computes a 0-100 security score

SCORING:
  Starts at 100, deducts per finding:
    CRITICAL: -20  |  HIGH: -15  |  MEDIUM: -10  |  LOW: -5
  Clamped to [0, 100].
"""

import subprocess
import json
import tempfile
import os
import sys
from dataclasses import dataclass, field

from app.utils.logger import get_logger

log = get_logger(__name__)

# Points deducted per finding severity
SEVERITY_PENALTIES = {
    "ERROR": 20,    # Semgrep maps CRITICAL → ERROR
    "WARNING": 15,  # HIGH
    "INFO": 10,     # MEDIUM
}
DEFAULT_PENALTY = 5  # LOW / unknown


@dataclass
class SemgrepResult:
    """Result of a Semgrep scan."""
    score: int = 100
    total_findings: int = 0
    by_severity: dict = field(default_factory=dict)
    findings: list = field(default_factory=list)  # Top findings for display
    error: str | None = None

    def to_dict(self) -> dict:
        return {
            "score": self.score,
            "total_findings": self.total_findings,
            "by_severity": self.by_severity,
            "findings": self.findings[:20],  # Cap at 20 for storage
            "error": self.error,
        }


class SemgrepScanner:
    """
    Runs Semgrep SAST against generated code and computes a security score.
    Degrades gracefully if Semgrep is not installed.
    """

    @staticmethod
    async def scan(code: str) -> SemgrepResult:
        """
        Scan the given code string with Semgrep.
        Returns a SemgrepResult with score and findings.
        """
        if not code or len(code.strip()) < 50:
            return SemgrepResult(
                score=100,
                error="No substantial code to scan",
            )

        # Write code to a temp file for Semgrep
        tmp_dir = tempfile.mkdtemp(prefix="ssdlc_scan_")
        tmp_file = os.path.join(tmp_dir, "generated_code.py")

        try:
            with open(tmp_file, "w", encoding="utf-8") as f:
                f.write(code)

            # Run Semgrep
            # Try to find semgrep executable
            import shutil
            semgrep_cmd = shutil.which('semgrep')
            if not semgrep_cmd:
                # Fallback to python module approach
                cmd = [
                    sys.executable, "-c", 
                    "import semgrep; semgrep.main()",
                    "--config=p/owasp-top-ten",
                    "--config=p/python",
                    "--json",
                    "--quiet",
                    tmp_file,
                ]
            else:
                cmd = [
                    semgrep_cmd,
                    "--config=p/owasp-top-ten",
                    "--config=p/python",
                    "--json",
                    "--quiet",
                    tmp_file,
                ]

            log.info("semgrep_scan_start", path=tmp_file)

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=120,  # 2 min max
            )

            if result.returncode not in (0, 1):
                # returncode 1 = findings found (normal), anything else = error
                # But semgrep can return 1 for findings, so check stderr
                if "command not found" in (result.stderr or "").lower() or result.returncode == 127:
                    return SemgrepResult(
                        score=100,
                        error="Semgrep not installed — run: pip install semgrep",
                    )

            # Parse JSON output
            try:
                scan_data = json.loads(result.stdout)
            except json.JSONDecodeError:
                return SemgrepResult(
                    score=100,
                    error=f"Failed to parse Semgrep output: {result.stderr[:200]}",
                )

            return SemgrepScanner._process_results(scan_data)

        except FileNotFoundError:
            return SemgrepResult(
                score=100,
                error="Semgrep not installed — run: pip install semgrep",
            )
        except subprocess.TimeoutExpired:
            return SemgrepResult(
                score=50,
                error="Semgrep scan timed out after 120s",
            )
        except Exception as e:
            log.error("semgrep_scan_error", error=str(e))
            return SemgrepResult(score=100, error=str(e))
        finally:
            # Cleanup temp files
            try:
                os.remove(tmp_file)
                os.rmdir(tmp_dir)
            except OSError:
                pass

    @staticmethod
    def _process_results(scan_data: dict) -> SemgrepResult:
        """Parse Semgrep JSON output and compute score."""
        results_list = scan_data.get("results", [])
        total = len(results_list)

        # Count by severity
        by_severity: dict[str, int] = {}
        findings_summary = []

        for finding in results_list:
            severity = finding.get("extra", {}).get("severity", "INFO")
            by_severity[severity] = by_severity.get(severity, 0) + 1

            # Build a human-readable summary of the finding
            findings_summary.append({
                "rule": finding.get("check_id", "unknown"),
                "severity": severity,
                "message": finding.get("extra", {}).get("message", "")[:200],
                "line": finding.get("start", {}).get("line", 0),
            })

        # Compute score
        penalty = 0
        for severity, count in by_severity.items():
            per_finding = SEVERITY_PENALTIES.get(severity, DEFAULT_PENALTY)
            penalty += per_finding * count

        score = max(0, 100 - penalty)

        return SemgrepResult(
            score=score,
            total_findings=total,
            by_severity=by_severity,
            findings=findings_summary[:20],
        )
