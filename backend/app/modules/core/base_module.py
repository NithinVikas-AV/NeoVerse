"""
base_module.py — Abstract Base Module

WHY THIS FILE:
  All SSDLC modules (requirements, design, threat model, etc.) share the
  same interface: they receive project context + accumulated context,
  and return a string output.

  The base class:
  1. Enforces the interface via abstract methods
  2. Provides shared utilities (prompt loading, context formatting)
  3. Makes modules easy to test in isolation

  WHY ABSTRACT CLASS over plain functions:
  - Each module is stateful (has its own prompt template, tool references)
  - Subclassing makes it easy to add module-specific behavior
  - Type hints work correctly throughout the codebase

WHAT IT DOES:
  Defines the run() interface and shared helper methods all modules use.
"""

from abc import ABC, abstractmethod
from typing import Callable, Awaitable
from app.utils.prompt_loader import load_prompt


class BaseModule(ABC):
    """
    Abstract base for all SSDLC workflow modules.

    Every module must implement run() which is called by the execution engine.
    """

    @property
    @abstractmethod
    def module_id(self) -> str:
        """Unique identifier matching the registry key."""
        ...

    @abstractmethod
    async def run(
        self,
        project_context: dict,
        accumulated_context: dict,
        llm_provider: str | None,
        log_callback: Callable[[str, str], Awaitable[None]],
    ) -> str:
        """
        Execute this module and return its output.

        Args:
            project_context: Normalized project input (name, description, etc.)
            accumulated_context: Outputs from all previous modules
                                 {module_id: output_string, ...}
            llm_provider: Which LLM to use ("gemini", "groq", etc.)
            log_callback: Async function to emit log events to the UI

        Returns:
            Module output as a string (prose, JSON, or mixed)
        """
        ...

    def _format_project_context(self, ctx: dict) -> str:
        """Format project context dict into a readable string for prompt injection."""
        return (
            f"Project: {ctx.get('project_name', 'Unknown')}\n"
            f"Description: {ctx.get('description', '')}\n"
            f"Tech Stack: {ctx.get('tech_stack', 'Not specified')}\n"
            f"Security Requirements: {', '.join(ctx.get('security_requirements', []))}"
        )

    def _format_previous_outputs(self, accumulated: dict, modules: list[str] | None = None) -> str:
        """
        Format accumulated context from previous modules.

        Args:
            accumulated: {module_id: output} dict
            modules: Optional list of specific module outputs to include (default: all)
        """
        keys = modules or list(accumulated.keys())
        sections = []
        for key in keys:
            # Skip internal keys (e.g. _human_feedback_*)
            if key.startswith("_"):
                continue
            if key in accumulated:
                sections.append(f"=== {key.upper()} OUTPUT ===\n{accumulated[key]}")
        return "\n\n".join(sections)

    def _get_human_feedback(self, accumulated_context: dict) -> str:
        """
        Check if there is human reviewer feedback for this module from a
        previous rejection.  Returns a formatted instruction block that
        should be appended to the LLM prompt, or an empty string if none.
        """
        feedback = accumulated_context.get(f"_human_feedback_{self.module_id}", "")
        if not feedback:
            return ""
        return (
            "\n\n"
            "=== HUMAN REVIEWER FEEDBACK ===\n"
            "A human reviewer rejected the previous attempt of this module "
            "and provided the following feedback. You MUST address every "
            "point raised below in your new output:\n\n"
            f"{feedback}\n"
            "=== END FEEDBACK ===\n"
        )

    def _load_prompt(self, filename: str) -> str:
        """Load a prompt template from the prompts directory."""
        return load_prompt(filename)
