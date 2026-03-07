"""
sast_module.py — SAST Static Analysis Module (Bandit)

WHY THIS MODULE:
  LLMs can generate subtly insecure code even with good prompts.
  Static analysis tools catch these patterns deterministically.
  They don't need an LLM — they scan the AST and file content directly.

  WHY BANDIT:
  - Python-native SAST tool, installs cleanly via pip
  - Catches: injection patterns, insecure deserialization, weak crypto
  - No hallucinations, precise results (line numbers, severity, confidence)
  - Works reliably on Windows and Linux

WHAT IT DOES:
  1. Extracts code blocks from the secure_code module output
  2. Writes them to temporary files
  3. Runs Bandit as a subprocess
  4. Parses JSON output and returns findings sorted by severity
"""

import re
import tempfile
import os
from app.modules.core.base_module import BaseModule
from app.tools.bandit_runner import BanditRunner


class SASTModule(BaseModule):

    @property
    def module_id(self) -> str:
        return "sast"

    async def run(self, project_context, accumulated_context, llm_provider, log_callback):
        await log_callback("tool", "🔍 Extracting code blocks for scanning...", "sast")

        # Try previous module output first, fall back to project input
        code_output = accumulated_context.get("secure_code", "")
        code_blocks = self._extract_code_blocks(code_output)

        if not code_blocks:
            # Fall back: scan code blocks from project input description
            project_desc = project_context.get("description", "")
            code_blocks = self._extract_code_blocks(project_desc)
            if code_blocks:
                await log_callback("info", f"📋 No previous code output — scanning {len(code_blocks)} code blocks from project input", "sast")

        if not code_blocks:
            # Last resort: treat the raw project input as code directly
            raw_input = project_context.get("description", "")
            if len(raw_input.strip()) > 30:
                await log_callback("info", "📋 No fenced code blocks found — scanning raw project input as code", "sast")
                # Try to detect language from content
                lang = "python"
                if "function " in raw_input or "const " in raw_input or "var " in raw_input:
                    lang = "javascript"
                elif "public class " in raw_input or "public static void" in raw_input:
                    lang = "java"
                elif "func " in raw_input and "package " in raw_input:
                    lang = "go"
                code_blocks = [(lang, raw_input.strip())]

        if not code_blocks:
            await log_callback("warn", "⚠ No code found to scan — paste code in the project input or add a code generation module before SAST", "sast")
            return "SAST: No code detected. Paste your code in the project input or add a code generation module upstream."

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

            # ── Bandit ───────────────────────────────────────────────────────
            await log_callback("tool", "🔍 Running Bandit static analysis", "sast")
            bandit = BanditRunner()
            all_findings = await bandit.run(tmpdir)

        # ── Aggregate and format results ──────────────────────────────────────
        high = [f for f in all_findings if f.get("severity") == "HIGH"]
        medium = [f for f in all_findings if f.get("severity") == "MEDIUM"]
        low = [f for f in all_findings if f.get("severity") == "LOW"]

        for severity, findings in [("HIGH", high), ("MEDIUM", medium)]:
            for finding in findings:
                await log_callback(
                    "warn" if severity == "MEDIUM" else "fail",
                    f"⚠ Bandit: {finding.get('message')} (CWE-{finding.get('cwe', '?')})",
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
