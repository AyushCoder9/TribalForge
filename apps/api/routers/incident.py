from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from shared.enums import MachineKind, SourceTrust
from sqlalchemy import select

from apps.api.db.models import Incident
from apps.api.db.repos import IncidentRepo
from apps.api.deps import DB, Redis_Dep
from apps.api.rag.embedder import Embedder
from apps.api.services.cache import Cache

router = APIRouter(prefix="/incidents", tags=["incidents"])


class IncidentCreate(BaseModel):
    machine_kind: MachineKind
    machine_model: str | None = None
    symptom: str
    root_cause: str
    fix: str
    page_refs: list[str] = Field(default_factory=list)
    duration_minutes: int | None = None
    captured_by: str | None = None
    promote: bool = True


class IncidentOut(BaseModel):
    id: UUID
    machine_kind: str
    machine_model: str | None
    symptom: str
    root_cause: str
    fix: str
    promoted_to_corpus: bool
    captured_by: str | None
    trust: str
    is_synthetic: bool


@router.post("", response_model=IncidentOut, status_code=201)
async def create_incident(
    body: IncidentCreate,
    session=DB,
    r=Redis_Dep,
) -> IncidentOut:
    cache = Cache(client=r)
    embedder = Embedder(cache=cache)
    blob = f"{body.symptom}\n\nROOT CAUSE: {body.root_cause}\n\nFIX: {body.fix}"
    vec = await embedder.encode_one(blob)

    repo = IncidentRepo(session)
    inc = Incident(
        machine_kind=body.machine_kind.value,
        machine_model=body.machine_model,
        symptom=body.symptom,
        root_cause=body.root_cause,
        fix=body.fix,
        page_refs=list(body.page_refs),
        duration_minutes=body.duration_minutes,
        promoted_to_corpus=body.promote,
        captured_by=body.captured_by,
        trust=SourceTrust.VETTED_EXPERT.value if body.promote else SourceTrust.FORUM.value,
        is_synthetic=False,
        embedding=vec,
    )
    await repo.add(inc)
    await session.commit()
    return IncidentOut(
        id=inc.id,
        machine_kind=inc.machine_kind,
        machine_model=inc.machine_model,
        symptom=inc.symptom,
        root_cause=inc.root_cause,
        fix=inc.fix,
        promoted_to_corpus=inc.promoted_to_corpus,
        captured_by=inc.captured_by,
        trust=inc.trust,
        is_synthetic=inc.is_synthetic,
    )


@router.get("/{incident_id}", response_model=IncidentOut)
async def get_incident(incident_id: UUID, session=DB) -> IncidentOut:
    inc = await session.get(Incident, incident_id)
    if inc is None:
        raise HTTPException(404, "incident not found")
    return IncidentOut(
        id=inc.id,
        machine_kind=inc.machine_kind,
        machine_model=inc.machine_model,
        symptom=inc.symptom,
        root_cause=inc.root_cause,
        fix=inc.fix,
        promoted_to_corpus=inc.promoted_to_corpus,
        captured_by=inc.captured_by,
        trust=inc.trust,
        is_synthetic=inc.is_synthetic,
    )


@router.get("", response_model=list[IncidentOut])
async def list_incidents(
    machine_kind: MachineKind | None = None,
    limit: int = 50,
    session=DB,
) -> list[IncidentOut]:
    repo = IncidentRepo(session)
    rows = await repo.list_recent(machine_kind.value if machine_kind else None, limit=limit)
    return [
        IncidentOut(
            id=r.id,
            machine_kind=r.machine_kind,
            machine_model=r.machine_model,
            symptom=r.symptom,
            root_cause=r.root_cause,
            fix=r.fix,
            promoted_to_corpus=r.promoted_to_corpus,
            captured_by=r.captured_by,
            trust=r.trust,
            is_synthetic=r.is_synthetic,
        )
        for r in rows
    ]
