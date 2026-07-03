"""Business rules mapping a match result to a validation outcome.

  no discrepancies      -> Ready for Payment
  only minor            -> Procurement Review
  any major (or no PO)  -> Rejected

These thresholds are intentionally simple and documented; adjust here to change
policy without touching the matching engine.
"""

from __future__ import annotations

from anthrasync.workflows.po_match.match_engine import MatchResult

READY = "Ready for Payment"
REVIEW = "Procurement Review"
REJECTED = "Rejected"


def decide(result: MatchResult) -> str:
    if result.matched:
        return READY
    if result.has_major:
        return REJECTED
    return REVIEW
