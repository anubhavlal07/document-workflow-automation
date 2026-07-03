"""Unit tests for shortlisting rules and the generic state machine."""

from __future__ import annotations

import pytest

from anthrasync.core.errors import TransitionError
from anthrasync.core.statemachine import StatusMachine
from anthrasync.workflows.invoice.status import INVOICE_STATUS
from anthrasync.workflows.resume import jd_match
from anthrasync.workflows.ticket.status import TICKET_STATUS


@pytest.mark.parametrize("score,status", [
    (95, "Shortlisted"), (80, "Shortlisted"),
    (79, "Manual Review"), (60, "Manual Review"),
    (59, "Rejected"), (10, "Rejected"),
])
def test_shortlist_decision(score, status):
    assert jd_match.decide(score) == status


def test_statemachine_valid_transition():
    assert INVOICE_STATUS.apply("Draft", "approve") == "Fully Approved"
    assert INVOICE_STATUS.apply("Draft", "reject") == "Rejected"


def test_statemachine_illegal_transition_raises():
    with pytest.raises(TransitionError):
        INVOICE_STATUS.apply("Fully Approved", "approve")


def test_ticket_full_lifecycle():
    s = "Open"
    for action, expected in [
        ("start", "In Progress"), ("wait", "Waiting for Customer"),
        ("start", "In Progress"), ("resolve", "Resolved"), ("close", "Closed"),
    ]:
        s = TICKET_STATUS.apply(s, action)
        assert s == expected
    assert TICKET_STATUS.is_terminal("Closed")


def test_actions_from_lists_available_actions():
    assert set(TICKET_STATUS.actions_from("Open")) == {"start"}
    assert set(TICKET_STATUS.actions_from("Resolved")) == {"close", "reopen"}


def test_custom_statemachine_statuses_collected():
    sm = StatusMachine(
        initial="A",
        transitions={("A", "go"): "B", ("B", "end"): "C"},
        terminal=frozenset({"C"}),
    )
    assert sm.statuses == {"A", "B", "C"}
    assert sm.can("A", "go") and not sm.can("A", "end")
