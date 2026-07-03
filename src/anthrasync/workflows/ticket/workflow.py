"""Task 4 — Customer Support Ticket Automation workflow implementation."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from anthrasync.config import settings
from anthrasync.core.audit import record_action
from anthrasync.core.logging import get_logger
from anthrasync.core.notifications import get_email_sender, render_email
from anthrasync.core.notifications.base import OutgoingEmail
from anthrasync.core.prompts import prompts
from anthrasync.core.validation import dedupe_preserve_order
from anthrasync.workflows.base import Workflow
from anthrasync.workflows.ticket import rag, routing
from anthrasync.workflows.ticket.models import Ticket, TicketRepo
from anthrasync.workflows.ticket.schemas import TicketExtraction
from anthrasync.workflows.ticket.status import TICKET_STATUS

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

    from anthrasync.core.pipeline import PipelineContext

log = get_logger(__name__)

_PROMPT = Path(__file__).parent / "prompt.md"


class TicketWorkflow(Workflow):
    key = "ticket"
    label = "Support Tickets"
    entity_type = "ticket"
    accepted_mimes = set()
    uses_body_as_content = True
    extraction_schema = TicketExtraction
    status_machine = TICKET_STATUS
    repository_cls = TicketRepo
    status_attr = "status"
    editable_fields = (
        "category", "priority", "assigned_team", "product",
        "suggested_department", "internal_notes",
    )
    list_columns = (
        "id", "ticket_ref", "customer_name", "category", "priority",
        "sentiment", "assigned_team", "status", "needs_review",
    )

    def llm_model(self) -> str:
        return settings.gemini_model_classify

    def llm_files(self, ctx: PipelineContext) -> list:
        return []  # body-as-content; no attachments to the model

    # -- analyze --------------------------------------------------------
    def build_prompt(self, ctx: PipelineContext) -> str:
        return prompts.render_file(
            _PROMPT,
            sender_name=ctx.inbound.sender_name,
            sender_email=ctx.inbound.sender_email,
            email_subject=ctx.inbound.subject,
            document_text=ctx.text or ctx.inbound.body_text or "",
        )

    # -- clean / classify / route --------------------------------------
    def clean(self, ctx: PipelineContext) -> dict:
        d: TicketExtraction = ctx.llm_output
        category = str(d.category)
        text = f"{ctx.inbound.subject}\n{ctx.text or ctx.inbound.body_text or ''}"
        priority, reason = routing.escalate_priority(
            str(d.priority), d.priority_reason, text, str(d.sentiment)
        )
        return {
            "customer_name": (d.customer_name or "").strip() or None,
            "company": (d.company or "").strip() or None,
            "issue_summary": d.issue_summary.strip(),
            "detailed_description": d.detailed_description.strip(),
            "category": category,
            "priority": priority,
            "priority_reason": reason,
            "sentiment": str(d.sentiment),
            "product": (d.product or "").strip() or None,
            "suggested_department": (d.suggested_department or "").strip() or None,
            "assigned_team": routing.team_for(category),
            "tags": dedupe_preserve_order(d.tags or []),
            "confidence": float(d.confidence or 0.0),
        }

    # -- domain: RAG reply suggestion ----------------------------------
    async def domain_step(self, ctx: PipelineContext, session: AsyncSession) -> None:
        c = ctx.clean or {}
        query = f"{c.get('issue_summary','')}\n{c.get('detailed_description','')}"
        try:
            matches = await rag.retrieve(session, query, k=3)
        except Exception as exc:  # noqa: BLE001 - RAG is best-effort assistance
            log.warning("ticket.rag_failed", error=str(exc))
            matches = []
        ctx.domain = {
            "kb_matches": matches,
            "suggested_reply": rag.suggest_reply(
                c.get("customer_name"), c.get("issue_summary", ""), matches
            ),
        }

    def needs_review(self, ctx: PipelineContext) -> bool:
        c = ctx.clean or {}
        return super().needs_review(ctx) or c.get("priority") == "Critical"

    # -- persist --------------------------------------------------------
    async def persist(self, ctx: PipelineContext, session: AsyncSession) -> int:
        c = ctx.clean or {}
        ticket = Ticket(
            email_id=ctx.email_row.id if ctx.email_row else None,
            customer_name=c.get("customer_name"),
            company=c.get("company"),
            sender_email=ctx.inbound.sender_email,
            email_subject=ctx.inbound.subject,
            email_body=ctx.inbound.body_text,
            issue_summary=c.get("issue_summary"),
            detailed_description=c.get("detailed_description"),
            category=c.get("category"),
            priority=c.get("priority", "Medium"),
            priority_reason=c.get("priority_reason"),
            sentiment=c.get("sentiment"),
            product=c.get("product"),
            suggested_department=c.get("suggested_department"),
            assigned_team=c.get("assigned_team"),
            tags=c.get("tags") or None,
            confidence=c.get("confidence"),
            status="Open",
            needs_review=ctx.needs_review,
            suggested_reply=ctx.domain.get("suggested_reply"),
            kb_matches=ctx.domain.get("kb_matches") or None,
            received_at=ctx.inbound.received_at,
        )
        session.add(ticket)
        await session.flush()
        ticket.ticket_ref = f"TKT-{ticket.id:05d}"
        await session.flush()
        log.info("ticket.persisted", id=ticket.id, ref=ticket.ticket_ref,
                 category=ticket.category, priority=ticket.priority, team=ticket.assigned_team)
        return ticket.id

    # -- post-persist: assignment audit + acknowledgement email --------
    async def post_persist(self, ctx: PipelineContext, session: AsyncSession) -> None:
        ticket = await session.get(Ticket, ctx.record_id)
        if ticket is None:
            return
        await record_action(
            session, entity_type=self.entity_type, entity_id=ticket.id, workflow=self.key,
            action="assigned", actor="system",
            comment=f"Auto-routed to {ticket.assigned_team} ({ticket.category}, {ticket.priority})",
            correlation_id=ctx.run_id,
        )
        if ticket.sender_email:
            html, text = render_email(
                "ticket_ack",
                customer_name=ticket.customer_name or "there",
                ticket_ref=ticket.ticket_ref,
                issue_summary=ticket.issue_summary or "",
                status=ticket.status,
                response_time=routing.response_time_for(ticket.priority),
            )
            get_email_sender().send(OutgoingEmail(
                to=ticket.sender_email,
                subject=f"[{ticket.ticket_ref}] We've received your request",
                html=html, text=text,
            ))
            await record_action(
                session, entity_type=self.entity_type, entity_id=ticket.id, workflow=self.key,
                action="acknowledged", actor="system",
                comment=f"Acknowledgement sent to {ticket.sender_email}",
                correlation_id=ctx.run_id,
            )
