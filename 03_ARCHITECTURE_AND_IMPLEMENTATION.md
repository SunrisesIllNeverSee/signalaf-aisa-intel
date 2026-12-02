# 03 — Architecture and Implementation

```
            one AIsa key (Bearer)
                    │
 ┌──────────────────┼──────────────────────────────────────────┐
 │ 1 Discover   Apollo mixed_companies/search                  │
 │              filter: hiring for "AI enablement / adoption /  │
 │              transformation / generative AI / head of AI",   │
 │              500+ employees  → dedupe by domain/name        │
 │ 2 Hiring     Apollo organizations/{id}/job_postings         │
 │              → AI roles vs AI roles outside engineering      │
 │ 3 Leaders    Apollo mixed_people/api_search                 │
 │              → decision-maker TITLES only (no names/contacts)│
 │ 4 Evidence   Brave news/search "<org>" AI employees         │
 │ 5 Score      local, deterministic (labeled as inferred)     │
 └─────────────────────────────────────────────────────────────┘
        out/results.json · out/report.md · out/ledger.json · raw/
```

## Files
| Path | Role |
|---|---|
| `src/aisa_client.py` | REST client: Bearer auth, retries on 429/5xx with Retry-After, raw-response capture, budget ledger with a hard cap |
| `src/intel.py` | Pure logic: AI/engineering role classification, dedupe, fit score |
| `src/run.py` | Pipeline (`--probe` for one test call, `--limit N` for a run) |
| `src/report.py` | Renders `out/report.md` from results + ledger |
| `tests/test_intel.py` | Unit tests (classification, dedupe, scoring, budget cap) |

## Controls
- **Secrets:** key read from `.env` / `AISA_API_KEY`. `.env` is git-ignored, and the key is never logged.
- **Spend:** every call reserves its reference price first. The run stops before the cap (`AISA_CAP_USD`, default $6 of the $20). Failed calls are not counted as billed.
- **Provenance:** every record lists the AIsa endpoint and UTC time for each stage. Raw responses are kept in `raw/` (git-ignored; they hold personal data from Apollo).
- **Verified vs inferred:** `verified` holds API-returned values. `inferred` holds SignalAF's score and is labeled as such.
- **Privacy:** people search keeps only job titles. No names, emails or contact attempts.

## Run
```
cp .env.example .env   # add AISA_API_KEY
python3 -m pytest -q tests
python3 -m src.run --probe
python3 -m src.run --limit 20
python3 -m src.report
```
