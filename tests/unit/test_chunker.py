"""Unit tests for hierarchical chunker."""

from __future__ import annotations

from apps.api.rag.chunker import chunk_text, sanitize, token_count


def test_short_text_single_chunk() -> None:
    text = "This is a short manual paragraph describing a simple procedure for inspection."
    chunks = chunk_text(text, target_tokens=350, min_tokens=5)
    assert len(chunks) == 1
    assert chunks[0].text == text


def test_heading_splits_sections() -> None:
    text = """
# Section 1

Paragraph one describing first procedure here in detail with several technical
terms and explanations that span multiple lines to ensure adequate token count.

# Section 2

Paragraph two describing second procedure with different content. Equally
adequate length so the chunker accepts the chunk and emits it intact.
""".strip()
    chunks = chunk_text(text, target_tokens=200, min_tokens=10)
    assert len(chunks) >= 2
    paths = [tuple(c.section_path) for c in chunks]
    assert ("Section 1",) in paths
    assert ("Section 2",) in paths


def test_token_count_monotonic() -> None:
    a = token_count("hello world")
    b = token_count("hello world hello world")
    assert b > a


def test_chunker_drops_tiny_fragments() -> None:
    text = "# Tiny\n\nx"
    chunks = chunk_text(text, target_tokens=100, min_tokens=20)
    assert chunks == []


def test_sanitize_strips_null_bytes() -> None:
    # Postgres UTF8 rejects 0x00 — chunker MUST strip before insert.
    assert sanitize("a\x00b\x00c") == "abc"
    # But preserves tab/newline/CR for chunker heading detection.
    assert sanitize("line1\nline2\tcol\r\n") == "line1\nline2\tcol\r\n"
    # Empty / None safe.
    assert sanitize("") == ""
    assert sanitize(None) == ""  # type: ignore[arg-type]


def test_chunker_emits_no_null_bytes() -> None:
    raw = "# Section A\n\nHello\x00world from a manual page with some content that " \
        "should be long enough to survive the min-token filter when the chunker " \
        "runs. NULL byte was injected mid-string and must not appear in output."
    chunks = chunk_text(raw, target_tokens=200, min_tokens=10)
    assert chunks
    for c in chunks:
        assert "\x00" not in c.text


def test_numeric_section_heading_detected() -> None:
    text = """
3.2 Bearing Inspection Procedure

The inspection of bearings requires removal of the upper housing cover.
After removal, verify the play in the bearing cage using a feeler gauge.
Acceptable axial play is between 0.05 and 0.15 millimetres.
""".strip()
    chunks = chunk_text(text, target_tokens=200, min_tokens=10)
    assert chunks
    assert chunks[0].section_path[-1].startswith("Bearing Inspection")
