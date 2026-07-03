"""PDF text extraction via PyMuPDF (fitz), with an optional OCR fallback hook."""

from __future__ import annotations

from anthrasync.core.errors import ExtractionError
from anthrasync.core.extraction.base import ExtractedText
from anthrasync.core.logging import get_logger

log = get_logger(__name__)

_OCR_MIN_CHARS = 20


def extract_pdf(data: bytes, ocr_fallback: bool = True) -> ExtractedText:
    try:
        import fitz  # PyMuPDF
    except ImportError as exc:  # pragma: no cover
        raise ExtractionError("PyMuPDF (pymupdf) not installed") from exc

    try:
        doc = fitz.open(stream=data, filetype="pdf")
    except Exception as exc:  # noqa: BLE001
        raise ExtractionError(f"Could not open PDF: {exc}") from exc

    parts = [page.get_text() for page in doc]
    text = "\n".join(parts).strip()
    page_count = doc.page_count

    ocr_used = False
    if ocr_fallback and len(text) < _OCR_MIN_CHARS:
        ocr_text = _try_ocr(doc)
        if ocr_text:
            text, ocr_used = ocr_text, True

    doc.close()
    return ExtractedText(
        text=text, page_count=page_count, char_count=len(text), ocr_used=ocr_used
    )


def _try_ocr(doc) -> str | None:
    """Best-effort local OCR for scanned PDFs. Silently skipped if Tesseract is
    unavailable — the LLM step can also read the raw PDF via vision."""
    try:
        import pytesseract  # type: ignore
        from PIL import Image  # type: ignore
    except ImportError:
        log.info("pdf.ocr_skipped", reason="pytesseract/Pillow not installed")
        return None
    import io

    out: list[str] = []
    for page in doc:
        pix = page.get_pixmap(dpi=300)
        img = Image.open(io.BytesIO(pix.tobytes("png")))
        out.append(pytesseract.image_to_string(img))
    return "\n".join(out).strip() or None
