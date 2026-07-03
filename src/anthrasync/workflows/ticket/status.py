"""Support-ticket lifecycle (Task 4)."""

from __future__ import annotations

from anthrasync.core.statemachine import StatusMachine

TICKET_STATUS = StatusMachine(
    initial="Open",
    transitions={
        ("Open", "start"): "In Progress",
        ("In Progress", "wait"): "Waiting for Customer",
        ("Waiting for Customer", "start"): "In Progress",
        ("In Progress", "resolve"): "Resolved",
        ("Waiting for Customer", "resolve"): "Resolved",
        ("Resolved", "close"): "Closed",
        ("Resolved", "reopen"): "In Progress",
        ("Closed", "reopen"): "In Progress",
    },
    terminal=frozenset({"Closed"}),
)
