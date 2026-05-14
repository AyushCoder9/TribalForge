from __future__ import annotations

import json
import re
from typing import Any


_JSON_OBJ_RE = re.compile(r"\{.*\}", re.DOTALL)


def parse_json_object(text: str) -> dict[str, Any]:
    """Robust JSON parse — tries direct, then largest {...} block."""
    text = text.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    m = _JSON_OBJ_RE.search(text)
    if not m:
        raise ValueError(f"no JSON object in agent output: {text[:300]}")
    return json.loads(m.group(0))


def format_sources(candidates: list) -> str:
    """Render candidates as a numbered list (1-based) for the LLM prompt."""
    lines = []
    for i, c in enumerate(candidates, start=1):
        section = " > ".join(c.section_path) if c.section_path else ""
        page = f" p.{c.page}" if c.page is not None else ""
        head = f"[{i}] {c.document_title}{page} | {section} | trust={c.trust}"
        snippet = c.text[:700].replace("\n", " ")
        lines.append(f"{head}\n{snippet}")
    return "\n\n".join(lines)
