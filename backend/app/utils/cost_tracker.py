"""
utils/cost_tracker.py — LLM API Cost Estimation

WHY THIS FILE:
  Multi-step AI workflows can burn significant API budget.
  Without tracking, teams have no visibility into per-run costs,
  making it impossible to budget or optimize.

  This utility calculates estimated costs based on provider pricing.
  WHY ESTIMATES: Actual costs are on provider invoices; we approximate
  per-run for real-time visibility.

USAGE:
  from app.utils.cost_tracker import estimate_cost
  cost = estimate_cost("gemini", input_tokens=847, output_tokens=1203)
"""

# Approximate pricing per 1M tokens (as of mid-2024 — check provider pages for current)
PROVIDER_PRICING = {
    "gemini": {
        "input_per_1m": 0.075,   # Gemini 1.5 Flash
        "output_per_1m": 0.30,
    },
    "groq": {
        "input_per_1m": 0.05,    # LLaMA-3 8B on Groq
        "output_per_1m": 0.08,
    },
    "ollama": {
        "input_per_1m": 0.0,     # Local — free
        "output_per_1m": 0.0,
    },
}


def estimate_cost(
    provider: str,
    input_tokens: int,
    output_tokens: int,
) -> float:
    """
    Estimate the USD cost for an LLM API call.

    Args:
        provider: "gemini" | "groq" | "ollama"
        input_tokens: Number of input tokens
        output_tokens: Number of output tokens

    Returns:
        Estimated cost in USD (float, can be 0.0 for local models)
    """
    pricing = PROVIDER_PRICING.get(provider, PROVIDER_PRICING["gemini"])
    input_cost = (input_tokens / 1_000_000) * pricing["input_per_1m"]
    output_cost = (output_tokens / 1_000_000) * pricing["output_per_1m"]
    return round(input_cost + output_cost, 6)


def format_cost(cost_usd: float) -> str:
    """Format cost for display: '$0.023' or '<$0.001' for tiny amounts."""
    if cost_usd < 0.001:
        return "<$0.001"
    return f"${cost_usd:.3f}"
