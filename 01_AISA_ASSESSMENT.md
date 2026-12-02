# 01 — AIsa Assessment

Sources read 2026-12-02 (14:40 UTC): aisa.one, aisa.one/docs (guides, llms.txt), and the published OpenAPI contract (aisa.one/openapi.json, saved in `docs/openapi.json`).

## What AIsa is
A single gateway for AI agents and developers. One API key (or one MCP endpoint, `https://mcp.aisa.one/mcp`, with OAuth) reaches LLMs plus pay-per-call data APIs. Billing comes from one prepaid balance, with per-key spending limits.

## Measured surface (from the OpenAPI contract)
| Item | Value |
|---|---|
| Documented paths | 1,970 |
| Base URLs | `api.aisa.one/apis/v1`, `/apis/v2`, `/v1`, `/v1beta` |
| Auth | `Authorization: Bearer <AIsa key>` on every data API; OAuth for MCP |
| Pricing metadata | Every operation carries `x-aisa-pricing` (cost contract, reference USD per request) |
| Domains | Commerce, social, search & SEO, company & people, jobs, market data, research/web, travel, models |

## Capabilities relevant to SignalAF
| Need | AIsa endpoint (provider) | Reference price / request |
|---|---|---|
| Company discovery by hiring signal | `apollo/mixed_companies/search` (Apollo) | $0.01975 |
| Company enrichment | `apollo/organizations/enrich` (Apollo), `akta/company/enrichment` (Akta) | $0.01975 / ~$0.80 |
| Job postings per company | `apollo/organizations/{id}/job_postings` (Apollo) | $0.01975 |
| Decision-maker roles | `apollo/mixed_people/api_search` (Apollo) | $0.012 |
| Public evidence | `brave/news/search` (Brave), `apollo/news_articles/search` | $0.005 / $0.01975 |
| SEO / GEO | `dataforseo/*` (Google/Bing SERP, AI summary) | varies |

## Differentiators observed
- **One key, several upstream vendors.** Apollo, Brave, Akta and DataForSEO are reachable without four contracts, four keys or four billing relationships.
- **Machine-readable pricing in the contract.** An agent can budget before it calls. We used these reference prices for our hard spending cap.
- **Per-key spend limits.** This is a real safety control for agent workloads.
- **MCP plus REST on the same account.** The same workflow can run in Claude/ChatGPT interactively or as a scheduled script.

## Limitations observed
- Some operations are listed but `disabled` (for example `anthropic-websearch/search`).
- Reference prices are estimates (`estimate_source: profile_seed`). Actual billed amounts come from the console, so our costs are labeled as estimates unless the console confirms them.
- Upstream schemas pass through (Apollo's field names, not a single AIsa schema) on the Direct APIs we used. The homepage describes a unified "resource layer" schema, but we built on the Direct APIs because their contracts were published and priced.
