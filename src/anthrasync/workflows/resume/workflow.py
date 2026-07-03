"""Task 3 — Resume Screening & Interview Scheduling workflow implementation."""

from __future__ import annotations

from datetime import UTC, datetime, time, timedelta
from pathlib import Path
from typing import TYPE_CHECKING

from sqlalchemy import select

from anthrasync.config import settings
from anthrasync.core.audit import record_action
from anthrasync.core.ingestion.base import DOCX_MIME, PDF_MIME
from anthrasync.core.llm.factory import get_llm_client
from anthrasync.core.logging import get_logger
from anthrasync.core.notifications import get_email_sender, render_email
from anthrasync.core.notifications.base import OutgoingAttachment, OutgoingEmail
from anthrasync.core.prompts import prompts
from anthrasync.core.scheduling import get_calendar_provider
from anthrasync.core.scheduling.base import CalendarEvent
from anthrasync.core.validation import dedupe_preserve_order, is_valid_email, normalize_phone
from anthrasync.workflows.base import Workflow
from anthrasync.workflows.resume import jd_match
from anthrasync.workflows.resume.models import Candidate, CandidateRepo, JobDescription
from anthrasync.workflows.resume.schemas import CandidateExtraction
from anthrasync.workflows.resume.status import CANDIDATE_STATUS

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

    from anthrasync.core.pipeline import PipelineContext

log = get_logger(__name__)

_PROMPT = Path(__file__).parent / "prompt.md"
_RECRUITER_EMAIL = "recruiting@anthrasync.local"
_INTERVIEW_DURATION_MIN = 45


