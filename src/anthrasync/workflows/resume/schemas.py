"""LLM contracts for resume parsing and job-description matching (Task 3)."""

from __future__ import annotations

from pydantic import BaseModel, Field


class CandidateExtraction(BaseModel):
    """Structured candidate profile parsed from a resume."""

    candidate_name: str | None = None
    email: str | None = None
    phone: str | None = None
    location: str | None = None
    total_experience: str | None = Field(default=None, description="e.g. '6 years'")
    current_role: str | None = None
    current_company: str | None = None
    education: str | None = Field(default=None, description="Highest qualification")
    technical_skills: list[str] = Field(default_factory=list)
    soft_skills: list[str] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)
    languages: list[str] = Field(default_factory=list)
    projects: list[str] = Field(default_factory=list)
    linkedin: str | None = None
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)


class JdMatch(BaseModel):
    """Result of comparing a candidate to a job description."""

    match_score: int = Field(ge=0, le=100)
    matching_skills: list[str] = Field(default_factory=list)
    missing_skills: list[str] = Field(default_factory=list)
    relevant_experience: str = ""
    potential_concerns: list[str] = Field(default_factory=list)
    ai_summary: str = ""
    hiring_recommendation: str = ""
