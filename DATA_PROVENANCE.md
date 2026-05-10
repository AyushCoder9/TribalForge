# Data Provenance

TribalForge ingests sparse, real-world maintenance knowledge for research and demo purposes. This doc spells out where each row comes from, the licensing posture, and how citations preserve traceability back to the source.

## Source taxonomy

| Source                | Type           | Trust tier        | License posture                     |
|-----------------------|----------------|-------------------|-------------------------------------|
| Grundfos / KSB / Xylem / Wilo / Atlas Copco / Carrier service manuals | PDF | `oem` | Public vendor publication; non-commercial research use; attribution preserved |
| Haas / Fanuc / Siemens service manuals & alarm references             | PDF/HTML | `oem` | Public vendor publication; non-commercial research use; attribution preserved |
| OSHA Severe Injury Reports                                            | CSV | `regulator` | US government open data |
| HSE UK safety bulletins                                              | HTML/PDF | `regulator` | UK Crown copyright — research use |
| NASA Lessons Learned Information System                              | JSON | `regulator` | US government open data |
| Reddit r/Maintenance, r/Machinists, r/PLC, r/AskEngineers            | JSON | `forum` | Public posts via Reddit JSON listing; full URL preserved per row |
| PracticalMachinist / CNCZone (where scraped)                         | HTML | `forum` | Polite scrape, robots.txt respected, URL preserved per row |
| YouTube transcripts (veteran technician channels)                    | VTT | `forum` | Auto-captions, attribution to channel preserved |
| LLM-generated synthetic incidents (`scripts/synth_incidents.py`)     | JSON | `synth` | Always flagged `is_synthetic=true`; validated against a real chunk |

## How citations preserve provenance

- Every `chunks` row carries `source_url`, `trust`, `is_synthetic`, and a `content_hash`. Citation responses include these fields verbatim — the UI surfaces them on hover so the end user can verify against the original document.
- `documents.content_hash` lets a re-fetch detect content drift across versions.
- `eval_runs.git_sha` plus the run JSON's per-case `trace_id` tie a metric back to the exact reasoner output and the exact set of retrieved chunks used.

## Synthetic data hygiene

- Synthetic incidents are produced from a real manual chunk and then validated by a second LLM check (`scripts/synth_incidents.py`).
- They are stored with `is_synthetic=true` and `trust=synth`; the retrieval layer treats them as supporting evidence only, never as sole citation.
- Eval golden cases are never synthetic. They reference deterministic IDs you can audit.

## What we do NOT do

- We do not redistribute PDFs in the repo. The `data/raw/` tree is gitignored — re-running `make fetch-manuals` repopulates it from public URLs.
- We do not store login-walled or copyrighted content beyond research excerpts.
- We do not propagate user data captured at demo time to anywhere outside the local Postgres instance.

## Polite scraping

`scripts/common.PoliteClient` enforces a per-host minimum interval (default 1–2 seconds) and sends a clearly identified `User-Agent` with contact details. robots.txt is honoured by URL selection at script-author level — if a target later disallows access, that URL is dropped from `sources_manuals.yaml` / `fetch_forums.py`.

## If a vendor objects

Open an issue and the corresponding `sources_manuals.yaml` entry or scraper URL list is updated. The local raw cache is deletable; ingestion is idempotent so removal does not corrupt downstream tables.
