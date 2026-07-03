"""Format validators / normalizers: email, phone, currency, dates."""

from __future__ import annotations

import re
from datetime import date, datetime

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

_CURRENCY_ALIASES = {
    "$": "USD", "US$": "USD", "USD": "USD", "DOLLAR": "USD", "DOLLARS": "USD",
    "€": "EUR", "EUR": "EUR", "EURO": "EUR", "EUROS": "EUR",
    "£": "GBP", "GBP": "GBP", "POUND": "GBP",
    "CHF": "CHF", "FR": "CHF",
    "₹": "INR", "INR": "INR", "RS": "INR", "RS.": "INR",
}

_DATE_FORMATS = (
    "%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y", "%d.%m.%Y", "%d-%m-%Y",
    "%d %b %Y", "%d %B %Y", "%b %d, %Y", "%B %d, %Y", "%Y/%m/%d",
)


def is_valid_email(value: str | None) -> bool:
    return bool(value) and bool(_EMAIL_RE.match(value.strip()))


def normalize_phone(value: str | None) -> str | None:
    """Keep a leading ``+`` and digits only; return ``None`` if too short."""
    if not value:
        return None
    keep_plus = value.strip().startswith("+")
    digits = re.sub(r"\D", "", value)
    cleaned = ("+" + digits) if keep_plus else digits
    return cleaned if len(digits) >= 7 else None


def normalize_currency(value: str | None) -> str | None:
    if not value:
        return None
    key = value.strip().upper()
    return _CURRENCY_ALIASES.get(key, key[:3] if key.isalpha() else None)


def parse_date(value: str | None) -> date | None:
    """Parse many date formats to a :class:`date`. Returns ``None`` on failure."""
    if not value:
        return None
    s = str(value).strip()
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")).date()
    except ValueError:
        pass
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    return None
