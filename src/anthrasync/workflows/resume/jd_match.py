"""Job-description matching: a second LLM pass that scores a parsed candidate
against the target JD, plus the deterministic shortlisting rule."""

from __future__ import annotations

from pathlib import Path

from anthrasync.config import settings
from anthrasync.core.llm.factory import get_llm_client
from anthrasync.core.prompts import prompts
from anthrasync.workflows.resume.schemas import JdMatch

_JD_PROMPT = Path(__file__).parent / "jd_prompt.md"


def match_candidate(candidate: dict, jd, cache_key: str) -> JdMatch:
    prompt = prompts.render_file(
        _JD_PROMPT,
        jd_title=jd.title,
        required_skills=", ".join(jd.required_skills or []),
        jd_description=jd.description,
        name=candidate.get("candidate_name") or "the candidate",
        experience=candidate.get("experience") or "unspecified",
        current_role=candidate.get("current_role") or "unspecified",
        current_company=candidate.get("current_company") or "unspecified",
        technical_skills=", ".join(candidate.get("technical_skills") or []),
        education=candidate.get("education") or "unspecified",
        projects="; ".join(candidate.get("projects") or []),
    )
    return get_llm_client().generate_structured(
        prompt=prompt,
        schema=JdMatch,
        model=settings.gemini_model_reason,
        cache_key=cache_key,
    )


def decide(score: int) -> str:
    """Shortlisting rule (thresholds configurable via env)."""
    if score >= settings.resume_shortlist_score:
        return "Shortlisted"
    if score >= settings.resume_review_score:
        return "Manual Review"
    return "Rejected"
