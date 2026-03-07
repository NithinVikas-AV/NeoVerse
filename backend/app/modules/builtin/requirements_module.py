"""
requirements_module.py — Requirements Analysis Module

WHY THIS MODULE:
  Security is almost always an afterthought in traditional SDLC.
  Developers write code first, then the security team finds problems.
  By forcing requirements (including security requirements) to be documented
  FIRST, we embed security thinking from day one.

  This is the FIRST module in the default pipeline. Everything downstream
  (design, threat model, code) builds on these requirements.

WHAT IT DOES:
  1. Takes the project description from project_context
  2. Injects it into requirements_prompt.txt
  3. Sends to Gemini Flash (best for structured analysis)
  4. Returns a structured requirements document with:
     - Functional requirements
     - Non-functional requirements
     - Security requirements
     - Compliance considerations

CONTEXT PRODUCED (used by downstream modules):
  "REQUIREMENTS OUTPUT" → Design module uses this to design the system
"""

from app.modules.core.base_module import BaseModule
from app.llm.llm_router import get_llm_client


class RequirementsModule(BaseModule):

    @property
    def module_id(self) -> str:
        return "requirements"

    async def run(self, project_context, accumulated_context, llm_provider, log_callback):
        await log_callback("llm", "→ Loading requirements extraction prompt", "requirements")

        prompt_template = self._load_prompt("requirements_prompt.txt")
        project_str = self._format_project_context(project_context)

        prompt = prompt_template.format(project_context=project_str)
        prompt += self._get_human_feedback(accumulated_context)

        await log_callback("llm", f"→ Sending to {llm_provider or 'gemini'}: requirements extraction", "requirements")

        client = await get_llm_client(llm_provider, module_id=self.module_id, log_callback=log_callback)
        output = await client.complete(prompt)

        await log_callback("llm", f"← Received: {len(output)} chars", "requirements")
        return output
