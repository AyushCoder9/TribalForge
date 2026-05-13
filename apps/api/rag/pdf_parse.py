"""PDF extraction helper: page-text tuples + section detection.

We use pymupdf for speed and good text-layer handling; pypdf is the fallback
for malformed PDFs.
"""

from __future__ import annotations

from pathlib import Path


def extract_pages(pdf_path: str | Path) -> list[tuple[int, str]]:
    """Return [(page_number_1_indexed, text)] for a PDF."""
    p = Path(pdf_path)
    try:
        import pymupdf  # type: ignore[import-not-found]

        with pymupdf.open(p) as doc:
            return [(i + 1, page.get_text("text") or "") for i, page in enumerate(doc)]
    except Exception:
        from pypdf import PdfReader

        reader = PdfReader(str(p))
        return [(i + 1, page.extract_text() or "") for i, page in enumerate(reader.pages)]


def extract_concatenated(pdf_path: str | Path) -> str:
    pages = extract_pages(pdf_path)
    return "\n\n".join(t for _i, t in pages if t.strip())
