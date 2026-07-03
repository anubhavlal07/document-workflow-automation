"""Deterministic invoice ↔ purchase-order matching engine.

Pure functions over normalized dicts (money as ``Decimal``). The LLM extracts
data; THIS code compares it — so matching is exact, explainable, and unit-tested.
Numeric fields use a configurable relative tolerance (e.g. ±2%): within tolerance
is a match; just over is ``minor``; well over is ``major``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from decimal import Decimal

MINOR_MULTIPLE = 2  # variance up to MINOR_MULTIPLE * tolerance is "minor", beyond is "major"


@dataclass
class Discrepancy:
    field: str
    type: str
    severity: str  # "minor" | "major"
    expected: str | None
    actual: str | None
    detail: str

    def as_dict(self) -> dict:
        return {
            "field": self.field, "type": self.type, "severity": self.severity,
            "expected": self.expected, "actual": self.actual, "detail": self.detail,
        }


@dataclass
class FieldMatch:
    field: str
    matched: bool
    expected: str | None = None
    actual: str | None = None

    def as_dict(self) -> dict:
        return {"field": self.field, "matched": self.matched,
                "expected": self.expected, "actual": self.actual}


@dataclass
class MatchResult:
    matched: bool
    po_number: str | None
    field_matches: list[FieldMatch] = field(default_factory=list)
    discrepancies: list[Discrepancy] = field(default_factory=list)
    summary: str = ""

    @property
    def has_major(self) -> bool:
        return any(d.severity == "major" for d in self.discrepancies)

    @property
    def has_minor(self) -> bool:
        return any(d.severity == "minor" for d in self.discrepancies)

    def as_dict(self) -> dict:
        return {
            "matched": self.matched,
            "po_number": self.po_number,
            "field_matches": [f.as_dict() for f in self.field_matches],
            "discrepancies": [d.as_dict() for d in self.discrepancies],
            "summary": self.summary,
        }


def _norm(s: str | None) -> str:
    return re.sub(r"\s+", " ", (s or "").strip().lower())


def _dec(v) -> Decimal | None:
    if v is None:
        return None
    return v if isinstance(v, Decimal) else Decimal(str(v))


def _severity(rel_variance: float, tol: float) -> str | None:
    """None if within tolerance, else 'minor'/'major'."""
    if rel_variance <= tol:
        return None
    return "minor" if rel_variance <= MINOR_MULTIPLE * tol else "major"


def _rel_variance(actual: Decimal, expected: Decimal) -> float:
    if expected == 0:
        return 0.0 if actual == 0 else 1.0
    return abs(float((actual - expected) / expected))


def _vendor_matches(a: str, b: str) -> bool:
    na, nb = _norm(a), _norm(b)
    if not na or not nb:
        return False
    return na == nb or na in nb or nb in na


def compare(invoice: dict, po: dict | None, tolerance_pct: float) -> MatchResult:
    """Compare an extracted invoice against its purchase order."""
    tol = tolerance_pct / 100.0

    if po is None:
        return MatchResult(
            matched=False,
            po_number=invoice.get("po_number"),
            discrepancies=[
                Discrepancy(
                    "purchase_order", "missing_po", "major",
                    expected=invoice.get("po_number"), actual=None,
                    detail="No matching purchase order was found for this invoice.",
                )
            ],
            summary="Missing purchase order — cannot validate invoice.",
        )

    discrepancies: list[Discrepancy] = []
    fields: list[FieldMatch] = []

    # -- vendor --
    v_ok = _vendor_matches(invoice.get("vendor", ""), po.get("vendor", ""))
    fields.append(FieldMatch("vendor", v_ok, po.get("vendor"), invoice.get("vendor")))
    if not v_ok:
        discrepancies.append(Discrepancy(
            "vendor", "vendor_mismatch", "major",
            po.get("vendor"), invoice.get("vendor"),
            "Invoice vendor does not match the purchase-order vendor.",
        ))

    # -- PO number --
    po_ok = _norm(invoice.get("po_number")) == _norm(po.get("po_number"))
    fields.append(FieldMatch("po_number", po_ok, po.get("po_number"), invoice.get("po_number")))

    # -- currency --
    c_ok = _norm(invoice.get("currency")) == _norm(po.get("currency"))
    fields.append(FieldMatch("currency", c_ok, po.get("currency"), invoice.get("currency")))
    if not c_ok:
        discrepancies.append(Discrepancy(
            "currency", "currency_mismatch", "major",
            po.get("currency"), invoice.get("currency"),
            "Invoice currency differs from the purchase order.",
        ))

    # -- line items --
    _match_line_items(invoice.get("line_items", []), po.get("line_items", []), tol, discrepancies)
    fields.append(FieldMatch(
        "line_items",
        not any(d.field == "line_items" for d in discrepancies),
    ))

    # -- amounts --
    _match_amounts(invoice, po, tol, discrepancies, fields)

    matched = not discrepancies
    return MatchResult(
        matched=matched,
        po_number=po.get("po_number"),
        field_matches=fields,
        discrepancies=discrepancies,
        summary=_summarize(matched, discrepancies),
    )


def _match_line_items(inv_items, po_items, tol, discrepancies) -> None:
    po_by_desc = {_norm(i.get("description")): i for i in po_items}
    seen: set[str] = set()

    for inv in inv_items:
        key = _norm(inv.get("description"))
        po = po_by_desc.get(key)
        if po is None:
            discrepancies.append(Discrepancy(
                "line_items", "additional_line_item", "major",
                None, inv.get("description"),
                f"Invoice line '{inv.get('description')}' is not on the purchase order.",
            ))
            continue
        seen.add(key)
        _compare_line(inv, po, tol, discrepancies)

    for po in po_items:
        if _norm(po.get("description")) not in seen:
            discrepancies.append(Discrepancy(
                "line_items", "missing_line_item", "major",
                po.get("description"), None,
                f"Purchase-order line '{po.get('description')}' is missing from the invoice.",
            ))


def _compare_line(inv, po, tol, discrepancies) -> None:
    desc = po.get("description")
    for attr, dtype in (("quantity", "quantity_mismatch"), ("unit_price", "unit_price_mismatch")):
        a, e = _dec(inv.get(attr)), _dec(po.get(attr))
        if a is None or e is None:
            continue
        sev = _severity(_rel_variance(a, e), tol)
        if sev:
            discrepancies.append(Discrepancy(
                "line_items", dtype, sev, str(e), str(a),
                f"Line '{desc}': {attr.replace('_', ' ')} {a} vs PO {e}.",
            ))


def _match_amounts(invoice, po, tol, discrepancies, fields) -> None:
    inv_net = _dec(invoice.get("net_amount"))
    inv_tax = _dec(invoice.get("tax_amount"))
    inv_gross = _dec(invoice.get("gross_amount"))
    po_subtotal = _dec(po.get("subtotal"))
    po_total = _dec(po.get("total"))

    if inv_net is not None and po_subtotal is not None:
        sev = _severity(_rel_variance(inv_net, po_subtotal), tol)
        fields.append(FieldMatch("net_amount", sev is None, str(po_subtotal), str(inv_net)))
        if sev:
            discrepancies.append(Discrepancy(
                "net_amount", "net_mismatch", sev, str(po_subtotal), str(inv_net),
                f"Invoice net {inv_net} vs PO subtotal {po_subtotal}.",
            ))

    # invoice tax internal consistency (net + tax == gross)
    if inv_net is not None and inv_tax is not None and inv_gross is not None:
        expected_gross = inv_net + inv_tax
        sev = _severity(_rel_variance(inv_gross, expected_gross), tol)
        if sev:
            discrepancies.append(Discrepancy(
                "tax_amount", "tax_calculation_error", "minor",
                str(expected_gross), str(inv_gross),
                f"net {inv_net} + tax {inv_tax} = {expected_gross}, but gross is {inv_gross}.",
            ))

    if inv_gross is not None and po_total is not None:
        sev = _severity(_rel_variance(inv_gross, po_total), tol)
        fields.append(FieldMatch("total_amount", sev is None, str(po_total), str(inv_gross)))
        if inv_gross > po_total * Decimal(str(1 + tol)):
            discrepancies.append(Discrepancy(
                "total_amount", "total_exceeds_po", "major", str(po_total), str(inv_gross),
                f"Invoice total {inv_gross} exceeds PO value {po_total}.",
            ))
        elif sev:
            discrepancies.append(Discrepancy(
                "total_amount", "total_mismatch", sev, str(po_total), str(inv_gross),
                f"Invoice total {inv_gross} vs PO total {po_total}.",
            ))


def _summarize(matched: bool, discrepancies: list[Discrepancy]) -> str:
    if matched:
        return "Invoice fully matches the purchase order."
    majors = sum(1 for d in discrepancies if d.severity == "major")
    minors = sum(1 for d in discrepancies if d.severity == "minor")
    parts = []
    if majors:
        parts.append(f"{majors} major")
    if minors:
        parts.append(f"{minors} minor")
    lead = " and ".join(parts) + " discrepancy(ies): "
    return lead + "; ".join(d.detail for d in discrepancies)
