"""Task 1 — Invoice Automation workflow implementation."""

from __future__ import annotations

import hashlib
from decimal import Decimal
from pathlib import Path
from typing import TYPE_CHECKING

from sqlalchemy import select

from anthrasync.core.ingestion.base import PDF_MIME
from anthrasync.core.logging import get_logger
from anthrasync.core.notifications import get_email_sender, render_email
from anthrasync.core.notifications.base import OutgoingEmail
from anthrasync.core.prompts import prompts
from anthrasync.core.validation import (
    drop_empty_line_items,
    normalize_currency,
    parse_date,
    to_decimal,
)
from anthrasync.workflows.base import Workflow
from anthrasync.workflows.invoice.models import Invoice, InvoiceLineItem, InvoiceRepo
from anthrasync.workflows.invoice.schemas import InvoiceExtraction
from anthrasync.workflows.invoice.status import INVOICE_STATUS

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

    from anthrasync.core.pipeline import PipelineContext

log = get_logger(__name__)

_PROMPT = Path(__file__).parent / "prompt.md"

# Department -> approver email (configurable; would live in a DB/config in prod).
DEPARTMENT_APPROVERS: dict[str, str] = {
    "Finance": "finance-approver@anthrasync.local",
    "Procurement": "procurement-approver@anthrasync.local",
    "IT": "it-approver@anthrasync.local",
    "Marketing": "marketing-approver@anthrasync.local",
    "Operations": "ops-approver@anthrasync.local",
}
_GROSS_TOLERANCE = Decimal("0.02")


