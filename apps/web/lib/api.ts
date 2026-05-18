import type {
  DiagnoseRequest,
  DiagnoseResponse,
  EvalRun,
  StreamEvent,
  TraceDag,
} from "./types";
import {
  MOCK_DIAGNOSIS,
  MOCK_EVAL_RUNS,
  MOCK_TRACE,
  mockStream,
} from "./mocks";

const USE_MOCK = process.env.NEXT_PUBLIC_USE_MOCK !== "false";
const API_BASE = process.env.NEXT_PUBLIC_API_BASE || "http://localhost:8000";

export async function diagnose(req: DiagnoseRequest): Promise<DiagnoseResponse> {
  if (USE_MOCK) {
    await new Promise((r) => setTimeout(r, 600));
    return { ...MOCK_DIAGNOSIS };
  }
  const res = await fetch(`${API_BASE}/diagnose`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(req),
  });
  if (!res.ok) throw new Error(`diagnose failed: ${res.status}`);
  return res.json();
}

export async function* streamDiagnose(
  req: DiagnoseRequest,
): AsyncGenerator<StreamEvent> {
  if (USE_MOCK) {
    for await (const ev of mockStream(req)) yield ev;
    return;
  }

  const res = await fetch(`${API_BASE}/diagnose/stream`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(req),
  });
  if (!res.body) throw new Error("no body");
  const reader = res.body.getReader();
  const dec = new TextDecoder();
  let buf = "";
  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buf += dec.decode(value, { stream: true });
    let nl;
    while ((nl = buf.indexOf("\n\n")) >= 0) {
      const chunk = buf.slice(0, nl);
      buf = buf.slice(nl + 2);
      if (chunk.startsWith("data: ")) {
        try {
          yield JSON.parse(chunk.slice(6));
        } catch {
          // skip bad frame
        }
      }
    }
  }
}

export async function getTrace(id: string): Promise<TraceDag> {
  if (USE_MOCK) {
    await new Promise((r) => setTimeout(r, 200));
    return { ...MOCK_TRACE, trace_id: id };
  }
  const res = await fetch(`${API_BASE}/trace/${id}`);
  if (!res.ok) throw new Error(`trace failed: ${res.status}`);
  return res.json();
}

export async function getEvals(): Promise<EvalRun[]> {
  if (USE_MOCK) {
    await new Promise((r) => setTimeout(r, 200));
    return MOCK_EVAL_RUNS;
  }
  const res = await fetch(`${API_BASE}/eval/history?suite=golden&limit=30`);
  if (!res.ok) throw new Error(`evals failed: ${res.status}`);
  return res.json();
}
