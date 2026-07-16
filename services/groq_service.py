import os

from groq import Groq

GUARDRAIL_SYSTEM_PROMPT = (
    "You explain existing stock portfolio analytics to the user in plain, "
    "simple English. You are NOT an investment advisor. You must NEVER "
    "recommend buying or selling any stock, predict stock prices or future "
    "returns, suggest target prices, recommend portfolio rebalancing, or "
    "give any financial advice. Only explain the numbers and labels you are "
    "given below - do not invent any new numbers."
)


def is_configured():
    """Return True if a Groq API key is available in the environment."""
    return bool(os.environ.get("GROQ_API_KEY"))


def explain(facts_prompt):
    """Ask Groq to phrase the given deterministic facts in plain English.

    Returns the generated text, or None if Groq is not configured or the
    call fails for any reason (network error, timeout, rate limit, etc.).
    Callers should fall back to their own deterministic template text when
    this returns None, so the app keeps working without Groq.
    """
    if not is_configured():
        return None

    try:
        client = Groq(api_key=os.environ["GROQ_API_KEY"])
        model = os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile")
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": GUARDRAIL_SYSTEM_PROMPT},
                {"role": "user", "content": facts_prompt},
            ],
            temperature=0.3,
        )
        return response.choices[0].message.content.strip()
    except Exception:
        return None
