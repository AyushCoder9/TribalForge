import type {
  AgentSpan,
  Citation,
  DiagnoseRequest,
  DiagnoseResponse,
  EvalRun,
  StreamEvent,
  TraceDag,
} from "./types";

const TRACE_ID = "trc_a4f29c8e";
const DIAG_ID = "dx_71b2d04";

export const MOCK_CITATIONS: Citation[] = [
  {
    id: "cite-1",
    title: "Grundfos CR/CRI/CRN Service Manual — Vertical Multi-Stage Centrifugal Pumps",
    vendor: "Grundfos",
    section: "§4.3 NPSH and cavitation",
    page: 38,
    trust: "oem",
    snippet:
      "Cavitation occurs when local static pressure at the inducer falls below the vapour pressure of the pumped fluid. NPSH-available margin should exceed NPSH-required by at least 0.5 m at design flow.",
    highlighted: ["NPSH", "cavitation", "inducer", "vapour pressure"],
  },
  {
    id: "cite-2",
    title: "OSHA Technical Manual — Section IV, Chapter 5: Pumps & Compressors",
    vendor: "OSHA",
    section: "Ch.5 §III.B",
    page: 12,
    trust: "regulator",
    snippet:
      "Persistent cavitation pitting on the impeller leading edge is a documented precursor to catastrophic seal failure; observed in 38% of investigated centrifugal pump incidents in the 2018 dataset.",
    highlighted: ["cavitation pitting", "impeller leading edge", "seal failure"],
  },
  {
    id: "cite-3",
    title: "Captured tribal note — North Sea Platform 7, 2022",
    vendor: "Vetted Expert (J. Halvorsen)",
    section: "Incident #INC-2204-09",
    page: null,
    trust: "vetted_expert",
    snippet:
      "On CR15 units we always check suction strainer first when knocking starts above 60% BEP. Saw eleven of these in fifteen years. Eight were strainer fouling, two were inducer wear, one was a real cavitation event from a closed valve upstream.",
    highlighted: ["suction strainer", "knocking", "BEP", "inducer wear"],
  },
  {
    id: "cite-4",
    title: "r/PracticalMachinist — \"CR15 vibrating + popping noise\"",
    vendor: "Forum thread (37 replies)",
    section: "Top-rated reply by /u/maint_supervisor",
    page: null,
    trust: "forum",
    snippet:
      "Sounds exactly like cavitation. Pull the suction strainer, check for blockage, verify NPSHa against the curve. If you've recently changed liquid temperature you may have walked off the curve.",
    highlighted: ["cavitation", "suction strainer", "NPSHa"],
  },
];

