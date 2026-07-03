"""Unit tests for the deterministic PO match engine (Task 2)."""

from __future__ import annotations

from decimal import Decimal

import pytest

from anthrasync.workflows.po_match import match_engine, rules

TOL = 2.0


def po(**over):
    base = {
        "vendor": "Northwind Traders",
        "po_number": "PO-1001",
        "currency": "USD",
        "subtotal": Decimal("3000.00"),
        "tax": Decimal("240.00"),
        "total": Decimal("3240.00"),
        "line_items": [
            {"description": "Ergonomic office chair", "quantity": Decimal("10"),
             "unit_price": Decimal("150.00"), "amount": Decimal("1500.00")},
            {"description": "Standing desk", "quantity": Decimal("5"),
             "unit_price": Decimal("300.00"), "amount": Decimal("1500.00")},
        ],
    }
    base.update(over)
    return base


def invoice(**over):
    base = {
        "vendor": "Northwind Traders",
        "po_number": "PO-1001",
        "currency": "USD",
        "net_amount": Decimal("3000.00"),
        "tax_amount": Decimal("240.00"),
        "gross_amount": Decimal("3240.00"),
        "line_items": [
            {"description": "Ergonomic office chair", "quantity": Decimal("10"),
             "unit_price": Decimal("150.00"), "amount": Decimal("1500.00")},
            {"description": "Standing desk", "quantity": Decimal("5"),
             "unit_price": Decimal("300.00"), "amount": Decimal("1500.00")},
        ],
    }
    base.update(over)
    return base


def test_exact_match_is_ready_for_payment():
    result = match_engine.compare(invoice(), po(), TOL)
    assert result.matched is True
    assert result.discrepancies == []
    assert rules.decide(result) == rules.READY


def test_missing_po_is_major_and_rejected():
    result = match_engine.compare(invoice(), None, TOL)
    assert result.matched is False
    assert any(d.type == "missing_po" and d.severity == "major" for d in result.discrepancies)
    assert rules.decide(result) == rules.REJECTED


def test_vendor_mismatch_is_major():
    result = match_engine.compare(invoice(vendor="Acme Corp"), po(), TOL)
    assert any(d.type == "vendor_mismatch" and d.severity == "major" for d in result.discrepancies)
    assert rules.decide(result) == rules.REJECTED


def test_vendor_substring_still_matches():
    # "Northwind" is a substring of the PO vendor -> treated as a match
    result = match_engine.compare(invoice(vendor="Northwind"), po(), TOL)
    assert not any(d.type == "vendor_mismatch" for d in result.discrepancies)


def test_currency_mismatch_is_major():
    result = match_engine.compare(invoice(currency="EUR"), po(), TOL)
    assert any(d.type == "currency_mismatch" and d.severity == "major"
               for d in result.discrepancies)


def test_quantity_mismatch_beyond_tolerance_is_major():
    inv = invoice()
    inv["line_items"][0]["quantity"] = Decimal("12")  # 20% over
    result = match_engine.compare(inv, po(), TOL)
    assert any(d.type == "quantity_mismatch" and d.severity == "major"
               for d in result.discrepancies)


def test_unit_price_just_over_tolerance_is_minor():
    inv = invoice()
    inv["line_items"][0]["unit_price"] = Decimal("154.50")  # 3% over (tol 2%, minor < 4%)
    # keep totals within tolerance so only the line price is flagged
    result = match_engine.compare(inv, po(), TOL)
    price = [d for d in result.discrepancies if d.type == "unit_price_mismatch"]
    assert price and price[0].severity == "minor"


def test_within_tolerance_is_not_flagged():
    inv = invoice()
    inv["line_items"][0]["unit_price"] = Decimal("151.00")  # ~0.67% -> within tol
    result = match_engine.compare(inv, po(), TOL)
    assert not any(d.type == "unit_price_mismatch" for d in result.discrepancies)


def test_additional_line_item_is_major():
    inv = invoice()
    inv["line_items"].append(
        {"description": "Extra monitor", "quantity": Decimal("2"),
         "unit_price": Decimal("200.00"), "amount": Decimal("400.00")}
    )
    result = match_engine.compare(inv, po(), TOL)
    assert any(d.type == "additional_line_item" for d in result.discrepancies)


def test_missing_line_item_is_major():
    inv = invoice()
    inv["line_items"] = inv["line_items"][:1]  # drop the desk
    result = match_engine.compare(inv, po(), TOL)
    assert any(d.type == "missing_line_item" for d in result.discrepancies)


def test_invoice_total_exceeds_po_is_major():
    result = match_engine.compare(
        invoice(gross_amount=Decimal("4000.00")), po(), TOL
    )
    assert any(d.type == "total_exceeds_po" and d.severity == "major"
               for d in result.discrepancies)
    assert rules.decide(result) == rules.REJECTED


def test_minor_only_routes_to_review():
    # a single minor quantity shortfall, totals within tolerance
    inv = invoice(
        net_amount=Decimal("2955.00"), gross_amount=Decimal("3191.40"),
        tax_amount=Decimal("236.40"),
    )
    inv["line_items"][0]["quantity"] = Decimal("9.7")  # 3% under -> minor
    inv["line_items"][0]["amount"] = Decimal("1455.00")
    result = match_engine.compare(inv, po(), TOL)
    assert result.has_minor and not result.has_major
    assert rules.decide(result) == rules.REVIEW


@pytest.mark.parametrize("tax_amount,expect_flag", [
    (Decimal("240.00"), False),   # net+tax == gross (consistent)
    (Decimal("400.00"), True),    # net+tax (3400) != gross (3240): ~4.7% > tolerance
])
def test_tax_calculation_consistency(tax_amount, expect_flag):
    inv = invoice(tax_amount=tax_amount)  # gross stays 3240
    result = match_engine.compare(inv, po(), TOL)
    flagged = any(d.type == "tax_calculation_error" for d in result.discrepancies)
    assert flagged is expect_flag
