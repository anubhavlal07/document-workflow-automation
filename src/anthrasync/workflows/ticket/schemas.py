"""LLM triage contract for support tickets (Task 4)."""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, Field


class Category(StrEnum):
    TECHNICAL_SUPPORT = "Technical Support"
    BILLING = "Billing"
    SALES_INQUIRY = "Sales Inquiry"
    FEATURE_REQUEST = "Feature Request"
    BUG_REPORT = "Bug Report"
    ACCOUNT_ACCESS = "Account Access"
    REFUND_REQUEST = "Refund Request"
    GENERAL_INQUIRY = "General Inquiry"


class Priority(StrEnum):
    CRITICAL = "Critical"
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"


class Sentiment(StrEnum):
    POSITIVE = "Positive"
    NEUTRAL = "Neutral"
    NEGATIVE = "Negative"


class TicketExtraction(BaseModel):
    customer_name: str | None = None
    company: str | None = None
    issue_summary: str = Field(description="One-line summary of the request")
    detailed_description: str = Field(description="Fuller restatement of the issue")
    category: Category = Category.GENERAL_INQUIRY
    priority: Priority = Priority.MEDIUM
    priority_reason: str = Field(default="", description="Why this priority was chosen")
    sentiment: Sentiment = Sentiment.NEUTRAL
    product: str | None = None
    suggested_department: str | None = None
    tags: list[str] = Field(default_factory=list)
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
