"""Candidate lifecycle (Task 3).

Initial status is computed by the shortlisting rule (see jd_match.decide). Shortlisted
candidates are auto-scheduled for an interview; recruiters can override any decision.
"""

from __future__ import annotations

from anthrasync.core.statemachine import StatusMachine

CANDIDATE_STATUS = StatusMachine(
    initial="New",
    transitions={
        ("New", "shortlist"): "Shortlisted",
        ("New", "hold"): "Manual Review",
        ("New", "reject"): "Rejected",
        ("Manual Review", "shortlist"): "Shortlisted",
        ("Manual Review", "reject"): "Rejected",
        ("Shortlisted", "schedule"): "Interview Scheduled",
        ("Shortlisted", "reject"): "Rejected",
        ("Interview Scheduled", "reject"): "Rejected",
        ("Rejected", "shortlist"): "Shortlisted",
    },
    terminal=frozenset(),
)
