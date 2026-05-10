from enum import StrEnum


class MachineKind(StrEnum):
    PUMP = "pump"
    CNC = "cnc"
    HVAC = "hvac"
    COMPRESSOR = "compressor"
    MOTOR = "motor"
    GEARBOX = "gearbox"
    UNKNOWN = "unknown"


class DocumentKind(StrEnum):
    OEM_MANUAL = "oem_manual"
    SERVICE_BULLETIN = "service_bulletin"
    INCIDENT_LOG = "incident_log"
    TRIBAL_NOTE = "tribal_note"
    FAILURE_REPORT = "failure_report"
    FORUM_THREAD = "forum_thread"
    SYNTH_INCIDENT = "synth_incident"


class SourceTrust(StrEnum):
    """Trust tier — used when ranking citations and gating answers."""

    OEM = "oem"           # vendor-authored, highest authority
    REGULATOR = "regulator"   # OSHA / HSE / NTSB / NASA
    VETTED_EXPERT = "vetted_expert"  # captured tribal, signed off
    FORUM = "forum"       # public forum, accepted answer
    SYNTH = "synth"       # LLM-generated; never sole citation


class AgentStepKind(StrEnum):
    PLAN = "plan"
    RETRIEVE = "retrieve"
    RERANK = "rerank"
    REASON = "reason"
    VERIFY = "verify"
    TOOL_CALL = "tool_call"
    ERROR = "error"


class SpanStatus(StrEnum):
    OK = "ok"
    ERROR = "error"
    SKIPPED = "skipped"


class DiagnosisConfidence(StrEnum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    UNKNOWN = "unknown"
