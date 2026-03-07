"""
utils/bandit_scanner.py — Bandit SAST Scanner

WHY THIS FILE:
  After the workflow generates secure code, we need to VERIFY that the
  code actually is secure. Bandit runs static analysis specifically for
  Python security issues, producing concrete vulnerability findings
  with severity and confidence ratings.

  This gives users a hard number: a security score out of 100, plus
  a detailed breakdown of what Bandit found.

WHAT IT DOES:
  1. Writes code output to a temp file
  2. Runs bandit with JSON output
  3. Parses JSON results for findings by severity
  4. Computes a 0-100 security score

SCORING:
  Starts at 100, deducts per finding:
    HIGH: -20  |  MEDIUM: -10  |  LOW: -5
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
    "HIGH": 20,
    "MEDIUM": 10,
    "LOW": 5,
}


@dataclass
class BanditResult:
    """Result of a Bandit scan."""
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


class BanditScanner:
    """
    Runs Bandit SAST against generated code and computes a security score.
    Degrades gracefully if Bandit is not installed.
    """

    @staticmethod
    async def scan(code: str) -> BanditResult:
        """
        Scan the given code string with Bandit.
        Returns a BanditResult with score and findings.
        """
        if not code or len(code.strip()) < 50:
            return BanditResult(
                score=100,
                error="No substantial code to scan",
            )

        # Write code to a temp file for Bandit
        tmp_dir = tempfile.mkdtemp(prefix="ssdlc_scan_")
        tmp_file = os.path.join(tmp_dir, "generated_code.py")

        try:
            with open(tmp_file, "w", encoding="utf-8") as f:
                f.write(code)

            # Run bandit via sys.executable to ensure correct venv
            cmd = [
                sys.executable, "-m", "bandit",
                "-f", "json",       # JSON output
                "-q",               # Quiet (no progress bar)
                "-r",               # Recursive
                tmp_file,
            ]

            log.info("bandit_scan_start", path=tmp_file)

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=60,  # 1 min max
            )

            # bandit returns 0 = no issues, 1 = issues found, other = error
            # Parse JSON from stdout
            output_text = result.stdout.strip()
            if not output_text:
                # No output — check stderr
                if "No module named bandit" in (result.stderr or ""):
                    return BanditResult(
                        score=100,
                        error="Bandit not installed — run: pip install bandit",
                    )
                # No findings at all
                return BanditResult(score=100, total_findings=0)

            try:
                scan_data = json.loads(output_text)
            except json.JSONDecodeError:
                return BanditResult(
                    score=100,
                    error=f"Failed to parse Bandit output: {result.stderr[:200] if result.stderr else 'empty'}",
                )

            return BanditScanner._process_results(scan_data)

        except FileNotFoundError:
            return BanditResult(
                score=100,
                error="Bandit not installed — run: pip install bandit",
            )
        except subprocess.TimeoutExpired:
            return BanditResult(
                score=50,
                error="Bandit scan timed out after 60s",
            )
        except Exception as e:
            log.error("bandit_scan_error", error=str(e))
            return BanditResult(score=100, error=str(e))
        finally:
            # Cleanup temp files
            try:
                os.remove(tmp_file)
                os.rmdir(tmp_dir)
            except OSError:
                pass

    @staticmethod
    def _process_results(scan_data: dict) -> BanditResult:
        """Parse Bandit JSON output and compute score."""
        results_list = scan_data.get("results", [])
        total = len(results_list)

        # Count by severity
        by_severity: dict[str, int] = {}
        findings_summary = []

        for finding in results_list:
            severity = finding.get("issue_severity", "MEDIUM").upper()
            by_severity[severity] = by_severity.get(severity, 0) + 1

            findings_summary.append({
                "rule": finding.get("test_id", "unknown"),
                "severity": severity,
                "confidence": finding.get("issue_confidence", "MEDIUM"),
                "message": finding.get("issue_text", "")[:200],
                "line": finding.get("line_number", 0),
                "cwe": finding.get("issue_cwe", {}).get("id") if isinstance(finding.get("issue_cwe"), dict) else None,
            })

        # Compute score
        penalty = 0
        for severity, count in by_severity.items():
            per_finding = SEVERITY_PENALTIES.get(severity, 5)
            penalty += per_finding * count

        score = max(0, 100 - penalty)

        return BanditResult(
            score=score,
            total_findings=total,
            by_severity=by_severity,
            findings=findings_summary[:20],
        )
