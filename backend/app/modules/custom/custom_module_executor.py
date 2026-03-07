"""
modules/custom/custom_module_executor.py

Executes a user-defined custom module. Takes a CustomModule DB record,
injects context into the user's prompt template, calls their chosen LLM,
and returns the output like any built-in module would.

This is what allows custom modules to slot into the pipeline identically
to built-in modules — the execution engine can't tell the difference.
"""

from app.modules.core.base_module import BaseModule
from app.llm.llm_router import get_llm_client
from app.utils.logger import get_logger

log = get_logger(__name__)


class CustomModuleExecutor(BaseModule):
    """
    Runtime executor for a user-defined custom module.
    Instantiated from a CustomModule DB record.
    """

    def __init__(self, module_record):
        """
        Args:
            module_record: A CustomModule ORM instance with:
                - slug: unique id
                - name: display name
                - prompt_template: the user's prompt with {placeholders}
                - llm_provider: default provider
                - use_full_context: whether to include all previous outputs
        """
        self._record = module_record

    @property
    def module_id(self) -> str:
        return self._record.slug

    async def run(self, project_context, accumulated_context, llm_provider, log_callback):
        provider = llm_provider or self._record.llm_provider or "gemini"
        await log_callback("llm", f"→ Custom module '{self._record.name}' → {provider}", self.module_id)

        # Build context strings
        project_str = self._format_project_context(project_context)

        if self._record.use_full_context:
            previous_str = self._format_previous_outputs(accumulated_context)
        else:
            # Only the immediately preceding module's output
            last_key = list(accumulated_context.keys())[-1] if accumulated_context else ""
            previous_str = accumulated_context.get(last_key, "No previous output.")

        # Inject into user's prompt template
        # Supports: {project_context}, {previous_outputs}, {custom_input}
        try:
            prompt = self._record.prompt_template.format(
                project_context=project_str,
                previous_outputs=previous_str,
                custom_input="",  # placeholder for future per-run custom input
            )
        except KeyError as e:
            # User used an unknown placeholder — warn but don't crash
            await log_callback("warn", f"⚠ Unknown placeholder in prompt: {e}", self.module_id)
            prompt = self._record.prompt_template

        prompt += self._get_human_feedback(accumulated_context)

        client = await get_llm_client(provider, module_id=self.module_id, log_callback=log_callback)
        output = await client.complete(prompt)

        await log_callback("llm", f"← Custom module received: {len(output)} chars", self.module_id)
        return output
