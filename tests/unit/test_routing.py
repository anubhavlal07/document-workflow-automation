"""Unit tests for ticket routing + priority escalation (Task 4)."""

from __future__ import annotations

import pytest

from anthrasync.workflows.ticket import routing


@pytest.mark.parametrize("category,team", [
    ("Billing", "Finance"),
    ("Refund Request", "Finance"),
    ("Bug Report", "Technical Support"),
    ("Account Access", "Technical Support"),
    ("Sales Inquiry", "Sales"),
    ("Feature Request", "Product Team"),
    ("General Inquiry", "Customer Success"),
    ("Something Unknown", "Customer Success"),
])
def test_team_for(category, team):
    assert routing.team_for(category) == team


def test_escalate_to_critical_on_keyword():
    p, reason = routing.escalate_priority("Medium", "", "I've been charged twice!", "Negative")
    assert p == "Critical"
    assert "critical" in reason.lower() or "urgent" in reason.lower()


def test_negation_does_not_falsely_escalate():
    # "Not urgent at all" must NOT trigger the 'urgent' rule
    p, _ = routing.escalate_priority(
        "Low", "cosmetic", "Not urgent at all, just a suggestion", "Positive"
    )
    assert p == "Low"


def test_negative_sentiment_bumps_to_high():
    p, _ = routing.escalate_priority("Low", "", "the report looks wrong", "Negative")
    assert p in ("High", "Critical")


def test_ai_priority_wins_when_higher():
    p, _ = routing.escalate_priority("Critical", "AI said critical", "just a question", "Neutral")
    assert p == "Critical"


@pytest.mark.parametrize("priority", ["Critical", "High", "Medium", "Low"])
def test_response_time_defined(priority):
    assert routing.response_time_for(priority)
