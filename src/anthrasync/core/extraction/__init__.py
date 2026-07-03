"""Local text extraction from attachments (fast-path + offline fallback).

For the LLM step, PDFs are sent to Gemini directly (vision handles layout/tables/
scans). This module produces the plain text stored alongside the record and used
for cheap heuristics, and is the sole content path for DOCX.
"""

from anthrasync.core.extraction.base import ExtractedText, extract_text

__all__ = ["ExtractedText", "extract_text"]
