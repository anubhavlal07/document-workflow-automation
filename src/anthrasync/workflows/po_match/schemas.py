"""LLM extraction contract for PO-matching invoices (Task 2)."""

from __future__ import annotations

from pydantic import BaseModel, Field


class LineItem(BaseModel):
    description: str = ""
    quantity: float | None = None
    unit_price: float | None = None
    amount: float | None = None


class PoInvoiceExtraction(BaseModel):
    vendor_name: str | None = None
    vendor_id: str | None = None
    purchase_order_number: str | None = None
    invoice_number: str | None = None
    invoice_date: str | None = None
    due_date: str | None = None
    currency: str | None = None
    net_amount: float | None = None
    tax_amount: float | None = None
    gross_amount: float | None = None
    line_items: list[LineItem] = Field(default_factory=list)
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    extraction_warnings: list[str] = Field(default_factory=list)
