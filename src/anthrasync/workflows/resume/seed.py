"""Seed the target job description for the Task 3 demo (idempotent)."""

from __future__ import annotations

from pathlib import Path

from sqlalchemy import select

from anthrasync.config import settings
from anthrasync.core.llm.factory import get_llm_client
from anthrasync.core.logging import get_logger
from anthrasync.workflows.resume.models import JobDescription

log = get_logger(__name__)

JD_TITLE = "Senior Python Engineer (AI)"
JD_DEPARTMENT = "Engineering"
JD_LOCATION = "Remote"
JD_REQUIRED_SKILLS = [
    "Python", "FastAPI", "PostgreSQL", "Docker", "AWS",
    "LLM / GenAI", "REST APIs", "SQLAlchemy", "CI/CD",
]


async def seed_data(session) -> None:
    exists = await session.scalar(select(JobDescription.id).where(JobDescription.title == JD_TITLE))
    if exists:
        return
    jd_path = Path(settings.samples_dir) / "resume" / "job_description.md"
    description = jd_path.read_text(encoding="utf-8") if jd_path.exists() else JD_TITLE
    embedding = get_llm_client().embed(
        [f"{JD_TITLE}\n{', '.join(JD_REQUIRED_SKILLS)}\n{description}"],
        task_type="RETRIEVAL_DOCUMENT",
    )[0]
    session.add(JobDescription(
        title=JD_TITLE, department=JD_DEPARTMENT, location=JD_LOCATION,
        description=description, required_skills=JD_REQUIRED_SKILLS, embedding=embedding,
    ))
    log.info("seed.jd", title=JD_TITLE)