export const MOCK_SPANS: AgentSpan[] = [
  {
    id: "s1",
    parent_id: null,
    kind: "plan",
    name: "plan",
    status: "ok",
    duration_ms: 421,
    started_at: "2026-05-21T10:14:02.001Z",
    attrs: { model: "fast-planner", temperature: 0.0, route: "diagnose" },
    tokens_in: 614,
    tokens_out: 142,
    cost_usd: 0.0009,
  },
  {
    id: "s2",
    parent_id: null,
    kind: "retrieve",
    name: "retrieve",
    status: "ok",
    duration_ms: 1213,
    started_at: "2026-05-21T10:14:02.430Z",
    attrs: { k: 50, machine_kind: "pump" },
    tokens_in: 0,
    tokens_out: 0,
    cost_usd: 0.0002,
  },
  {
    id: "s2a",
    parent_id: "s2",
    kind: "bm25",
    name: "bm25",
    status: "ok",
    duration_ms: 184,
    started_at: "2026-05-21T10:14:02.450Z",
    attrs: { hits: 87, top_score: 14.3 },
    tokens_in: 0,
    tokens_out: 0,
    cost_usd: 0,
  },
  {
    id: "s2b",
    parent_id: "s2",
    kind: "dense",
    name: "dense",
    status: "ok",
    duration_ms: 612,
    started_at: "2026-05-21T10:14:02.640Z",
    attrs: { hits: 50, index: "hnsw", cosine: 0.84 },
    tokens_in: 0,
    tokens_out: 0,
    cost_usd: 0,
  },
  {
    id: "s2c",
    parent_id: "s2",
    kind: "rrf-fuse",
    name: "rrf-fuse",
    status: "ok",
    duration_ms: 21,
    started_at: "2026-05-21T10:14:03.260Z",
    attrs: { k: 60, fused: 50 },
    tokens_in: 0,
    tokens_out: 0,
    cost_usd: 0,
  },
  {
    id: "s3",
    parent_id: null,
    kind: "rerank",
    name: "rerank",
    status: "ok",
    duration_ms: 882,
    started_at: "2026-05-21T10:14:03.650Z",
    attrs: { model: "cross-encoder", top_k: 8 },
    tokens_in: 0,
    tokens_out: 0,
    cost_usd: 0.0001,
  },
  {
    id: "s4",
    parent_id: null,
    kind: "reason",
    name: "reason",
    status: "ok",
    duration_ms: 3041,
    started_at: "2026-05-21T10:14:04.540Z",
    attrs: { model: "reasoner", json_mode: true, citations: 4 },
    tokens_in: 3987,
    tokens_out: 612,
    cost_usd: 0.0271,
  },
  {
    id: "s5",
    parent_id: null,
    kind: "verify",
    name: "verify",
    status: "ok",
    duration_ms: 311,
    started_at: "2026-05-21T10:14:07.590Z",
    attrs: {
      model: "fast-planner",
      hallucination: false,
      safety_pass: true,
    },
    tokens_in: 821,
    tokens_out: 41,
    cost_usd: 0.0014,
  },
];

export const MOCK_DIAGNOSIS: DiagnoseResponse = {
  trace_id: TRACE_ID,
  diagnosis_id: DIAG_ID,
  root_cause:
    "Suction-side cavitation driven by NPSH-available falling below NPSH-required at the inducer. Most likely upstream cause: partial suction strainer fouling, given the audible knocking signature and recent operating envelope.",
  confidence: 0.82,
  recommended_actions: [
    "Stop the pump. Do not continue operating in cavitating regime — leading-edge erosion and mechanical seal failure follow within hours.",
    "Inspect and clean the suction strainer. Document differential pressure before/after.",
    "Verify NPSH-available against the pump curve at the current liquid temperature.",
    "Borescope the inducer for pitting; if present, escalate to OEM-spec impeller replacement.",
    "Re-baseline vibration after restart; compare to ISO 10816-7 class II thresholds.",
  ],
  citations: MOCK_CITATIONS,
  safety_notes: [
    "Lockout/tagout required before strainer removal — see plant SOP PMP-LOTO-04.",
    "Pressurised fluid may be hot. Allow loop to drop below 40°C before disassembly.",
  ],
  cost_usd: 0.0297,
  duration_ms: 5868,
};

const SPAN_DELAYS: Record<string, number> = {
  s1: 0,
  s2: 420,
  s2a: 470,
  s2b: 650,
  s2c: 1270,
  s3: 1640,
  s4: 2520,
  s5: 5560,
};

export async function* mockStream(
  req: DiagnoseRequest,
  { speed = 1 }: { speed?: number } = {},
): AsyncGenerator<StreamEvent> {
  yield { event: "started", symptom: req.symptom };

  const start = performance.now();
  for (const span of MOCK_SPANS) {
    const target = SPAN_DELAYS[span.id] ?? 0;
    const elapsed = performance.now() - start;
    const wait = Math.max(0, target / speed - elapsed);
    await new Promise((r) => setTimeout(r, wait));
    yield { event: "span", span };
  }

  await new Promise((r) => setTimeout(r, 280 / speed));
  yield { event: "final", payload: MOCK_DIAGNOSIS };
}

export const MOCK_TRACE: TraceDag = {
  trace_id: TRACE_ID,
  query: "CR15 vertical multi-stage pump — knocking + vibration above 60% BEP",
  diagnosis_id: DIAG_ID,
  nodes: MOCK_SPANS,
  total_duration_ms: MOCK_SPANS.reduce((s, x) => s + x.duration_ms, 0),
  total_tokens: MOCK_SPANS.reduce((s, x) => s + x.tokens_in + x.tokens_out, 0),
  total_cost_usd: MOCK_SPANS.reduce((s, x) => s + x.cost_usd, 0),
};

