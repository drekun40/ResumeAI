"""Layer A — Document Ingestion.

Reads a .docx file and produces a structured ``RawDocument`` representation
preserving paragraph types, styles, runs (bold/italic), and tables.
"""

from __future__ import annotations

import logging
from io import BytesIO
from pathlib import Path
from zipfile import BadZipFile

from docx import Document as DocxDocument
from docx.opc.exceptions import PackageNotFoundError

from app.models.api import DocumentElement, RawDocument

logger = logging.getLogger(__name__)


def ingest_file(path: str | Path) -> RawDocument:
    """Ingest a .docx from a filesystem path."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")
    if path.suffix.lower() != ".docx":
        raise ValueError(f"Unsupported file type: {path.suffix}")
    if path.name.startswith("~$"):
        raise ValueError(
            f"'{path.name}' is a temporary Word lock file, not a real document. "
            "Close the file in Word and upload the original instead."
        )
    return _parse_docx(path.name, DocxDocument(str(path)))


def ingest_bytes(filename: str, data: bytes) -> RawDocument:
    """Ingest a .docx from raw bytes (e.g. an upload)."""
    # Reject Word temporary lock files (they start with ~$)
    if filename.startswith("~$"):
        raise ValueError(
            f"'{filename}' is a temporary Word lock file, not a real resume. "
            "Please close the file in Microsoft Word first, then upload the "
            "actual document (the one without '~$' in its name)."
        )
    try:
        doc = DocxDocument(BytesIO(data))
    except (PackageNotFoundError, BadZipFile, Exception) as exc:
        raise ValueError(
            f"Could not read '{filename}'. Make sure it is a valid .docx file "
            f"and not a temporary lock file (~$). Error: {exc}"
        ) from exc
    return _parse_docx(filename, doc)


# ---------------------------------------------------------------------------
# Internal
# ---------------------------------------------------------------------------

def _parse_docx(filename: str, doc: DocxDocument) -> RawDocument:
    elements: list[DocumentElement] = []

    for para in doc.paragraphs:
        text = para.text.strip()
        if not text:
            elements.append(DocumentElement(type="blank", text=""))
            continue

        style_name = (para.style.name or "").lower() if para.style else ""
        elem_type = _classify_element(style_name, para)

        # Determine bold/italic from the majority of runs
        is_bold = _majority_bold(para)
        is_italic = _majority_italic(para)
        font_size = _first_font_size(para)

        heading_level = 0
        if elem_type == "heading":
            heading_level = _heading_level(style_name)

        elements.append(DocumentElement(
            type=elem_type,
            text=text,
            style_name=style_name,
            level=heading_level,
            is_bold=is_bold,
            is_italic=is_italic,
            font_size=font_size,
        ))

    # Tables
    tables: list[list[list[str]]] = []
    for table in doc.tables:
        rows: list[list[str]] = []
        for row in table.rows:
            rows.append([cell.text.strip() for cell in row.cells])
        tables.append(rows)

    logger.info("Ingested %s: %d elements, %d tables", filename, len(elements), len(tables))
    return RawDocument(
        filename=filename,
        elements=elements,
        tables=tables,
        total_paragraphs=len(elements),
        total_tables=len(tables),
    )


def _classify_element(style_name: str, para) -> str:  # noqa: ANN001
    """Decide the element type from its Word style."""
    if "heading" in style_name:
        return "heading"
    if "list" in style_name or "bullet" in style_name:
        return "bullet"
    # Detect bullets by indent or bullet character
    if para.paragraph_format and para.paragraph_format.left_indent:
        return "bullet"
    if para.text.strip() and para.text.strip()[0] in "•–—-▪◦➤›»":
        return "bullet"
    return "paragraph"


def _heading_level(style_name: str) -> int:
    for ch in style_name:
        if ch.isdigit():
            return int(ch)
    return 1


def _majority_bold(para) -> bool:  # noqa: ANN001
    bold_chars = 0
    total_chars = 0
    for run in para.runs:
        length = len(run.text)
        total_chars += length
        if run.bold:
            bold_chars += length
    return total_chars > 0 and bold_chars > total_chars / 2


def _majority_italic(para) -> bool:  # noqa: ANN001
    italic_chars = 0
    total_chars = 0
    for run in para.runs:
        length = len(run.text)
        total_chars += length
        if run.italic:
            italic_chars += length
    return total_chars > 0 and italic_chars > total_chars / 2


def _first_font_size(para) -> float | None:  # noqa: ANN001
    for run in para.runs:
        if run.font and run.font.size:
            return run.font.size.pt
    return None
