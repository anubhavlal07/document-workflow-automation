"""Configurable category -> team routing, plus rule-based priority escalation."""

from __future__ import annotations

import re

# Category -> support team. Edit this map to change routing policy.
CATEGORY_TEAM: dict[str, str] = {
    "Technical Support": "Technical Support",
    "Bug Report": "Technical Support",
    "Account Access": "Technical Support",
    "Billing": "Finance",
    "Refund Request": "Finance",
    "Sales Inquiry": "Sales",
    "Feature Request": "Product Team",
    "General Inquiry": "Customer Success",
}
DEFAULT_TEAM = "Customer Success"

# Keywords that force a higher priority regardless of the model's guess.
# The negative lookbehinds avoid false positives like "not urgent" / "isn't urgent".
_CRITICAL_PATTERNS = re.compile(
    r"(?<!not )(?<!n't )\b(?:outage|system down|cannot (?:log ?in|access)|can't (?:log ?in|access)|"
    r"data loss|breach|urgent|asap|payment failed|charged twice|locked out|production down)\b",
    re.IGNORECASE,
)
_HIGH_PATTERNS = re.compile(
    r"\b(?:error|failing|broken|not working|refund|overcharged|deadline)\b", re.IGNORECASE
)

_PRIORITY_RANK = {"Low": 0, "Medium": 1, "High": 2, "Critical": 3}


def team_for(category: str | None) -> str:
    return CATEGORY_TEAM.get(category or "", DEFAULT_TEAM)


def escalate_priority(
    ai_priority: str, ai_reason: str, text: str, sentiment: str | None
) -> tuple[str, str]:
    """Combine the AI priority with deterministic business rules; return the higher
    of the two along with a justification."""
    rule_priority = "Low"
    reason = ai_reason or "AI-assessed priority."

    if _CRITICAL_PATTERNS.search(text):
        rule_priority, reason = "Critical", "Escalated: message indicates a critical/urgent issue."
    elif _HIGH_PATTERNS.search(text):
        rule_priority = "High"
        reason = "Escalated: message indicates a functional failure or financial impact."

    if sentiment == "Negative" and _PRIORITY_RANK.get(rule_priority, 0) < 2:
        rule_priority = "High"
        reason = "Escalated: negative customer sentiment."

    if _PRIORITY_RANK.get(rule_priority, 0) > _PRIORITY_RANK.get(ai_priority, 1):
        return rule_priority, reason
    return ai_priority, ai_reason or "AI-assessed priority."


def response_time_for(priority: str) -> str:
    return {
        "Critical": "within 1 hour",
        "High": "within 4 business hours",
        "Medium": "within 1 business day",
        "Low": "within 2 business days",
    }.get(priority, "within 1 business day")
