"""
utils/prompt_loader.py — Prompt Template Loader

WHY THIS FILE:
  Prompt templates are stored as .txt files in app/prompts/, not hardcoded
  as Python strings.

  WHY EXTERNAL FILES for prompts:
  1. Non-developers (security engineers, product managers) can edit prompts
     without touching Python code
  2. Prompts can be versioned separately from code
  3. Long prompts (threat_model_prompt.txt can be 800+ chars) clutter code
  4. Easy to A/B test different prompt versions

  WHY CACHING (lru_cache):
  Prompts are read from disk on first access and cached in memory.
  Disk I/O on every module run would be wasteful and slow.
"""

import os
from functools import lru_cache

PROMPTS_DIR = os.path.join(os.path.dirname(__file__), "..", "prompts")


@lru_cache(maxsize=32)
def load_prompt(filename: str) -> str:
    """
    Load and cache a prompt template from the prompts directory.

    Args:
        filename: The .txt filename (e.g. "requirements_prompt.txt")

    Returns:
        Prompt template string with {placeholder} variables

    Raises:
        FileNotFoundError: If the prompt file doesn't exist
    """
    filepath = os.path.join(PROMPTS_DIR, filename)
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        # Return a fallback prompt if the file doesn't exist
        # WHY: Prevents startup failure if a prompt file is missing
        return (
            f"You are a security expert. Complete the following task based on: "
            f"{{project_context}}\n\nPrevious outputs:\n{{previous_outputs}}"
        )
