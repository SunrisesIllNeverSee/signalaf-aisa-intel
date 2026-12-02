"""signalaf-intel: an MCP server that finds organizations bringing AI into work outside engineering,
built on AIsa data APIs (Apollo + Brave through one AIsa key).

Run (stdio):  AISA_API_KEY=... python3 -m src.mcp_server
"""
import json
import os
from datetime import datetime, timezone

from mcp.server.fastmcp import FastMCP

from src.aisa_client import PRICE, AisaClient, BudgetExceeded, Ledger
from src.intel import dedupe_orgs, is_software_industry
from src.profile import profile_domain, profile_org

mcp = FastMCP("signalaf-intel")

DISCOVERY_TITLES = {
    "enablement": ["AI enablement", "AI adoption", "AI transformation"],
    "leadership": ["generative AI", "chief AI officer", "head of AI"],
}
SIZE_RANGES = ["501,1000", "1001,5000", "5001,10000", "10001,1000000"]
PER_ORG = PRICE["apollo/organizations/enrich"] + PRICE["apollo/job_postings"] + \
    PRICE["apollo/mixed_people/api_search"] + PRICE["brave/news/search"]


def _client(budget_usd):
    return AisaClient(ledger=Ledger(cap_usd=budget_usd), raw_dir=os.environ.get("SIGNALAF_RAW_DIR", "raw"))


def _spend(c):
    return {"spent_usd": round(c.ledger.spent_usd, 5), "budget_usd": c.ledger.cap_usd,
            "calls": len(c.ledger.rows), "cost_source": "AIsa x-aisa-customer-cost-micros-usd header"}


def _estimate(limit):
    # discovery pages + worst-case enrich of skipped software orgs (~50% extra) + per-org chain
    search = 2 * PRICE["apollo/mixed_companies/search"] * max(1, -(-limit // 25))
    return round(search + limit * PER_ORG + 0.5 * limit * PRICE["apollo/organizations/enrich"], 4)


@mcp.tool()
def estimate_cost(limit: int = 10) -> str:
    """Free. Quote the AIsa cost of scan_ai_adoption for `limit` organizations, and of one profile_org call,
    from AIsa's published per-call prices. Call this before spending."""
    return json.dumps({
        "scan_ai_adoption_usd": _estimate(limit),
        "profile_org_usd": round(PER_ORG, 4),
        "unit_prices_usd": PRICE,
        "source": "AIsa OpenAPI x-aisa-pricing (default_request_estimate_usd), read 2026-12-02",
    }, indent=2)


@mcp.tool()
def profile_org(domain: str, budget_usd: float = 0.10) -> str:
    """Profile one organization by web domain (e.g. "hsbc.com"): industry and headcount, AI job postings
    split into engineering vs non-engineering roles, AI-leader job titles (titles only, no personal data),
    candidate news, and an inferred SignalAF fit score. Costs about $0.057 (4 AIsa calls)."""
    c = _client(budget_usd)
    try:
        rec = profile_domain(c, domain.strip().lower())
    except BudgetExceeded as e:
        return json.dumps({"error": str(e), "spend": _spend(c)})
    rec["retrieved_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    rec["spend"] = _spend(c)
    return json.dumps(rec, indent=2)


@mcp.tool()
def scan_ai_adoption(budget_usd: float, limit: int = 10, focus: str = "enablement",
                     include_software: bool = False) -> str:
    """Discover organizations (500+ staff) hiring for AI adoption roles, then profile up to `limit` of them.
    focus: "enablement" (AI enablement/adoption/transformation hires) or "leadership" (generative AI,
    chief/head of AI hires). Software/IT companies are skipped unless include_software=True.
    Stops before exceeding budget_usd and returns what it has. Use estimate_cost first."""
    titles = DISCOVERY_TITLES.get(focus, DISCOVERY_TITLES["enablement"])
    c = _client(budget_usd)
    results, skipped, note = [], [], ""
    try:
        orgs, page = [], 1
        while len(orgs) < limit * 2 and page <= 4:
            r = c.call("POST", "/apis/v1/apollo/mixed_companies/search", "apollo/mixed_companies/search",
                       params={"q_organization_job_titles[]": titles,
                               "organization_num_employees_ranges[]": SIZE_RANGES,
                               "per_page": 25, "page": page})
            if r.get("_error"):
                note = f"discovery error {r.get('status')}"
                break
            at = datetime.now(timezone.utc).isoformat(timespec="seconds")
            batch = r.get("organizations") or []
            for o in batch:
                o["_at"] = at
            orgs = dedupe_orgs(orgs + batch)
            if len(batch) < 25:
                break
            page += 1
        for o in orgs:
            if len(results) >= limit:
                break
            if not o.get("primary_domain"):
                continue
            e = c.call("GET", "/apis/v1/apollo/organizations/enrich", "apollo/organizations/enrich",
                       params={"domain": o["primary_domain"]})
            eo = (e.get("organization") or {}) if not e.get("_error") else {}
            if not include_software and is_software_industry(eo.get("industry")):
                skipped.append({"name": o.get("name"), "industry": eo.get("industry")})
                continue
            results.append(profile_org(c, o, eo, discovered_at=o["_at"], discovered_via=titles))
    except BudgetExceeded as e:
        note = f"Stopped at budget: {e}"
    results.sort(key=lambda r: (r["inferred"]["score"], r["verified"]["job_postings"]["ai_non_engineering"]),
                 reverse=True)
    return json.dumps({
        "retrieved_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "focus": focus, "discovery_job_title_filter": titles,
        "organizations": results, "skipped_software": skipped, "note": note, "spend": _spend(c),
        "legend": "verified = returned by AIsa APIs; inferred = SignalAF fit score; news = candidate evidence",
    }, indent=2)


@mcp.prompt()
def find_ai_adoption_buyers() -> str:
    """Guided workflow in AIsa's use-case style."""
    return (
        "Use signalaf-intel to find organizations bringing AI into everyday work outside engineering. "
        "First ask me only the 2-3 most important questions (industry or region focus, how many organizations, "
        "budget in USD). Confirm the goal and call estimate_cost before spending. Then run scan_ai_adoption or "
        "profile_org within my budget. Cite the AIsa source and retrieval time for each fact, keep verified API "
        "values separate from the inferred fit score, treat news as candidate evidence, and never invent missing "
        "data. Finish with the 5 best-fit organizations, why each fits, and a next step."
    )


if __name__ == "__main__":
    mcp.run()
