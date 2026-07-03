"""Invoice ORM models (Task 1)."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Numeric, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from anthrasync.core.persistence.db import Base, PkMixin, TimestampMixin
from anthrasync.core.persistence.repositories.base import Repository


class Invoice(Base, PkMixin, TimestampMixin):
    __tablename__ = "invoices"

    email_id: Mapped[int | None] = mapped_column(
        ForeignKey("email_messages.id", ondelete="SET NULL"), nullable=True
    )

    # --- extracted fields ---
    vendor: Mapped[str | None] = mapped_column(String(320), nullable=True)
    vendor_uid: Mapped[str | None] = mapped_column(String(128), nullable=True)
    vendor_iban: Mapped[str | None] = mapped_column(String(64), nullable=True)
    invoice_number: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    invoice_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    net_amount: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    vat_amount: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    vat_percent: Mapped[Decimal | None] = mapped_column(Numeric(6, 2), nullable=True)
    gross_amount: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    currency: Mapped[str | None] = mapped_column(String(3), nullable=True)
    cost_center: Mapped[str | None] = mapped_column(String(128), nullable=True)

    # --- AI metadata ---
    confidence: Mapped[float | None] = mapped_column(Numeric(4, 3), nullable=True)
    anomalies: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    needs_review: Mapped[bool] = mapped_column(Boolean, default=False)

    # --- workflow state ---
    application_status: Mapped[str] = mapped_column(String(32), default="Draft", index=True)
    selected_departments: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    send_for_approval: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    approval_requested: Mapped[bool] = mapped_column(Boolean, default=False)

    # --- duplicate detection ---
    dedupe_hash: Mapped[str | None] = mapped_column(String(64), unique=True, nullable=True)
    is_duplicate: Mapped[bool] = mapped_column(Boolean, default=False)

    # --- email provenance ---
    source: Mapped[str] = mapped_column(String(32), default="Email")
    sender: Mapped[str | None] = mapped_column(String(320), nullable=True)
    sender_email: Mapped[str | None] = mapped_column(String(320), nullable=True)
    sender_name: Mapped[str | None] = mapped_column(String(320), nullable=True)
    email_subject: Mapped[str | None] = mapped_column(Text, nullable=True)
    email_received: Mapped[bool] = mapped_column(Boolean, default=True)
    received_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    pdf_storage_path: Mapped[str | None] = mapped_column(Text, nullable=True)

    line_items: Mapped[list[InvoiceLineItem]] = relationship(
        back_populates="invoice", cascade="all, delete-orphan"
    )


class InvoiceLineItem(Base, PkMixin):
    __tablename__ = "invoice_line_items"

    invoice_id: Mapped[int] = mapped_column(ForeignKey("invoices.id", ondelete="CASCADE"))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    quantity: Mapped[Decimal | None] = mapped_column(Numeric(14, 3), nullable=True)
    unit_price: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    amount: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)

    invoice: Mapped[Invoice] = relationship(back_populates="line_items")


class InvoiceRepo(Repository[Invoice]):
    model = Invoice
