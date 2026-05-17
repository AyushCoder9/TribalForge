from __future__ import annotations

import json

from shared.enums import DocumentKind, MachineKind, SourceTrust
from shared.schemas import (
    Chunk,
    Document,
    EvalCase,
    Provenance,
)


def test_document_roundtrip() -> None:
    d = Document(
        title="Grundfos CR Service",
        kind=DocumentKind.OEM_MANUAL,
        machine_kind=MachineKind.PUMP,
        vendor="Grundfos",
        model="CR 45",
        pages=120,
        provenance=Provenance(
            source_type=DocumentKind.OEM_MANUAL,
            trust=SourceTrust.OEM,
        ),
    )
    blob = d.model_dump_json()
    again = Document.model_validate_json(blob)
    assert again.title == d.title
    assert again.machine_kind is MachineKind.PUMP
    assert again.provenance.trust is SourceTrust.OEM


def test_chunk_strips_text() -> None:
    c = Chunk(
        document_id=__import__("uuid").uuid4(),
        section_path=["x"],
        page=1,
        text="  hello world  \n",
        token_count=2,
        provenance=Provenance(
            source_type=DocumentKind.OEM_MANUAL, trust=SourceTrust.OEM
        ),
    )
    assert c.text == "hello world"


def test_eval_case_jsonl_parse() -> None:
    payload = {
        "id": "g_001",
        "machine_kind": "pump",
        "symptom_query": "noise",
        "expected_root_cause": "cav",
    }
    case = EvalCase.model_validate_json(json.dumps(payload))
    assert case.machine_kind is MachineKind.PUMP
    assert case.difficulty == "medium"
