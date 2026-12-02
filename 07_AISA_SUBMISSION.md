# SigRank × AIsa: finding where AI is entering the workforce

## What we built
**signalaf-intel** is an MCP server and CLI on AIsa. Its tools are `estimate_cost` (free quote), `profile_org(domain)` (~$0.057) and `scan_ai_adoption(budget_usd, limit)`. Code: https://github.com/SunrisesIllNeverSee/signalaf-aisa-intel. Live MCP check: `profile_org("unilever.com")` returned 4 calls for $0.0565.

## 1. Business need
SignalAF (SigRank) publishes benchmarks of how people actually operate AI, measured from real usage. Our buyers are organizations putting AI into everyday work **outside engineering**: finance, HR, legal, commercial, operations. Until now we found them by hand, through news and LinkedIn browsing. That doesn't scale, and it leaves no evidence trail.

## 2. How we used AIsa
One AIsa key, five data APIs from two providers, chained into one pipeline:

| Step | AIsa API | What it gave us |
|---|---|---|
| Discover | Apollo company search (filtered by job titles like "AI enablement", "AI transformation", "head of AI") | 77 organizations actively hiring for AI adoption |
| Enrich | Apollo organization enrich | Industry and headcount, used to drop software companies |
| Hiring signal | Apollo job postings | AI roles outside engineering, from live postings |
| Buyers | Apollo people search | AI-transformation leader **titles** (no personal data kept) |
| Evidence | Brave news search | Recent public coverage per organization |

AIsa removed the need for separate Apollo and Brave contracts and keys. Its published per-call prices and per-call cost header let our code enforce a hard budget and report exact spend.

## 3. Outcome
- **20 non-software organizations** profiled (Deloitte, HSBC, Sanofi, Pfizer, PepsiCo, JPMorganChase, The New York Times, Emirates and others).
- **48 AI roles outside engineering** found, for example *AI Monitoring & Governance Manager* (HSBC), *Administrative Assistant, AI Acceleration* (Pfizer), *Manager, AI Strategy & Enablement* (NYT) and *Patient Agentic Analytics* (Sanofi).
- **95/95 calls succeeded. $1.43 for the final run, or $0.07 per organization** (actual billed cost from AIsa's cost header). $3.65 in total across all test runs.
- Every field carries its source API and timestamp. Verified data is kept separate from our own fit score.

**What we learned**
- Company search doesn't return industry or headcount. We first ran without enrichment, saw the gap, and added Apollo enrich. That was 43% of spend.
- The same job is often posted in many locations. We deduplicate titles or the counts are inflated.
- Name-plus-AI news matching is noisy. We treat news as candidate evidence, not proof.

**Next:** a weekly scan of new AI-hiring organizations, then a GEO monitor (DataForSEO through AIsa) tracking whether SigRank is cited in AI answers.

**Feedback for AIsa:** industry and headcount filters inside company search would cut wasted enrichment. A unified schema for job postings and people (the "resource layer") would make our classifier vendor-independent.
