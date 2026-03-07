"""
report_module.py — Security Report Generation Module

WHY THIS MODULE:
  All previous modules produce technical output: requirements specs,
  architecture diagrams, threat matrices, code, SAST findings.
  Stakeholders, managers, and auditors need ONE document, not 6 raw outputs.

  This module is the final pipeline step that bridges technical findings
  and business-readable risk communication. A developer can share the
  raw module outputs; a CISO needs this report.

WHAT IT DOES:
  Aggregates ALL previous module outputs and generates a structured report:
  1. Executive Summary — risk posture in plain language
  2. Risk Matrix — threats by likelihood × impact
  3. Architecture Security Review — findings from design analysis
  4. Threat Model Summary — top threats with DREAD scores
  5. SAST Findings — code-level vulnerabilities
  6. Remediation Roadmap — prioritized action items
"""

from app.modules.core.base_module import BaseModule
from app.llm.llm_router import get_llm_client


class ReportModule(BaseModule):

    @property
    def module_id(self) -> str:
        return "report"

    async def run(self, project_context, accumulated_context, llm_provider, log_callback):
        await log_callback("llm", "→ Aggregating all module outputs for report...", "report")

        prompt_template = self._load_prompt("report_prompt.txt")
        project_str = self._format_project_context(project_context)
        all_outputs = self._format_previous_outputs(accumulated_context)

        prompt = prompt_template.format(
            project_context=project_str,
            all_outputs=all_outputs,
        )
        prompt += self._get_human_feedback(accumulated_context)

        await log_callback("llm", f"→ Sending to {llm_provider or 'gemini'}: executive report generation", "report")

        client = await get_llm_client(llm_provider, module_id=self.module_id, log_callback=log_callback)
        output = await client.complete(prompt)

        await log_callback("llm", f"← Received: {len(output)} chars (report generated)", "report")
        return output
