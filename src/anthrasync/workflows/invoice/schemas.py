"""LLM extraction contract for invoices (the JSON Gemini must return)."""

from __future__ import annotations

from pydantic import BaseModel, Field


class LineItem(BaseModel):
    description: str = ""
    quantity: float | None = None
    unit_price: float | None = None
    amount: float | None = None


class InvoiceExtraction(BaseModel):
    """Structured invoice data. All monetary fields are numbers; dates are ISO
    strings when possible (further normalized downstream)."""

    vendor: str | None = None
    vendor_uid: str | None = Field(default=None, description="Vendor tax/registration id")
    vendor_iban: str | None = None
    invoice_number: str | None = None
    invoice_date: str | None = None
    due_date: str | None = None
    net_amount: float | None = None
    vat_amount: float | None = None
    vat_percent: float | None = None
    gross_amount: float | None = None
    currency: str | None = None
    cost_center: str | None = None
    line_items: list[LineItem] = Field(default_factory=list)
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    anomalies: list[str] = Field(default_factory=list)
