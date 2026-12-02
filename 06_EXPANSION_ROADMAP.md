# 06 — Expansion Roadmap

Projections are labeled. No usage commitments are implied.

| Phase | Workload | AIsa APIs | Why it recurs |
|---|---|---|---|
| 1 (now) | Weekly AI-adoption scan: new organizations hiring AI roles outside engineering, plus changes in roles and leaders | Apollo search, enrich, job postings, people search; Brave news | Hiring signals change weekly. Re-scan only the deltas. |
| 2 | GEO visibility monitor: are SignalAF/SigRank named in AI answers and SERPs for category queries | DataForSEO SERP + AI summary | Search and AI-answer growth is a standing SignalAF goal. Measured weekly. |
| 3 | Benchmark context: for each tier-A organization, public AI usage signals (social, news) next to SigRank operator data | Brave news, social endpoints | Each new SigRank report needs fresh context. |
| 4 | Agent-run: same workflow over AIsa MCP inside Claude, so an operator can ask "who started hiring AI enablement roles this week?" | AIsa MCP | Interactive use on top of the scheduled job |

Sister products where the same pattern applies: Signomy (ecosystem intelligence), MO§ES (enterprise research), AQUA (institutional discovery). Each would reuse the same client, ledger and provenance model, with different discovery filters.

## Improvements found during the build
1. Filter on industry and headcount inside company search, to avoid paying to enrich organizations that are later discarded.
2. A unified schema (the "resource layer" on aisa.one) for job postings and people, so the classifier doesn't depend on Apollo's field names.
3. A usage API next to the per-call cost header, for reconciliation without the console.
