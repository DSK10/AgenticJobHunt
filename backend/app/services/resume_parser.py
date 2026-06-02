import io
from pathlib import Path

import pdfplumber
from docx import Document


def parse_resume(file_bytes: bytes, filename: str) -> str:
    """Extract text from PDF or DOCX resume."""
    suffix = Path(filename).suffix.lower()
    if suffix == ".pdf":
        return _parse_pdf(file_bytes)
    if suffix in {".docx", ".doc"}:
        return _parse_docx(file_bytes)
    raise ValueError(f"Unsupported resume format: {suffix}. Use PDF or DOCX.")


def _parse_pdf(file_bytes: bytes) -> str:
    text_parts: list[str] = []
    with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text.strip())
    return "\n\n".join(text_parts)


def _parse_docx(file_bytes: bytes) -> str:
    doc = Document(io.BytesIO(file_bytes))
    paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
    return "\n".join(paragraphs)
