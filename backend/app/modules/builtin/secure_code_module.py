"""
secure_code_module.py — Secure Code Generation Module

WHY THIS MODULE:
  LLMs can generate code quickly, but the default output often has
  security issues: hardcoded credentials, missing input validation,
  generic error messages that leak info, insecure session handling.

  This module generates code with the THREAT MODEL as context.
  That means the prompt explicitly says: "This system has these 14 threats.
  Generate code that mitigates them."

  The result is code with:
  - Input validation against the specific attack vectors identified
  - Parameterized queries (not string concatenation)
  - JWT/session handling using battle-tested libraries
  - Proper error handling that doesn't expose internals
  - Audit logging at the boundaries identified in the design

  WHY GROQ (not Gemini) for this module:
  - Speed: Groq is ~10x faster for code generation
  - LLaMA-3 8B handles code very well
  - A developer waiting for code output notices 10s vs 0.5s latency

WHAT IT DOES:
  Uses requirements + threat model as context to generate implementation code.
"""

from app.modules.core.base_module import BaseModule
from app.llm.llm_router import get_llm_client


class SecureCodeModule(BaseModule):

    @property
    def module_id(self) -> str:
        return "secure_code"

    async def run(self, project_context, accumulated_context, llm_provider, log_callback):
        await log_callback("llm", f"→ Sending to {llm_provider or 'groq'}: secure code generation", "secure_code")

        prompt_template = self._load_prompt("secure_code_prompt.txt")
        project_str = self._format_project_context(project_context)
        previous = self._format_previous_outputs(
            accumulated_context,
            ["requirements", "design", "threat_model"],
        )

        prompt = prompt_template.format(
            project_context=project_str,
            previous_outputs=previous,
        )
        prompt += self._get_human_feedback(accumulated_context)

        # Default to Groq for speed on code generation
        effective_provider = llm_provider or "groq"
        client = await get_llm_client(effective_provider, module_id=self.module_id, log_callback=log_callback)
        output = await client.complete(prompt)

        await log_callback("llm", f"← Received: {len(output)} chars (code generated)", "secure_code")
        return output
