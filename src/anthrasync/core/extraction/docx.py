"""DOCX text extraction via python-docx (paragraphs + tables)."""

from __future__ import annotations

import io

from anthrasync.core.errors import ExtractionError
from anthrasync.core.extraction.base import ExtractedText


def extract_docx(data: bytes) -> ExtractedText:
    try:
        import docx  # python-docx
    except ImportError as exc:  # pragma: no cover
        raise ExtractionError("python-docx not installed") from exc

    try:
        document = docx.Document(io.BytesIO(data))
    except Exception as exc:  # noqa: BLE001
        raise ExtractionError(f"Could not open DOCX: {exc}") from exc

    lines = [p.text for p in document.paragraphs if p.text.strip()]
    for table in document.tables:
        for row in table.rows:
            cells = [c.text.strip() for c in row.cells if c.text.strip()]
            if cells:
                lines.append(" | ".join(cells))

    text = "\n".join(lines).strip()
    return ExtractedText(text=text, page_count=0, char_count=len(text))
