"""Invoice lifecycle (Task 1 spec vocabulary)."""

from __future__ import annotations

from anthrasync.core.statemachine import StatusMachine

INVOICE_STATUS = StatusMachine(
    initial="Draft",
    transitions={
        ("Draft", "approve"): "Fully Approved",
        ("Draft", "reject"): "Rejected",
    },
    terminal=frozenset({"Fully Approved", "Rejected"}),
)
