"""Optional Claude-powered advice. Falls back to rule-based tips if no key or on any error."""
import json
from .config import settings

SYSTEM = (
    "You are Finn, a friendly personal finance coach for a young person in India. "
    "Amounts are in Indian rupees. Given one month of spending data, reply in under 120 words: "
    "one sentence on how the month looks, then 2 or 3 specific, practical suggestions. "
    "Plain text, no markdown, no disclaimers."
)


def get_advice(summary: dict) -> tuple[str, str]:
    local = "\n".join("• " + i["text"] for i in summary["insights"])
    if not settings.anthropic_api_key or not summary["transactions"]:
        return local, "local"
    try:
        import anthropic

        client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
        payload = {
            "income": summary["income"],
            "spent": summary["spent"],
            "by_category": summary["by_category"],
            "budgets": summary["budgets"],
            "recent": [{k: t[k] for k in ("date", "description", "amount", "category")}
                       for t in summary["transactions"][:40] if t["type"] == "out"],
        }
        msg = client.messages.create(
            model=settings.anthropic_model,
            max_tokens=400,
            system=SYSTEM,
            messages=[{"role": "user", "content": json.dumps(payload)}],
        )
        text = "".join(b.text for b in msg.content if b.type == "text").strip()
        return (text or local), ("claude" if text else "local")
    except Exception:
        return local, "local"
