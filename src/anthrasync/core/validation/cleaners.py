"""Value cleaners: money coercion, list dedupe, empty-row removal."""

from __future__ import annotations

from collections.abc import Iterable
from decimal import Decimal, InvalidOperation
from typing import Any


def to_decimal(value: Any) -> Decimal | None:
    """Coerce a money-ish value to :class:`Decimal`. Handles ``"1.234,56"``,
    ``"$1,234.56"``, ``"1 234.56"`` etc. Returns ``None`` if not parseable."""
    if value is None or value == "":
        return None
    if isinstance(value, Decimal):
        return value
    if isinstance(value, (int, float)):
        return Decimal(str(value))
    s = str(value).strip()
    for sym in ("$", "€", "£", "USD", "EUR", "GBP", "CHF", "\xa0"):
        s = s.replace(sym, "")
    s = s.replace(" ", "")
    # Decide decimal separator: if both '.' and ',' present, the last one wins.
    if "," in s and "." in s:
        if s.rfind(",") > s.rfind("."):
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", "")
    elif "," in s:
        # comma as decimal separator when it looks like "1234,56"
        looks_decimal = s.count(",") == 1 and len(s.split(",")[-1]) <= 2
        s = s.replace(",", ".") if looks_decimal else s.replace(",", "")
    try:
        return Decimal(s)
    except (InvalidOperation, ValueError):
        return None


def dedupe_preserve_order(items: Iterable[Any]) -> list[Any]:
    """Case-insensitive dedupe for strings; identity dedupe otherwise. Stable."""
    seen: set = set()
    out: list[Any] = []
    for item in items:
        key = item.strip().lower() if isinstance(item, str) else item
        if isinstance(item, str) and not item.strip():
            continue
        if key in seen:
            continue
        seen.add(key)
        out.append(item.strip() if isinstance(item, str) else item)
    return out


def drop_empty_line_items(
    items: Iterable[dict] | None, key_fields: tuple[str, ...] = ("description",)
) -> list[dict]:
    """Remove line items whose key fields are all empty/None."""
    if not items:
        return []
    out = []
    for it in items:
        if not isinstance(it, dict):
            continue
        if any(str(it.get(k) or "").strip() for k in key_fields):
            out.append(it)
    return out
