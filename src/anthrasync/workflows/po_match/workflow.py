"""Task 2 — PO Matching & Invoice Validation workflow implementation."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import TYPE_CHECKING

from sqlalchemy import func, select

from anthrasync.config import settings
from anthrasync.core.ingestion.base import PDF_MIME
from anthrasync.core.logging import get_logger
from anthrasync.core.prompts import prompts
from anthrasync.core.validation import (
    drop_empty_line_items,
    normalize_currency,
    parse_date,
    to_decimal,
)
from anthrasync.workflows.base import Workflow
from anthrasync.workflows.po_match import match_engine, rules
from anthrasync.workflows.po_match.models import (
    POInvoice,
    POInvoiceLineItem,
    POInvoiceRepo,
    PurchaseOrder,
)
from anthrasync.workflows.po_match.schemas import PoInvoiceExtraction
from anthrasync.workflows.po_match.status import PO_INVOICE_STATUS

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

    from anthrasync.core.pipeline import PipelineContext

log = get_logger(__name__)

_PROMPT = Path(__file__).parent / "prompt.md"


class PoMatchWorkflow(Workflow):
    key = "po_match"
    label = "PO Matching & Validation"
    entity_type = "po_invoice"
    accepted_mimes = {PDF_MIME}
    extraction_schema = PoInvoiceExtraction
    status_machine = PO_INVOICE_STATUS
    repository_cls = POInvoiceRepo
    status_attr = "validation_status"
    editable_fields = (
        "vendor_name", "purchase_order_number", "currency", "reviewer_comments",
    )
    list_columns = (
        "id", "vendor_name", "invoice_number", "purchase_order_number",
        "gross_amount", "po_match", "validation_status", "needs_review",
    )

    # -- analyze --------------------------------------------------------
    def build_prompt(self, ctx: PipelineContext) -> str:
        return prompts.render_file(
            _PROMPT,
            email_subject=ctx.inbound.subject,
            sender_name=ctx.inbound.sender_name,
            sender_email=ctx.inbound.sender_email,
            document_text=ctx.text or "",
        )

    # -- clean ----------------------------------------------------------
    def clean(self, ctx: PipelineContext) -> dict:
        d: PoInvoiceExtraction = ctx.llm_output
        line_items = [
            {
                "description": (it.get("description") or "").strip(),
                "quantity": to_decimal(it.get("quantity")),
                "unit_price": to_decimal(it.get("unit_price")),
                "amount": to_decimal(it.get("amount")),
            }
            for it in drop_empty_line_items([li.model_dump() for li in d.line_items])
        ]
        return {
            "vendor_name": _s(d.vendor_name),
            "vendor_id": _s(d.vendor_id),
            "purchase_order_number": _s(d.purchase_order_number),
            "invoice_number": _s(d.invoice_number),
            "invoice_date": parse_date(d.invoice_date),
            "due_date": parse_date(d.due_date),
            "currency": normalize_currency(d.currency),
            "net_amount": to_decimal(d.net_amount),
            "tax_amount": to_decimal(d.tax_amount),
            "gross_amount": to_decimal(d.gross_amount),
            "line_items": line_items,
            "confidence": float(d.confidence or 0.0),
            "extraction_warnings": list(d.extraction_warnings or []),
        }

    # -- domain: retrieve PO + match -----------------------------------
    async def domain_step(self, ctx: PipelineContext, session: AsyncSession) -> None:
        c = ctx.clean or {}
        po = None
        if c.get("purchase_order_number"):
            po = await session.scalar(
                select(PurchaseOrder).where(
                    func.lower(PurchaseOrder.po_number) == c["purchase_order_number"].lower()
                )
            )

        po_dict = None
        if po is not None:
            po_dict = {
                "vendor": po.vendor,
                "po_number": po.po_number,
                "currency": po.currency,
                "subtotal": po.subtotal,
                "tax": po.tax,
                "total": po.total,
                "line_items": [
                    {"description": li.description, "quantity": li.quantity,
                     "unit_price": li.unit_price, "amount": li.amount}
                    for li in po.line_items
                ],
            }

        invoice_dict = {
            "vendor": c.get("vendor_name"),
            "po_number": c.get("purchase_order_number"),
            "currency": c.get("currency"),
            "net_amount": c.get("net_amount"),
            "tax_amount": c.get("tax_amount"),
            "gross_amount": c.get("gross_amount"),
            "line_items": c.get("line_items", []),
        }

        result = match_engine.compare(invoice_dict, po_dict, settings.po_match_tolerance_pct)
        validation_status = rules.decide(result)
        po_match = "matched" if result.matched else ("no_po" if po is None else "partial")

        ctx.domain = {
            "po_id": po.id if po else None,
            "result": result,
            "validation_status": validation_status,
            "po_match": po_match,
        }
        log.info(
            "po_match.compared", po=c.get("purchase_order_number"),
            status=validation_status, discrepancies=len(result.discrepancies),
        )

    def initial_status(self, ctx: PipelineContext) -> str:
        return ctx.domain.get("validation_status", "Procurement Review")

    def needs_review(self, ctx: PipelineContext) -> bool:
        status = ctx.domain.get("validation_status")
        return status != rules.READY or super().needs_review(ctx)

    # -- persist --------------------------------------------------------
    async def persist(self, ctx: PipelineContext, session: AsyncSession) -> int:
        c = ctx.clean or {}
        result: match_engine.MatchResult = ctx.domain["result"]
        pdf_path = next((a.storage_path for a in ctx.attachments if a.mime_type == PDF_MIME), None)

        invoice = POInvoice(
            email_id=ctx.email_row.id if ctx.email_row else None,
            vendor_name=c.get("vendor_name"),
            vendor_id=c.get("vendor_id"),
            purchase_order_number=c.get("purchase_order_number"),
            invoice_number=c.get("invoice_number"),
            invoice_date=c.get("invoice_date"),
            due_date=c.get("due_date"),
            currency=c.get("currency"),
            net_amount=c.get("net_amount"),
            tax_amount=c.get("tax_amount"),
            gross_amount=c.get("gross_amount"),
            po_id=ctx.domain.get("po_id"),
            po_match=ctx.domain.get("po_match", "no_po"),
            discrepancy_summary=[d.as_dict() for d in result.discrepancies] or None,
            match_details={
                "summary": result.summary,
                "field_matches": [f.as_dict() for f in result.field_matches],
            },
            confidence=c.get("confidence"),
            extraction_warnings=c.get("extraction_warnings") or None,
            validation_status=ctx.domain["validation_status"],
            needs_review=ctx.needs_review,
            dedupe_hash=_dedupe(c.get("invoice_number"), c.get("vendor_name")),
            sender_email=ctx.inbound.sender_email,
            email_subject=ctx.inbound.subject,
            received_at=ctx.inbound.received_at,
            pdf_storage_path=pdf_path,
        )
        for li in c.get("line_items", []):
            invoice.line_items.append(POInvoiceLineItem(**li))
        session.add(invoice)
        await session.flush()
        log.info("po_invoice.persisted", id=invoice.id, status=invoice.validation_status)
        return invoice.id


def _s(value: str | None) -> str | None:
    if not value:
        return None
    v = str(value).strip()
    return v or None


def _dedupe(invoice_number: str | None, vendor: str | None) -> str | None:
    if not invoice_number:
        return None
    key = f"{invoice_number.strip().lower()}|{(vendor or '').strip().lower()}"
    return hashlib.sha256(key.encode()).hexdigest()
