"""Re-aggregate out/landscape/orgs.json offline (no API calls) into roles, functions and an industry x function grid."""
import json
from collections import Counter
from pathlib import Path

from src.intel import is_engineering_role, job_function

D = Path("out/landscape")
GROUPS = [
    ("Financial services", ("financial", "banking", "insurance", "investment", "capital", "accounting")),
    ("Consulting & services", ("consulting", "professional", "staffing", "outsourcing", "legal", "law")),
    ("Health & life sciences", ("hospital", "health", "pharma", "biotech", "medical", "research")),
    ("Education", ("education", "e-learning")),
    ("Media & entertainment", ("media", "entertainment", "newspaper", "publishing", "broadcast", "games", "music", "marketing", "advertising")),
    ("Industrial & hardware", ("semiconductor", "machinery", "manufactur", "automotive", "electr", "aviation", "aerospace", "chemical", "energy", "oil", "utilities", "construction", "mining", "hardware", "telecom", "defense")),
    ("Consumer & retail", ("retail", "consumer", "cosmetic", "apparel", "food", "beverage", "luxury", "hospitality", "leisure", "sporting")),
    ("Government & nonprofit", ("government", "nonprofit", "non-profit", "public", "international")),
]


def industry_group(ind):
    i = (ind or "").lower()
    for g, keys in GROUPS:
        if any(k in i for k in keys):
            return g
    return "Other industries"


def main():
    orgs = json.loads((D / "orgs.json").read_text())
    led = json.loads((D / "ledger.json").read_text())
    roles = []
    for o in orgs:
        v = o["verified"]
        for t in v["job_postings"]["ai_non_engineering_titles"]:
            if is_engineering_role(t):
                continue
            roles.append({"org": o["name"], "domain": o.get("domain"), "industry": v["industry"],
                          "group": industry_group(v["industry"]), "employees": v["employees"],
                          "title": t, "function": job_function(t)})
    orgs_with = {r["org"] for r in roles}
    fn = Counter(r["function"] for r in roles)
    grp_orgs = Counter(industry_group(o["verified"]["industry"]) for o in orgs)
    grp_with = Counter(industry_group(o["verified"]["industry"]) for o in orgs if o["name"] in orgs_with)
    grid = Counter((r["group"], r["function"]) for r in roles)
    leaders = Counter()
    for o in orgs:
        for t in o["verified"]["decision_maker_titles"]:
            tl = t.lower()
            k = ("Chief AI / Head of AI" if ("chief ai" in tl or "head of ai" in tl or "chief artificial" in tl)
                 else "Chief Digital / Innovation" if ("digital" in tl or "innovation" in tl)
                 else "AI transformation" if "transformation" in tl
                 else "People / HR" if "people" in tl else "Other AI leadership")
            leaders[k] += 1
    summary = {
        "orgs_profiled": len(orgs), "orgs_with_ai_roles_outside_eng": len(orgs_with),
        "roles_outside_eng": len(roles), "functions": fn.most_common(),
        "industry_groups": {g: {"orgs": grp_orgs[g], "with_ai_roles": grp_with[g]} for g in grp_orgs},
        "grid": [{"group": g, "function": f, "roles": n} for (g, f), n in grid.items()],
        "leader_title_types": leaders.most_common(),
        "median_employees": sorted(o["verified"]["employees"] or 0 for o in orgs)[len(orgs) // 2],
        "spent_usd": led["spent_usd"], "calls": len(led["calls"]),
        "ok_calls": sum(1 for c in led["calls"] if 200 <= c["status"] < 300),
        "elapsed_s": led["elapsed_s"],
    }
    (D / "roles_v2.json").write_text(json.dumps(roles, indent=2))
    (D / "summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps({k: summary[k] for k in summary if k != "grid"}, indent=1))


if __name__ == "__main__":
    main()
