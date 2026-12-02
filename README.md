# signalaf-intel: AI-adoption intelligence on AIsa

An MCP server and CLI that find organizations bringing AI into everyday work **outside engineering**.
Built by SignalAF (SigRank) for the AIsa Ignition Program. All data comes through one AIsa key:

| Step | AIsa API (provider) | Price |
|---|---|---|
| Discover orgs hiring AI-adoption roles | Apollo company search | $0.01975 |
| Industry and headcount | Apollo organization enrich | $0.01975 |
| AI roles inside vs outside engineering | Apollo job postings | $0.01975 |
| AI-leader job titles (titles only) | Apollo people search | $0.012 |
| Candidate news | Brave news search | $0.005 |

## MCP tools
- `estimate_cost(limit)`: free quote before spending
- `profile_org(domain, budget_usd)`: one organization, about $0.057
- `scan_ai_adoption(budget_usd, limit, focus, include_software)`: discover and profile, stops at budget
- prompt `find_ai_adoption_buyers`: guided workflow (asks 2-3 questions, quotes cost, cites sources)

Every result carries the AIsa endpoint and UTC retrieval time for each field, keeps verified API values
separate from the inferred fit score, and reports actual spend from AIsa's `x-aisa-customer-cost-micros-usd` header.

## Use it
```
pip install -r requirements.txt
cp .env.example .env                 # AISA_API_KEY=...
python3 -m pytest -q tests           # 14 tests, no network
# Claude Code:
claude mcp add signalaf-intel -e AISA_API_KEY=$AISA_API_KEY -- python3 -m src.mcp_server
# batch CLI:
python3 -m src.run --limit 20 && python3 -m src.report
```

## Results (2 Dec 2026)
20 non-software organizations profiled, 48 AI roles outside engineering found, 95/95 calls succeeded,
$1.43 for the run ($0.07 per org). See `out/report.md` and `04_EXECUTION_RESULTS.md`.
Submission summary: `07_AISA_SUBMISSION.md`.
