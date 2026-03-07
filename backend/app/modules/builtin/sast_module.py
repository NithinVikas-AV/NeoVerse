"""
sast_module.py — SAST Static Analysis Module

WHY THIS MODULE:
  LLMs can generate subtly insecure code even with good prompts.
  "Secure-looking" code can still have:
  - MD5/SHA1 usage (deprecated, collision-vulnerable)
  - Hardcoded test credentials that made it to prod
  - Use of `eval()` or `exec()` with user-controlled input
  - SQL string concatenation buried in a helper function

  Static analysis tools catch these patterns deterministically.
  They don't need an LLM — they scan the AST and file content directly.

  WHY BOTH SEMGREP AND BANDIT:
  - Semgrep: Multi-language, 3000+ rules, regex-based pattern matching
             Catches: injection patterns, insecure deserialization, weak crypto
  - Bandit:  Python-specific AST analysis
             Catches: subprocess calls, unsafe YAML loading, assert usage in tests
  - They have DIFFERENT rule sets — running both increases coverage

  WHY NO LLM in this module:
  - Tools are deterministic — no hallucinations
  - Faster than LLM calls
  - Results are precise (line numbers, severity, confidence)
  - This module demonstrates that not EVERYTHING in the pipeline needs AI

WHAT IT DOES:
  1. Extracts code blocks from the secure_code module output
  2. Writes them to temporary files
  3. Runs Semgrep + Bandit as subprocesses
  4. Parses JSON output from both tools
  5. Returns aggregated findings sorted by severity
"""

import re
import tempfile
import os
from app.modules.core.base_module import BaseModule
from app.tools.semgrep_runner import SemgrepRunner
from app.tools.bandit_runner import BanditRunner


class SASTModule(BaseModule):

    @property
    def module_id(self) -> str:
        return "sast"

    async def run(self, project_context, accumulated_context, llm_provider, log_callback):
        await log_callback("tool", "🔍 Extracting code blocks from previous output...", "sast")

        code_output = accumulated_context.get("secure_code", "")
        code_blocks = self._extract_code_blocks(code_output)

        if not code_blocks:
            await log_callback("warn", "⚠ No code blocks found to scan", "sast")
            return "SAST: No code blocks detected in previous module output."

        # Write code to temp directory for tool execution
        results = []
        with tempfile.TemporaryDirectory() as tmpdir:
            files_written = []
            for i, (lang, code) in enumerate(code_blocks):
                ext = self._lang_to_extension(lang)
                filepath = os.path.join(tmpdir, f"code_{i}{ext}")
                with open(filepath, "w") as f:
                    f.write(code)
                files_written.append(filepath)

            await log_callback("tool", f"🔍 Scanning {len(files_written)} code files...", "sast")

            # ── Semgrep ───────────────────────────────────────────────────────
            await log_callback("tool", "🔍 Running Semgrep (python.lang.security.*)", "sast")
            semgrep = SemgrepRunner()
            semgrep_findings = await semgrep.run(tmpdir)

            # ── Bandit (Python only) ──────────────────────────────────────────
            py_files = [f for f in files_written if f.endswith(".py")]
            bandit_findings = []
            if py_files:
                await log_callback("tool", "🔍 Running Bandit (AST analysis)", "sast")
                bandit = BanditRunner()
                bandit_findings = await bandit.run(tmpdir)

        # ── Aggregate and format results ──────────────────────────────────────
        all_findings = semgrep_findings + bandit_findings
        high = [f for f in all_findings if f.get("severity") == "HIGH"]
        medium = [f for f in all_findings if f.get("severity") == "MEDIUM"]
        low = [f for f in all_findings if f.get("severity") == "LOW"]

        for severity, findings in [("HIGH", high), ("MEDIUM", medium)]:
            for finding in findings:
                await log_callback(
                    "warn" if severity == "MEDIUM" else "fail",
                    f"⚠ {finding.get('tool')}: {finding.get('message')} (CWE-{finding.get('cwe', '?')})",
                    "sast",
                )

        await log_callback(
            "pass",
            f"✓ SAST complete — {len(high)} HIGH, {len(medium)} MEDIUM, {len(low)} LOW",
            "sast",
        )

        return self._format_findings(all_findings)

    def _extract_code_blocks(self, text: str) -> list[tuple[str, str]]:
        """Extract ```lang code ``` blocks from markdown output."""
        pattern = r"```(\w+)?\n(.*?)```"
        matches = re.findall(pattern, text, re.DOTALL)
        return [(lang or "python", code.strip()) for lang, code in matches if len(code.strip()) > 50]

    def _lang_to_extension(self, lang: str) -> str:
        extensions = {
            "python": ".py", "py": ".py",
            "javascript": ".js", "js": ".js",
            "typescript": ".ts", "ts": ".ts",
            "java": ".java", "go": ".go",
        }
        return extensions.get(lang.lower(), ".py")

    def _format_findings(self, findings: list[dict]) -> str:
        if not findings:
            return "SAST Analysis Complete\n\nNo security issues found."

        lines = ["SAST Analysis Results", "=" * 40, ""]
        for f in sorted(findings, key=lambda x: {"HIGH": 0, "MEDIUM": 1, "LOW": 2}.get(x.get("severity", "LOW"), 3)):
            lines.append(f"[{f.get('severity', 'UNKNOWN')}] {f.get('message', 'Unknown issue')}")
            lines.append(f"  Tool: {f.get('tool', 'unknown')} | CWE: {f.get('cwe', 'N/A')}")
            lines.append(f"  File: {f.get('file', 'unknown')}:{f.get('line', 0)}")
            lines.append("")

        return "\n".join(lines)
