# 05 — API Usage and Costs

All amounts are **actual billed cost** read from AIsa's `x-aisa-customer-cost-micros-usd` response header on each call. They matched the OpenAPI reference prices exactly.

## Session total
| Run | Calls | Succeeded | Billed | Wall time |
|---|---|---|---|---|
| Probe (auth check) | 1 | 1 | $0.020 | 2 s |
| Run 1 (no enrichment; showed the gap) | 62 | 62 | $0.775 | 75 s |
| Run 2 (with enrichment) | 95 | 95 | $1.426 | 125 s |
| Final run (title dedupe fix) | 95 | 95 | $1.426 | 117 s |
| **Total** | **253** | **253** | **$3.65** | |

$20 credit (console showed $21.00 balance incl. trial). Code-level hard cap: $6 per run. A per-key limit of $20 was requested on the key. **Remaining: $17.35, confirmed in the AIsa console ($21.00 → $17.3533 = $3.6467 spent, matching the header total).**

## Final run by endpoint
| AIsa endpoint (provider) | Calls | Unit price | Spend |
|---|---|---|---|
| apollo/mixed_companies/search (Apollo) | 4 | $0.01975 | $0.079 |
| apollo/organizations/enrich (Apollo) | 31 | $0.01975 | $0.612 |
| apollo/organizations/{id}/job_postings (Apollo) | 20 | $0.01975 | $0.395 |
| apollo/mixed_people/api_search (Apollo) | 20 | $0.012 | $0.240 |
| brave/news/search (Brave) | 20 | $0.005 | $0.100 |
| **Total** | **95** | | **$1.426** |

## Unit economics
- **$0.071 per fully profiled organization** ($1.426 / 20).
- **$0.030 per AI role outside engineering found** ($1.426 / 48).
- Biggest cost line: enrichment of organizations later filtered out (11 × $0.01975 = $0.22). Filtering on industry before enrichment, if the search supported it, would cut this.
- Projected (not measured): a weekly scan of 100 organizations is about $7, or about $30/month.
