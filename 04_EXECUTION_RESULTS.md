# 04 — Execution Results

Final run: 2026-12-02, about 14:58 UTC. Full table: `out/report.md`. Machine-readable output: `out/results.json`.

## Headline
- **77** unique organizations discovered that are hiring for AI enablement, adoption or transformation roles. Apollo reports 474 matches for the first filter, and we read 2 pages per filter.
- **31** enriched. **11** were skipped as software/IT companies. **20** non-software organizations were fully profiled.
- **48** distinct AI roles *outside engineering* found in live job postings across those 20 organizations.
- Data completeness: industry, headcount, job postings, leader titles and candidate news are each present for **20/20**.
- **95/95** AIsa calls succeeded with 0 retries. Latency per call was 0.9–1.8 s, and the run took 117 s.

## Top 10 (ranked by fit score, then AI roles outside engineering)
| Org | Industry | Employees | AI roles outside eng. | Example roles (Apollo job postings) | Example leader titles (Apollo people search) |
|---|---|---|---|---|---|
| Deloitte | management consulting | 539,000 | 9 | Cyber Manager: AI Security | AI Transformation Leader |
| Dell Technologies | computer hardware | 97,000 | 9 | Senior Client Principal – AI Strategist | AI Transformation Director |
| McKinsey & Company | management consulting | 38,000 | 7 | Asset Leader – Optimus AI | AI Transformation Leader |
| Accenture | management consulting | 814,000 | 4 | Treasury Technology, AI & Digital Innovation Consultant | AI Transformation Director |
| NVIDIA | computer hardware | 42,000 | 3 | Sr. Product Manager, Internal AI and Employee Productivity | Director of AI |
| HSBC | financial services | 209,000 | 3 | AI Monitoring and Governance Manager; AI Migration Lead | AI Transformation Lead |
| Sanofi | pharmaceuticals | 77,000 | 3 | Associate Director, Patient Agentic Analytics | Chief Data AI & Transformation Officer |
| Pfizer | pharmaceuticals | 75,000 | 2 | Administrative Assistant, AI Acceleration | Commercial AI Transformation |
| The New York Times | newspapers | 6,000 | 2 | Manager, AI Strategy & Enablement | Director, Marketing and AI Operations |
| PepsiCo | food & beverages | 306,000 | 2 | Data & AI Enablement Analyst; AI Incident Response SME | Associate Director (Agentic AI) |

The rest of the 20 are Apple, Emirates, Samsung Electronics, Anthropic, EY, PwC, JPMorganChase, Walt Disney, Schneider Electric and Citi.

## What the data says for SignalAF
AI work is moving into business functions: governance (HSBC), commercial (Pfizer, NYT), customer care (NYT), treasury (Accenture), patient analytics (Sanofi) and even administrative roles ("Administrative Assistant, AI Acceleration" at Pfizer). Each of these organizations has named AI-transformation leaders. They are the buyers for SignalAF's team-level AI operating benchmarks.

## Verification performed
- **Spot-checked** HSBC and Sanofi against the raw responses in `raw/`.
- **Found and fixed:** the same posting listed in several locations inflated the counts. Titles are now deduplicated, with a test added (`test_duplicate_posting_titles_count_once`). Deloitte went from 15 to 9 and HSBC from 10 to 3.
- **Found, labeled and not fixed:** the news match (org name plus an AI term) lets in loosely related articles, such as an HSBC cost-cutting story. News is reported as *candidate* evidence, not verified.
- **Cost** verified on every call from AIsa's `x-aisa-customer-cost-micros-usd` response header. Reconciled with the console: the balance went from $21.00 to $17.3533 ($3.6467), matching the header total exactly.

## Limitations
- The fit score saturates: 18 of 20 are tier A, because discovery already selects AI hirers. Ranking is more useful than tier.
- Apollo's industry labels put Dell, NVIDIA, Apple, Samsung and Anthropic outside "software", but they are tech companies. A stricter filter would replace them with more non-tech organizations.
- Job postings are capped at 100 per organization (one page).
- Large enterprises dominate page 1–2 of discovery. Filtering by size band or geography would surface mid-market organizations.
