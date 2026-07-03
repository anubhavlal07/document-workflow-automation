"""Purchase-order and PO-matched-invoice ORM models (Task 2)."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Numeric, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from anthrasync.core.persistence.db import Base, PkMixin, TimestampMixin
from anthrasync.core.persistence.repositories.base import Repository


class PurchaseOrder(Base, PkMixin, TimestampMixin):
    __tablename__ = "purchase_orders"

    po_number: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    vendor: Mapped[str] = mapped_column(String(320))
    currency: Mapped[str] = mapped_column(String(3), default="USD")
    subtotal: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    tax: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    total: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    approval_status: Mapped[str] = mapped_column(String(32), default="Approved")

    line_items: Mapped[list[POLineItem]] = relationship(
        back_populates="po", cascade="all, delete-orphan", lazy="selectin"
    )


class POLineItem(Base, PkMixin):
    __tablename__ = "po_line_items"

    po_id: Mapped[int] = mapped_column(ForeignKey("purchase_orders.id", ondelete="CASCADE"))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    quantity: Mapped[Decimal | None] = mapped_column(Numeric(14, 3), nullable=True)
    unit_price: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    amount: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)

    po: Mapped[PurchaseOrder] = relationship(back_populates="line_items")


class POInvoice(Base, PkMixin, TimestampMixin):
    __tablename__ = "po_invoices"

    email_id: Mapped[int | None] = mapped_column(
        ForeignKey("email_messages.id", ondelete="SET NULL"), nullable=True
    )

    # extracted
    vendor_name: Mapped[str | None] = mapped_column(String(320), nullable=True)
    vendor_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    purchase_order_number: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    invoice_number: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    invoice_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    currency: Mapped[str | None] = mapped_column(String(3), nullable=True)
    net_amount: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    tax_amount: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    gross_amount: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)

    # matching
    po_id: Mapped[int | None] = mapped_column(
        ForeignKey("purchase_orders.id", ondelete="SET NULL"), nullable=True
    )
    po_match: Mapped[str] = mapped_column(String(16), default="no_po")  # matched|partial|no_po
    discrepancy_summary: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    match_details: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    # AI + workflow
    confidence: Mapped[float | None] = mapped_column(Numeric(4, 3), nullable=True)
    extraction_warnings: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    validation_status: Mapped[str] = mapped_column(
        String(32), default="Procurement Review", index=True
    )
    reviewer_comments: Mapped[str | None] = mapped_column(Text, nullable=True)
    needs_review: Mapped[bool] = mapped_column(Boolean, default=False)
    dedupe_hash: Mapped[str | None] = mapped_column(String(64), unique=True, nullable=True)

    # provenance
    sender_email: Mapped[str | None] = mapped_column(String(320), nullable=True)
    email_subject: Mapped[str | None] = mapped_column(Text, nullable=True)
    received_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    pdf_storage_path: Mapped[str | None] = mapped_column(Text, nullable=True)

    line_items: Mapped[list[POInvoiceLineItem]] = relationship(
        back_populates="invoice", cascade="all, delete-orphan"
    )


class POInvoiceLineItem(Base, PkMixin):
    __tablename__ = "po_invoice_line_items"

    invoice_id: Mapped[int] = mapped_column(ForeignKey("po_invoices.id", ondelete="CASCADE"))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    quantity: Mapped[Decimal | None] = mapped_column(Numeric(14, 3), nullable=True)
    unit_price: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    amount: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)

    invoice: Mapped[POInvoice] = relationship(back_populates="line_items")


class PurchaseOrderRepo(Repository[PurchaseOrder]):
    model = PurchaseOrder


class POInvoiceRepo(Repository[POInvoice]):
    model = POInvoice