class InvoiceWorkflow(Workflow):
    key = "invoice"
    label = "Invoice Automation"
    entity_type = "invoice"
    accepted_mimes = {PDF_MIME}
    extraction_schema = InvoiceExtraction
    status_machine = INVOICE_STATUS
    repository_cls = InvoiceRepo
    status_attr = "application_status"
    editable_fields = (
        "vendor", "vendor_uid", "vendor_iban", "invoice_number", "currency",
        "cost_center", "selected_departments", "send_for_approval",
    )
    list_columns = (
        "id", "vendor", "invoice_number", "gross_amount", "currency",
        "application_status", "needs_review",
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

    # -- validate / clean ----------------------------------------------
    def clean(self, ctx: PipelineContext) -> dict:
        data: InvoiceExtraction = ctx.llm_output
        anomalies = list(data.anomalies or [])

        net = to_decimal(data.net_amount)
        vat = to_decimal(data.vat_amount)
        gross = to_decimal(data.gross_amount)
        if (
            net is not None and vat is not None and gross is not None
            and abs((net + vat) - gross) > _GROSS_TOLERANCE
        ):
            anomalies.append(f"Gross {gross} != net {net} + VAT {vat} (diff {(net + vat) - gross})")

        line_items = []
        for item in drop_empty_line_items(
            [li.model_dump() for li in data.line_items], key_fields=("description",)
        ):
            line_items.append(
                {
                    "description": (item.get("description") or "").strip(),
                    "quantity": to_decimal(item.get("quantity")),
                    "unit_price": to_decimal(item.get("unit_price")),
                    "amount": to_decimal(item.get("amount")),
                }
            )

        return {
            "vendor": _clean_str(data.vendor),
            "vendor_uid": _clean_str(data.vendor_uid),
            "vendor_iban": _clean_str(data.vendor_iban, upper=True),
            "invoice_number": _clean_str(data.invoice_number),
            "invoice_date": parse_date(data.invoice_date),
            "due_date": parse_date(data.due_date),
            "net_amount": net,
            "vat_amount": vat,
            "vat_percent": to_decimal(data.vat_percent),
            "gross_amount": gross,
            "currency": normalize_currency(data.currency),
            "cost_center": _clean_str(data.cost_center),
            "line_items": line_items,
            "confidence": float(data.confidence or 0.0),
            "anomalies": anomalies,
        }

    def needs_review(self, ctx: PipelineContext) -> bool:
        """Route to a human on low confidence OR any detected anomaly."""
        c = ctx.clean or {}
        return super().needs_review(ctx) or bool(c.get("anomalies"))

    # -- persist --------------------------------------------------------
    async def persist(self, ctx: PipelineContext, session: AsyncSession) -> int:
        c = ctx.clean or {}
        dedupe_hash = _dedupe_hash(c.get("invoice_number"), c.get("vendor"))

        is_duplicate = False
        if dedupe_hash:
            existing = await session.scalar(
                select(Invoice.id).where(Invoice.dedupe_hash == dedupe_hash)
            )
            if existing is not None:
                is_duplicate = True
                c["anomalies"] = [
                    *c.get("anomalies", []),
                    f"Possible duplicate of invoice #{existing}",
                ]

        pdf_path = next(
            (a.storage_path for a in ctx.attachments if a.mime_type == PDF_MIME), None
        )
        invoice = Invoice(
            email_id=ctx.email_row.id if ctx.email_row else None,
            vendor=c.get("vendor"),
            vendor_uid=c.get("vendor_uid"),
            vendor_iban=c.get("vendor_iban"),
            invoice_number=c.get("invoice_number"),
            invoice_date=c.get("invoice_date"),
            due_date=c.get("due_date"),
            net_amount=c.get("net_amount"),
            vat_amount=c.get("vat_amount"),
            vat_percent=c.get("vat_percent"),
            gross_amount=c.get("gross_amount"),
            currency=c.get("currency"),
            cost_center=c.get("cost_center"),
            confidence=c.get("confidence"),
            anomalies=c.get("anomalies") or None,
            needs_review=ctx.needs_review or is_duplicate,
            application_status="Draft",
            send_for_approval=False,
            dedupe_hash=dedupe_hash if not is_duplicate else None,
            is_duplicate=is_duplicate,
            source="Email",
            sender=ctx.inbound.sender_email,
            sender_email=ctx.inbound.sender_email,
            sender_name=ctx.inbound.sender_name,
            email_subject=ctx.inbound.subject,
            email_received=True,
            received_at=ctx.inbound.received_at,
            pdf_storage_path=pdf_path,
        )
        for li in c.get("line_items", []):
            invoice.line_items.append(InvoiceLineItem(**li))
        session.add(invoice)
        await session.flush()
        log.info("invoice.persisted", id=invoice.id, duplicate=is_duplicate)
        return invoice.id

    # -- scheduled: approval sweep -------------------------------------
    async def run_scheduled(self, session: AsyncSession) -> int:
        """Find invoices flagged for approval and email the department approver(s)."""
        rows = (
            await session.execute(
                select(Invoice).where(
                    Invoice.send_for_approval.is_(True),
                    Invoice.application_status == "Draft",
                    Invoice.approval_requested.is_(False),
                )
            )
        ).scalars().all()

        sender = get_email_sender()
        sent = 0
        for inv in rows:
            approvers = _approvers_for(inv.selected_departments)
            html, text = render_email(
                "approval_request",
                vendor=inv.vendor or "Unknown vendor",
                departments=", ".join(inv.selected_departments or []) or "—",
                invoice_number=inv.invoice_number or "—",
                currency=inv.currency or "",
                gross_amount=inv.gross_amount or "—",
                due_date=inv.due_date.isoformat() if inv.due_date else None,
                approve_url=_action_url(inv.id, "approve"),
                reject_url=_action_url(inv.id, "reject"),
            )
            for approver in approvers:
                sender.send(OutgoingEmail(
                    to=approver,
                    subject=f"[Approval] Invoice {inv.invoice_number or inv.id} from {inv.vendor}",
                    html=html, text=text,
                ))
            inv.approval_requested = True
            sent += 1
            log.info("invoice.approval_requested", id=inv.id, approvers=approvers)
        return sent


def _clean_str(value: str | None, *, upper: bool = False) -> str | None:
    if not value:
        return None
    v = str(value).strip()
    if not v:
        return None
    return v.upper().replace(" ", "") if upper else v


def _dedupe_hash(invoice_number: str | None, vendor: str | None) -> str | None:
    if not invoice_number:
        return None
    key = f"{invoice_number.strip().lower()}|{(vendor or '').strip().lower()}"
    return hashlib.sha256(key.encode()).hexdigest()


def _approvers_for(departments: list[str] | None) -> list[str]:
    if not departments:
        return [DEPARTMENT_APPROVERS["Finance"]]
    return [DEPARTMENT_APPROVERS.get(d, DEPARTMENT_APPROVERS["Finance"]) for d in departments]


def _action_url(invoice_id: int, action: str) -> str:
    base = f"http://127.0.0.1:8000/tasks/invoice/{invoice_id}/{action}"
    return base
