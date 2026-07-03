"""PO-invoice validation lifecycle (Task 2).

Initial status is computed from the match result (see rules.py). Procurement can
approve/reject, or override a rejection.
"""

from __future__ import annotations

from anthrasync.core.statemachine import StatusMachine

PO_INVOICE_STATUS = StatusMachine(
    initial="Procurement Review",
    transitions={
        ("Procurement Review", "approve"): "Ready for Payment",
        ("Procurement Review", "reject"): "Rejected",
        ("Rejected", "override_approve"): "Ready for Payment",
        ("Ready for Payment", "reject"): "Rejected",
    },
    terminal=frozenset(),
)
