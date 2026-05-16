"""Validate the golden JSONL is loadable and prints a quick summary."""

from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

from shared.schemas import EvalCase


ROOT = Path(__file__).resolve().parents[1]
GOLDEN = ROOT / "data" / "golden" / "eval_set_v1.jsonl"


def main() -> int:
    if not GOLDEN.exists():
        print(f"missing {GOLDEN}", file=sys.stderr)
        return 1

    cases: list[EvalCase] = []
    with GOLDEN.open() as fh:
        for i, line in enumerate(fh, start=1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            try:
                cases.append(EvalCase.model_validate_json(line))
            except Exception as exc:
                print(f"line {i}: {exc}", file=sys.stderr)
                return 2

    diffs = Counter(c.difficulty for c in cases)
    machines = Counter(c.machine_kind.value for c in cases)
    print(f"OK {len(cases)} cases")
    print(f"  difficulty: {dict(diffs)}")
    print(f"  machines:   {dict(machines)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
