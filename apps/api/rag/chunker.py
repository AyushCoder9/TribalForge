"""Hierarchical chunker for manuals + incidents + tribal notes.

Strategy:
- Split source into "sections" by heading markers (# / ## / numeric like "3.2 ").
- Within each section, sliding-window paragraphs with token budgets.
- Each chunk preserves a section_path list for context-aware citation rendering.

Token estimate: we use tiktoken cl100k_base — close enough for Claude budget
planning, and works without loading a Claude-specific tokenizer.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterator

import tiktoken

_ENC = tiktoken.get_encoding("cl100k_base")

_HEADING_RE = re.compile(
    r"""
    ^(?:
        \#{1,6}\s+(?P<md>.+)            # markdown headings
        |
        (?P<num>\d+(?:\.\d+){0,3})\s+(?P<numtitle>[A-Z][^\n]{2,120})  # numeric section
        |
        (?P<allcaps>[A-Z][A-Z\s\-&/]{4,80})\s*$          # ALL CAPS line headings
    )
    """,
    re.VERBOSE | re.MULTILINE,
)


@dataclass
class TextChunk:
    text: str
    section_path: list[str]
    page: int | None
    token_count: int


_CTRL_RE = re.compile(r"[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]")


def sanitize(text: str) -> str:
    """Strip NULL bytes + other control chars Postgres UTF8 rejects.

    PDFs frequently contain stray 0x00 bytes in the text layer; pgvector inserts
    fail with `CharacterNotInRepertoireError` otherwise. We keep tab/newline/CR.
    """
    if not text:
        return ""
    return _CTRL_RE.sub("", text)


def token_count(text: str) -> int:
    return len(_ENC.encode(text))


def _is_heading(line: str) -> tuple[bool, str | None]:
    line = line.rstrip()
    if not line:
        return False, None
    m = _HEADING_RE.match(line)
    if not m:
        return False, None
    title = m.group("md") or m.group("numtitle") or m.group("allcaps")
    return True, (title.strip() if title else None)


def _iter_sections(text: str) -> Iterator[tuple[list[str], str]]:
    """Yield (section_path, section_body) tuples. Section depth from markdown level
    or numeric depth; ALL-CAPS treated as depth 1.
    """
    stack: list[str] = []
    body_lines: list[str] = []

    def flush() -> Iterator[tuple[list[str], str]]:
        if body_lines:
            yield (list(stack), "\n".join(body_lines).strip())

    for raw in text.splitlines():
        is_h, title = _is_heading(raw)
        if is_h and title:
            yield from flush()
            body_lines.clear()
            # Determine depth: count '#' for md; else depth from numeric dots; else 1.
            m_md = re.match(r"^(\#{1,6})\s", raw)
            if m_md:
                depth = len(m_md.group(1))
            elif re.match(r"^\d+(\.\d+){0,3}\s", raw):
                depth = raw.split()[0].count(".") + 1
            else:
                depth = 1
            stack = stack[: depth - 1]
            stack.append(title)
            continue
        body_lines.append(raw)
    yield from flush()


def chunk_text(
    text: str,
    target_tokens: int = 350,
    overlap_tokens: int = 60,
    min_tokens: int = 80,
    page: int | None = None,
) -> list[TextChunk]:
    """Hierarchical-then-sliding chunker.

    1. Iterate sections by heading.
    2. For each section, sliding-window encode/decode to ~target_tokens, with overlap.
    3. Drop chunks under min_tokens (likely TOC fragments or single-line junk).
    """
    chunks: list[TextChunk] = []
    text = sanitize(text)
    sections = list(_iter_sections(text))
    if not sections:
        sections = [([], text.strip())]

    for path, body in sections:
        if not body:
            continue
        token_ids = _ENC.encode(body)
        if len(token_ids) <= target_tokens:
            if len(token_ids) >= min_tokens:
                chunks.append(
                    TextChunk(
                        text=sanitize(body),
                        section_path=path,
                        page=page,
                        token_count=len(token_ids),
                    )
                )
            continue

        step = max(target_tokens - overlap_tokens, 1)
        for start in range(0, len(token_ids), step):
            window = token_ids[start : start + target_tokens]
            if len(window) < min_tokens:
                break
            text_part = _ENC.decode(window)
            chunks.append(
                TextChunk(
                    text=sanitize(text_part).strip(),
                    section_path=path,
                    page=page,
                    token_count=len(window),
                )
            )
    return chunks
