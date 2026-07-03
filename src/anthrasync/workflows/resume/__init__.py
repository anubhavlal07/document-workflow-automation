"""Task 3 — Resume Screening & Interview Scheduling workflow."""

from anthrasync.workflows.resume.workflow import ResumeWorkflow

WORKFLOW = ResumeWorkflow()

__all__ = ["WORKFLOW", "ResumeWorkflow"]
