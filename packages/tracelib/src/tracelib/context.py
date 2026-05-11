from contextvars import ContextVar
from uuid import UUID

_trace_id_var: ContextVar[UUID | None] = ContextVar("trace_id", default=None)


def set_trace_id(trace_id: UUID) -> None:
    _trace_id_var.set(trace_id)


def current_trace_id() -> UUID | None:
    return _trace_id_var.get()
