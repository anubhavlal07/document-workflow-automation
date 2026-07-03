"""Seed purchase orders for the Task 2 demo (idempotent)."""

from __future__ import annotations

from decimal import Decimal

from sqlalchemy import select

from anthrasync.core.logging import get_logger
from anthrasync.workflows.po_match.models import POLineItem, PurchaseOrder

log = get_logger(__name__)

# (po_number, vendor, currency, [(desc, qty, unit_price)], tax_rate)
_PURCHASE_ORDERS = [
    ("PO-1001", "Northwind Traders", "USD",
     [("Ergonomic office chair", 10, "150.00"), ("Standing desk", 5, "300.00")], "0.08"),
    ("PO-1002", "Northwind Traders", "USD",
     [("Laptop stand", 50, "25.00"), ("USB-C dock", 20, "85.00")], "0.08"),
    ("PO-1003", "Northwind Traders", "USD",
     [("Wireless mouse", 100, "10.00"), ("Mechanical keyboard", 50, "20.00")], "0.08"),
]


async def seed_data(session) -> None:
    for po_number, vendor, currency, lines, tax_rate in _PURCHASE_ORDERS:
        exists = await session.scalar(
            select(PurchaseOrder.id).where(PurchaseOrder.po_number == po_number)
        )
        if exists:
            continue
        subtotal = sum(Decimal(str(qty)) * Decimal(price) for _, qty, price in lines)
        tax = (subtotal * Decimal(tax_rate)).quantize(Decimal("0.01"))
        po = PurchaseOrder(
            po_number=po_number, vendor=vendor, currency=currency,
            subtotal=subtotal, tax=tax, total=subtotal + tax, approval_status="Approved",
        )
        for desc, qty, price in lines:
            po.line_items.append(POLineItem(
                description=desc, quantity=Decimal(str(qty)),
                unit_price=Decimal(price), amount=Decimal(str(qty)) * Decimal(price),
            ))
        session.add(po)
        log.info("seed.po", po_number=po_number)
