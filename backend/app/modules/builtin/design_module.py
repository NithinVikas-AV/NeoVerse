"""
design_module.py — System Architecture Design Module

WHY THIS MODULE:
  Architecture decisions are the hardest to change later in development.
  An insecure design (e.g., direct DB access without API layer, no
  authentication boundary, monolithic with no isolation) creates structural
  vulnerabilities that can't be patched at the code level.

  By generating and reviewing architecture BEFORE writing code, we catch:
  - Missing authentication layers
  - Unprotected internal APIs
  - Insecure direct object references in the data model
  - Missing audit logging boundaries
  - Over-privileged service accounts

WHAT IT DOES:
  Reads requirements output, generates a system architecture document:
  - High-level component diagram (text-based)
  - Data flow descriptions
  - API boundaries
  - Security boundaries and trust zones
  - Integration points and their risks
"""

from app.modules.core.base_module import BaseModule
from app.llm.llm_router import get_llm_client


class DesignModule(BaseModule):

    @property
    def module_id(self) -> str:
        return "design"

    async def run(self, project_context, accumulated_context, llm_provider, log_callback):
        await log_callback("llm", f"→ Sending to {llm_provider or 'gemini'}: architecture generation", "design")

        prompt_template = self._load_prompt("design_prompt.txt")
        project_str = self._format_project_context(project_context)
        requirements = accumulated_context.get("requirements", "No requirements provided.")

        prompt = prompt_template.format(
            project_context=project_str,
            requirements=requirements,
        )
        prompt += self._get_human_feedback(accumulated_context)

        client = await get_llm_client(llm_provider, module_id=self.module_id, log_callback=log_callback)
        output = await client.complete(prompt)

        await log_callback("llm", f"← Received: {len(output)} chars", "design")
        return output
