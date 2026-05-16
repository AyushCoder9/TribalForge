#!/usr/bin/env bash
# End-to-end smoke test:
# 1. Ingest reddit forum posts into incidents table.
# 2. Boot API on :8000.
# 3. Wait for /healthz.
# 4. Curl /diagnose with a sample symptom.
# 5. Curl /trace/{id}.
# 6. Run eval on 5 golden cases.
# 7. Tear down API.
#
# Requires:
# - DATABASE_URL + REDIS_URL reachable (defaults pg15 localhost)
# - GROQ_API_KEY + GEMINI_API_KEY in .env
# - 19 manuals already ingested (chunks table populated)

set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."
ROOT="$(pwd)"
export PATH="$HOME/Library/Python/3.14/bin:$PATH"

# Load .env
set -a
[ -f .env ] && source .env
set +a

export OTEL_EXPORTER_OTLP_ENDPOINT=""
export PYTHONPATH="$ROOT/apps:$ROOT/packages/shared/src:$ROOT/packages/tracelib/src:$ROOT/packages/evalkit/src:${PYTHONPATH:-}"

echo "=== 1/6 ingest reddit incidents ==="
uv run python -m scripts.ingest_forum_incidents 2>&1 | tail -20

echo ""
echo "=== 2/6 boot API ==="
uv run uvicorn apps.api.main:app --host 0.0.0.0 --port 8000 > /tmp/tribalforge_api.log 2>&1 &
API_PID=$!
trap "kill $API_PID 2>/dev/null || true" EXIT

echo "  pid=$API_PID, waiting for /healthz..."
for i in {1..60}; do
  code=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:8000/healthz 2>/dev/null || echo "000")
  if [[ "$code" == "200" ]]; then
    echo "  API live (took ${i}s)"
    break
  fi
  sleep 1
done

echo ""
echo "=== 3/6 GET /healthz ==="
curl -fsS http://localhost:8000/healthz | python3 -m json.tool

echo ""
echo "=== 4/6 POST /diagnose (Grundfos CR pump cavitation) ==="
DIAG=$(curl -fsS -X POST http://localhost:8000/diagnose \
  -H "Content-Type: application/json" \
  -d '{
    "machine_kind": "pump",
    "machine_model": "Grundfos CR 45",
    "symptom": "Pump generating gravel-like noise on suction side, discharge pressure stable, motor amps normal",
    "context": null,
    "stream": false
  }')
echo "$DIAG" | python3 -m json.tool | head -60

TRACE_ID=$(echo "$DIAG" | python3 -c "import sys,json; print(json.loads(sys.stdin.read())['trace_id'])")
echo ""
echo "  trace_id = $TRACE_ID"

echo ""
echo "=== 5/6 GET /trace/$TRACE_ID ==="
curl -fsS "http://localhost:8000/trace/$TRACE_ID" | python3 -m json.tool | head -80

echo ""
echo "=== 6/6 eval (first 5 golden cases) ==="
head -5 data/golden/eval_set_v1.jsonl > /tmp/golden_smoke.jsonl
uv run python -m evalkit.cli run \
  --suite smoke \
  --api http://localhost:8000 \
  --golden /tmp/golden_smoke.jsonl \
  --concurrency 2 2>&1 | tail -25

echo ""
echo "=== smoke done ==="
