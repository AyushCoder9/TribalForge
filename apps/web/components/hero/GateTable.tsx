const GATES = [
  { metric: "Retrieval recall@5", actual: "0.871", gate: "≥ 0.85", pass: true },
  { metric: "Citation precision", actual: "0.842", gate: "≥ 0.80", pass: true },
  { metric: "Diagnosis accuracy", actual: "0.788", gate: "≥ 0.75", pass: true },
  { metric: "Hallucination rate", actual: "0.031", gate: "≤ 0.05", pass: true },
  { metric: "p95 end-to-end latency", actual: "6.2s", gate: "≤ 8.0s", pass: true },
  { metric: "Cost per query", actual: "$0.031", gate: "≤ $0.04", pass: true },
];

export function GateTable() {
  return (
    <div className="overflow-hidden rounded-lg border border-line bg-surface shadow-card">
      <div className="flex items-center justify-between border-b border-line px-5 py-3 text-sm">
        <span className="text-muted">Golden suite · n = 80</span>
        <span className="font-medium text-success">All gates passing</span>
      </div>
      <table className="w-full text-sm">
        <thead className="text-left text-xs uppercase tracking-wide text-muted">
          <tr className="border-b border-line">
            <th className="px-5 py-2.5 font-medium">#</th>
            <th className="px-5 py-2.5 font-medium">Metric</th>
            <th className="px-5 py-2.5 font-medium">Actual</th>
            <th className="px-5 py-2.5 font-medium">Threshold</th>
            <th className="px-5 py-2.5 font-medium text-right">Status</th>
          </tr>
        </thead>
        <tbody>
          {GATES.map((g, i) => (
            <tr
              key={g.metric}
              className="border-b border-line2 last:border-b-0 hover:bg-bg"
            >
              <td className="px-5 py-2.5 text-muted">
                {String(i + 1).padStart(2, "0")}
              </td>
              <td className="px-5 py-2.5 text-ink">{g.metric}</td>
              <td className="px-5 py-2.5 font-medium text-ink">{g.actual}</td>
              <td className="px-5 py-2.5 text-muted">{g.gate}</td>
              <td
                className={`px-5 py-2.5 text-right text-xs font-medium ${g.pass ? "text-success" : "text-danger"}`}
              >
                {g.pass ? "PASS" : "FAIL"}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
