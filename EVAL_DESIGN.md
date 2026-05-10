# Eval Design

Evals are the moat. They turn a glossy demo into something the founders can trust ship.

## Golden suite

- `data/golden/eval_set_v1.jsonl` — hand-curated cases, JSON Lines.
- Each row is an `EvalCase` (see `packages/shared/src/shared/schemas.py`):

```json
{
  "id": "g_001",
  "machine_kind": "pump",
  "machine_model": "Grundfos CR 45",
  "symptom_query": "Pump generating gravel-like noise on suction side...",
  "expected_root_cause": "Cavitation due to insufficient NPSH; ...",
  "acceptable_alt_causes": ["air entrainment", "worn impeller wear ring"],
  "must_cite_doc_ids": ["..."],
  "reasoning_steps_min": ["check NPSH available", "inspect suction strainer"],
  "difficulty": "medium",
  "source": "hand-crafted"
}
```

Starting set ships with 20 cases across pumps / CNC / compressor / HVAC / motors / gearboxes. Target is 80 cases for v1.

## Metrics

| Metric                       | How computed                                                   | Gate     |
|------------------------------|----------------------------------------------------------------|----------|
| `retrieval_recall_at_5`      | fraction of `must_cite_doc_ids` that appear in top-5 retrieved | ≥ 0.85   |
| `citation_precision`         | LLM judge per-citation supports/no-support check               | ≥ 0.80   |
| `diagnosis_accuracy`         | LLM judge weighted (0.6 root cause + 0.2 steps + 0.2 safety)   | ≥ 0.75   |
| `hallucination_rate`         | verifier or judge flagged                                      | ≤ 0.05   |
| `p95_latency_ms`             | end-to-end /diagnose                                           | ≤ 8000   |
| `mean_cost_usd`              | per-case sum of Anthropic token cost                           | ≤ 0.04   |

Plus regression budget per metric (drop > N from baseline → fail).

## Runner

`uv run python -m evalkit.cli run --suite golden --api http://localhost:8000 --gates`

- Hits `/diagnose` for each case with concurrency.
- Scores via `evalkit/metrics/*` (deterministic) and `evalkit/judge.py` (LLM judge, pinned model + strict-JSON rubric).
- Writes one full result JSON to `data/eval_runs/<ts>-<uuid>.json` + `latest.json`.

## CI gate

`.github/workflows/eval-gate.yml`

- Boots a `pgvector/pgvector:pg16` + `redis:7` services.
- Runs migrations.
- Boots the API.
- Runs `evalkit.cli run --gates` with the PR's golden set.
- Uploads the run JSON as an artifact for inspection.
- Optional baseline path enables regression diffs vs main.

## Nightly drift

`.github/workflows/drift.yml`

- Runs at 21:00 UTC daily (02:30 IST).
- Same flow, no gating. Uploads run artifact for trend tracking.
- The `/evals/history` endpoint surfaces recent runs to whatever dashboard you wire up next.

## Adding cases

1. Write the case to `data/golden/eval_set_v1.jsonl`.
2. Validate locally: `make golden`.
3. Ensure citations target real ingested documents (fill `must_cite_doc_ids`).
4. Open PR — eval-gate will rerun against the new suite.

## Why this design

- **LLM judges are pinned** to a specific model + strict JSON rubrics — repeatable scoring without humans on the critical path.
- **Trust tiers + verifier** mean that a clever LLM cannot game accuracy by hallucinating plausible citations; the verifier catches inline `[^N]` mismatches deterministically.
- **Cost + latency gates** keep performance from quietly drifting under prompt expansion.
- **Regression budgets** prevent overfitting a single metric: any silent slide of more than N (per metric) fails the build, not just absolute floor violations.
