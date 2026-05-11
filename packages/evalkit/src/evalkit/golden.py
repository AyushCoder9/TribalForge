from __future__ import annotations

import json
from pathlib import Path
from typing import Iterator

from shared.schemas import EvalCase


def load_golden(path: str | Path) -> list[EvalCase]:
    """Read JSONL golden set. Each line = EvalCase JSON."""
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"golden set not found: {p}")
    cases: list[EvalCase] = []
    with p.open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            cases.append(EvalCase.model_validate_json(line))
    return cases


def iter_golden(path: str | Path) -> Iterator[EvalCase]:
    yield from load_golden(path)
