"""Unit tests for shared cleaning/validation helpers."""

from __future__ import annotations

from decimal import Decimal

import pytest

from anthrasync.core.validation import (
    dedupe_preserve_order,
    drop_empty_line_items,
    is_valid_email,
    normalize_currency,
    normalize_phone,
    parse_date,
    to_decimal,
)


@pytest.mark.parametrize("raw,expected", [
    ("1,234.56", Decimal("1234.56")),
    ("1.234,56", Decimal("1234.56")),   # European format
    ("$1,000.00", Decimal("1000.00")),
    ("EUR 1190.00", Decimal("1190.00")),
    ("1234,5", Decimal("1234.5")),
    (1000, Decimal("1000")),
    (12.5, Decimal("12.5")),
    ("", None),
    (None, None),
    ("not a number", None),
])
def test_to_decimal(raw, expected):
    assert to_decimal(raw) == expected


def test_dedupe_preserve_order_case_insensitive():
    result = dedupe_preserve_order(["Python", "python", "FastAPI", " python "])
    assert result == ["Python", "FastAPI"]


def test_dedupe_drops_blanks():
    assert dedupe_preserve_order(["a", "", "  ", "b"]) == ["a", "b"]


def test_drop_empty_line_items():
    items = [{"description": "Item"}, {"description": ""}, {"description": None}]
    assert drop_empty_line_items(items) == [{"description": "Item"}]


@pytest.mark.parametrize("email,ok", [
    ("a@b.com", True), ("first.last@sub.domain.io", True),
    ("bad", False), ("a@b", False), ("", False), (None, False),
])
def test_is_valid_email(email, ok):
    assert is_valid_email(email) is ok


@pytest.mark.parametrize("raw,expected", [
    ("USD", "USD"), ("$", "USD"), ("eur", "EUR"), ("€", "EUR"),
    ("British Pounds", None), ("", None), (None, None),
])
def test_normalize_currency(raw, expected):
    assert normalize_currency(raw) == expected


def test_normalize_phone_keeps_plus():
    assert normalize_phone("+1 (415) 555-0132") == "+14155550132"
    assert normalize_phone("415.555.0132") == "4155550132"
    assert normalize_phone("123") is None  # too short


@pytest.mark.parametrize("raw,iso", [
    ("2024-06-03", "2024-06-03"),
    ("03/06/2024", "2024-06-03"),
    ("3 July 2024", "2024-07-03"),
    ("2024-07-03T00:00:00Z", "2024-07-03"),
])
def test_parse_date(raw, iso):
    assert parse_date(raw).isoformat() == iso


def test_parse_date_invalid():
    assert parse_date("nonsense") is None