function isoDaysAgo(d: number) {
  return new Date(Date.now() - d * 864e5).toISOString();
}

export const MOCK_EVAL_RUNS: EvalRun[] = [
  {
    id: "ev_1",
    suite: "golden",
    git_sha: "a4e2c91",
    model_reasoner: "reasoner",
    model_fast: "fast-planner",
    started_at: isoDaysAgo(0),
    finished_at: isoDaysAgo(0),
    metrics: {
      "recall@5": 0.871,
      citation_precision: 0.842,
      diagnosis_accuracy: 0.788,
      hallucination_rate: 0.031,
      p95_latency_ms: 6210,
      mean_cost_usd: 0.0312,
    },
    passed: true,
  },
  {
    id: "ev_2",
    suite: "golden",
    git_sha: "f01dd23",
    model_reasoner: "reasoner",
    model_fast: "fast-planner",
    started_at: isoDaysAgo(1),
    finished_at: isoDaysAgo(1),
    metrics: {
      "recall@5": 0.864,
      citation_precision: 0.835,
      diagnosis_accuracy: 0.782,
      hallucination_rate: 0.027,
      p95_latency_ms: 6420,
      mean_cost_usd: 0.0341,
    },
    passed: true,
  },
  {
    id: "ev_3",
    suite: "golden",
    git_sha: "9c7b41a",
    model_reasoner: "reasoner",
    model_fast: "fast-planner",
    started_at: isoDaysAgo(2),
    finished_at: isoDaysAgo(2),
    metrics: {
      "recall@5": 0.852,
      citation_precision: 0.820,
      diagnosis_accuracy: 0.751,
      hallucination_rate: 0.044,
      p95_latency_ms: 6890,
      mean_cost_usd: 0.0355,
    },
    passed: true,
  },
  {
    id: "ev_4",
    suite: "golden",
    git_sha: "b0a1129",
    model_reasoner: "reasoner",
    model_fast: "fast-planner",
    started_at: isoDaysAgo(3),
    finished_at: isoDaysAgo(3),
    metrics: {
      "recall@5": 0.812,
      citation_precision: 0.791,
      diagnosis_accuracy: 0.722,
      hallucination_rate: 0.061,
      p95_latency_ms: 7820,
      mean_cost_usd: 0.0402,
    },
    passed: false,
  },
  {
    id: "ev_5",
    suite: "golden",
    git_sha: "4e9aa20",
    model_reasoner: "reasoner",
    model_fast: "fast-planner",
    started_at: isoDaysAgo(4),
    finished_at: isoDaysAgo(4),
    metrics: {
      "recall@5": 0.857,
      citation_precision: 0.828,
      diagnosis_accuracy: 0.764,
      hallucination_rate: 0.039,
      p95_latency_ms: 6620,
      mean_cost_usd: 0.0348,
    },
    passed: true,
  },
  {
    id: "ev_6",
    suite: "golden",
    git_sha: "21fbb70",
    model_reasoner: "reasoner",
    model_fast: "fast-planner",
    started_at: isoDaysAgo(5),
    finished_at: isoDaysAgo(5),
    metrics: {
      "recall@5": 0.844,
      citation_precision: 0.815,
      diagnosis_accuracy: 0.748,
      hallucination_rate: 0.041,
      p95_latency_ms: 6740,
      mean_cost_usd: 0.0361,
    },
    passed: true,
  },
  {
    id: "ev_7",
    suite: "golden",
    git_sha: "0ce8341",
    model_reasoner: "reasoner",
    model_fast: "fast-planner",
    started_at: isoDaysAgo(6),
    finished_at: isoDaysAgo(6),
    metrics: {
      "recall@5": 0.838,
      citation_precision: 0.811,
      diagnosis_accuracy: 0.741,
      hallucination_rate: 0.046,
      p95_latency_ms: 6900,
      mean_cost_usd: 0.0359,
    },
    passed: true,
  },
];
