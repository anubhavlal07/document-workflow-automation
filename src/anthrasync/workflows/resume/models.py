"""Candidate and job-description ORM models (Task 3)."""

from __future__ import annotations

from datetime import datetime

from pgvector.sqlalchemy import Vector
from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from anthrasync.config import settings
from anthrasync.core.persistence.db import Base, PkMixin, TimestampMixin
from anthrasync.core.persistence.repositories.base import Repository

_DIM = settings.gemini_embed_dim


class JobDescription(Base, PkMixin, TimestampMixin):
    __tablename__ = "job_descriptions"

    title: Mapped[str] = mapped_column(String(200))
    department: Mapped[str | None] = mapped_column(String(100), nullable=True)
    location: Mapped[str | None] = mapped_column(String(120), nullable=True)
    description: Mapped[str] = mapped_column(Text)
    required_skills: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    embedding: Mapped[list[float] | None] = mapped_column(Vector(_DIM), nullable=True)


class Candidate(Base, PkMixin, TimestampMixin):
    __tablename__ = "candidates"

    email_id: Mapped[int | None] = mapped_column(
        ForeignKey("email_messages.id", ondelete="SET NULL"), nullable=True
    )
    jd_id: Mapped[int | None] = mapped_column(
        ForeignKey("job_descriptions.id", ondelete="SET NULL"), nullable=True
    )

    # parsed profile
    candidate_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    email: Mapped[str | None] = mapped_column(String(320), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(48), nullable=True)
    location: Mapped[str | None] = mapped_column(String(160), nullable=True)
    experience: Mapped[str | None] = mapped_column(String(64), nullable=True)
    current_role: Mapped[str | None] = mapped_column(String(160), nullable=True)
    current_company: Mapped[str | None] = mapped_column(String(200), nullable=True)
    education: Mapped[str | None] = mapped_column(Text, nullable=True)
    technical_skills: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    soft_skills: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    certifications: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    languages: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    projects: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    linkedin: Mapped[str | None] = mapped_column(String(320), nullable=True)

    # JD match
    match_score: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    semantic_score: Mapped[float | None] = mapped_column(Numeric(5, 4), nullable=True)
    matching_skills: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    missing_skills: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    relevant_experience: Mapped[str | None] = mapped_column(Text, nullable=True)
    potential_concerns: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    ai_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    recommendation: Mapped[str | None] = mapped_column(String(200), nullable=True)

    # workflow
    application_status: Mapped[str] = mapped_column(String(32), default="New", index=True)
    recruiter_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    needs_review: Mapped[bool] = mapped_column(Boolean, default=False)
    confidence: Mapped[float | None] = mapped_column(Numeric(4, 3), nullable=True)
    interview_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    embedding: Mapped[list[float] | None] = mapped_column(Vector(_DIM), nullable=True)

    # provenance
    email_subject: Mapped[str | None] = mapped_column(Text, nullable=True)
    sender_email: Mapped[str | None] = mapped_column(String(320), nullable=True)
    received_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    resume_storage_path: Mapped[str | None] = mapped_column(Text, nullable=True)


class CandidateRepo(Repository[Candidate]):
    model = Candidate


class JobDescriptionRepo(Repository[JobDescription]):
    model = JobDescription
