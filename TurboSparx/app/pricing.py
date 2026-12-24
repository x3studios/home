"""Model pricing table and per-call cost/credit estimates."""

DEFAULT_PRICING_PER_1M = {"input": 0.25, "output": 1.00}

# USD per 1M tokens. Update here when providers change their published rates.
MODEL_PRICING_PER_1M = {
    "gemini-2.5-flash-lite": {"input": 0.10, "output": 0.40},
    "gemini-3.6-flash": {"input": 0.75, "output": 3.75},
    "gemini-3.8-flash": {"input": 0.75, "output": 3.75},
    "gemini-4-argon": {"input": 2.00, "output": 10.00},
}


def compute_call_cost_and_credits(model_name, prompt_tokens, output_tokens):
    """Return (cost_usd, credits) for one provider call.

    Credits are a simple token proxy: 1 credit = 1,000 tokens reported by the provider.
    Unknown models fall back to :data:`DEFAULT_PRICING_PER_1M`.
    """
    rates = MODEL_PRICING_PER_1M.get(model_name, DEFAULT_PRICING_PER_1M)
    cost_usd = (prompt_tokens * rates["input"] + output_tokens * rates["output"]) / 1_000_000.0
    credits = (prompt_tokens + output_tokens) / 1000.0
    return round(cost_usd, 6), round(credits, 3)
