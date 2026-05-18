export type TrustTier = "oem" | "regulator" | "vetted_expert" | "forum" | "synth";
export type MachineKind = "pump" | "compressor" | "motor" | "turbine" | "generator" | "other";

export type SpanKind =
  | "plan"
  | "retrieve"
  | "bm25"
  | "dense"
  | "rrf-fuse"
  | "rerank"
  | "reason"
  | "verify";

export type SpanStatus = "ok" | "error" | "running" | "pending";

export interface Citation {
  id: string;
  title: string;
  vendor: string;
  section: string;
  page: number | null;
  trust: TrustTier;
  snippet: string;
  highlighted: string[];
}

export interface AgentSpan {
  id: string;
  parent_id: string | null;
  kind: SpanKind;
  name: string;
  status: SpanStatus;
  duration_ms: number;
  started_at: string;
  attrs: Record<string, string | number | boolean>;
  tokens_in: number;
  tokens_out: number;
  cost_usd: number;
}

export interface DiagnoseRequest {
  symptom: string;
  machine_kind?: MachineKind;
  machine_model?: string;
  context?: string;
}

export interface DiagnoseResponse {
  trace_id: string;
  diagnosis_id: string;
  root_cause: string;
  confidence: number;
  recommended_actions: string[];
  citations: Citation[];
  safety_notes: string[];
  cost_usd: number;
  duration_ms: number;
}

export interface TraceDag {
  trace_id: string;
  query: string;
  diagnosis_id: string;
  nodes: AgentSpan[];
  total_duration_ms: number;
  total_tokens: number;
  total_cost_usd: number;
}

export interface EvalRun {
  id: string;
  suite: string;
  git_sha: string | null;
  model_reasoner: string;
  model_fast: string;
  started_at: string;
  finished_at: string | null;
  metrics: {
    "recall@5": number;
    citation_precision: number;
    diagnosis_accuracy: number;
    hallucination_rate: number;
    p95_latency_ms: number;
    mean_cost_usd: number;
  };
  passed: boolean;
}

export type StreamEvent =
  | { event: "started"; symptom: string }
  | { event: "span"; span: AgentSpan }
  | { event: "final"; payload: DiagnoseResponse }
  | { event: "error"; message: string };