class ResumeWorkflow(Workflow):
    key = "resume"
    label = "Resume Screening"
    entity_type = "candidate"
    accepted_mimes = {PDF_MIME, DOCX_MIME}
    extraction_schema = CandidateExtraction
    status_machine = CANDIDATE_STATUS
    repository_cls = CandidateRepo
    status_attr = "application_status"
    editable_fields = (
        "candidate_name", "email", "phone", "current_role", "recruiter_notes",
    )
    list_columns = (
        "id", "candidate_name", "current_role", "experience", "match_score",
        "application_status", "needs_review",
    )

    def llm_model(self) -> str:
        return settings.gemini_model_extract

    # -- analyze --------------------------------------------------------
    def build_prompt(self, ctx: PipelineContext) -> str:
        return prompts.render_file(
            _PROMPT,
            email_subject=ctx.inbound.subject,
            sender_name=ctx.inbound.sender_name,
            sender_email=ctx.inbound.sender_email,
            document_text=ctx.text or "",
        )

    # -- clean / validate ----------------------------------------------
    def clean(self, ctx: PipelineContext) -> dict:
        d: CandidateExtraction = ctx.llm_output
        email = d.email.strip() if d.email else None
        return {
            "candidate_name": _s(d.candidate_name),
            "email": email if (email and is_valid_email(email)) else None,
            "email_invalid": bool(email) and not is_valid_email(email),
            "phone": normalize_phone(d.phone),
            "location": _s(d.location),
            "experience": _s(d.total_experience),
            "current_role": _s(d.current_role),
            "current_company": _s(d.current_company),
            "education": _s(d.education),
            "technical_skills": dedupe_preserve_order(d.technical_skills or []),
            "soft_skills": dedupe_preserve_order(d.soft_skills or []),
            "certifications": dedupe_preserve_order(d.certifications or []),
            "languages": dedupe_preserve_order(d.languages or []),
            "projects": [p for p in (d.projects or []) if p and p.strip()],
            "linkedin": _s(d.linkedin),
            "confidence": float(d.confidence or 0.0),
        }

    # -- domain: JD match + semantic similarity ------------------------
    async def domain_step(self, ctx: PipelineContext, session: AsyncSession) -> None:
        c = ctx.clean or {}
        jd = await session.scalar(select(JobDescription).order_by(JobDescription.id.desc()))
        if jd is None:
            raise RuntimeError("No job description seeded. Run `anthrasync seed`.")

        ref = ctx.inbound.ref or "candidate"
        match = jd_match.match_candidate(c, jd, cache_key=f"resume_jd__{ref}")
        status = jd_match.decide(match.match_score)

        # bonus: semantic resume<->JD similarity via embeddings
        semantic = None
        cand_embedding = None
        try:
            cand_embedding = get_llm_client().embed(
                [ctx.text or ""], task_type="SEMANTIC_SIMILARITY"
            )[0]
            if jd.embedding is not None:
                semantic = _cosine(cand_embedding, list(jd.embedding))
        except Exception as exc:  # noqa: BLE001
            log.warning("resume.embedding_failed", error=str(exc))

        ctx.domain = {
            "jd_id": jd.id, "jd": jd, "match": match, "status": status,
            "semantic": semantic, "embedding": cand_embedding,
        }
        log.info("resume.matched", score=match.match_score, status=status,
                 semantic=semantic)

    def initial_status(self, ctx: PipelineContext) -> str:
        return ctx.domain.get("status", "New")

    def needs_review(self, ctx: PipelineContext) -> bool:
        c = ctx.clean or {}
        return (
            ctx.domain.get("status") == "Manual Review"
            or c.get("email_invalid", False)
            or super().needs_review(ctx)
        )

    # -- persist --------------------------------------------------------
    async def persist(self, ctx: PipelineContext, session: AsyncSession) -> int:
        c = ctx.clean or {}
        m = ctx.domain["match"]
        resume_path = next(
            (a.storage_path for a in ctx.attachments
             if a.mime_type in (PDF_MIME, DOCX_MIME)), None
        )
        candidate = Candidate(
            email_id=ctx.email_row.id if ctx.email_row else None,
            jd_id=ctx.domain.get("jd_id"),
            candidate_name=c.get("candidate_name"),
            email=c.get("email"),
            phone=c.get("phone"),
            location=c.get("location"),
            experience=c.get("experience"),
            current_role=c.get("current_role"),
            current_company=c.get("current_company"),
            education=c.get("education"),
            technical_skills=c.get("technical_skills") or None,
            soft_skills=c.get("soft_skills") or None,
            certifications=c.get("certifications") or None,
            languages=c.get("languages") or None,
            projects=c.get("projects") or None,
            linkedin=c.get("linkedin"),
            match_score=m.match_score,
            semantic_score=ctx.domain.get("semantic"),
            matching_skills=m.matching_skills or None,
            missing_skills=m.missing_skills or None,
            relevant_experience=m.relevant_experience or None,
            potential_concerns=m.potential_concerns or None,
            ai_summary=m.ai_summary or None,
            recommendation=m.hiring_recommendation or None,
            application_status=ctx.domain["status"],
            needs_review=ctx.needs_review,
            confidence=c.get("confidence"),
            embedding=ctx.domain.get("embedding"),
            email_subject=ctx.inbound.subject,
            sender_email=ctx.inbound.sender_email,
            received_at=ctx.inbound.received_at,
            resume_storage_path=resume_path,
        )
        session.add(candidate)
        await session.flush()
        log.info("candidate.persisted", id=candidate.id, score=candidate.match_score,
                 status=candidate.application_status)
        return candidate.id

    # -- post-persist: auto-schedule interview for shortlisted ----------
    async def post_persist(self, ctx: PipelineContext, session: AsyncSession) -> None:
        if ctx.domain.get("status") != "Shortlisted":
            return
        candidate = await session.get(Candidate, ctx.record_id)
        if candidate is None or not candidate.email:
            log.info("resume.no_schedule", reason="not shortlisted or missing email")
            return

        jd = ctx.domain.get("jd")
        start = _next_business_slot()
        end = start + timedelta(minutes=_INTERVIEW_DURATION_MIN)
        title = jd.title if jd else "the role"

        event = get_calendar_provider().create_event(CalendarEvent(
            summary=f"Interview: {candidate.candidate_name or 'Candidate'} — {title}",
            start=start, end=end,
            attendees=[candidate.email, _RECRUITER_EMAIL],
            description=f"Screening interview for {title}. Match score: {candidate.match_score}.",
            organizer=_RECRUITER_EMAIL,
        ))

        html, text = render_email(
            "interview_invite",
            candidate_name=candidate.candidate_name or "there",
            role=title,
            when=start.strftime("%A, %d %B %Y at %H:%M UTC"),
            duration=_INTERVIEW_DURATION_MIN,
        )
        attachments = []
        if event.ics_bytes:
            attachments.append(
                OutgoingAttachment("interview.ics", "text/calendar", event.ics_bytes)
            )
        get_email_sender().send(OutgoingEmail(
            to=candidate.email,
            subject=f"Interview invitation — {title}",
            html=html, text=text, attachments=attachments,
        ))

        candidate.interview_at = start
        candidate.application_status = self.status_machine.apply("Shortlisted", "schedule")
        await session.flush()
        await record_action(
            session, entity_type=self.entity_type, entity_id=candidate.id, workflow=self.key,
            action="schedule", actor="system", from_status="Shortlisted",
            to_status=candidate.application_status,
            comment=f"Interview {start.isoformat()}; invite sent to {candidate.email}",
            correlation_id=ctx.run_id,
        )
        log.info("resume.interview_scheduled", id=candidate.id, when=start.isoformat())


def _s(value: str | None) -> str | None:
    if not value:
        return None
    v = str(value).strip()
    return v or None


def _cosine(a: list[float], b: list[float]) -> float:
    import numpy as np

    va, vb = np.array(a, dtype=float), np.array(b, dtype=float)
    denom = (np.linalg.norm(va) * np.linalg.norm(vb)) or 1.0
    return round(float(np.dot(va, vb) / denom), 4)


def _next_business_slot() -> datetime:
    """Three business days out at 10:00 UTC."""
    day = datetime.now(UTC).date() + timedelta(days=3)
    while day.weekday() >= 5:  # Sat/Sun
        day += timedelta(days=1)
    return datetime.combine(day, time(10, 0), tzinfo=UTC)
