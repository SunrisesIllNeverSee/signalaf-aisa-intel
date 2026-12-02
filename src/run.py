"""SignalAF Enterprise AI-Adoption Intelligence Engine, on AIsa.

  python3 -m src.run --probe          # one cheap call to verify the key
  python3 -m src.run --limit 20       # full run
"""
import argparse
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

from src.aisa_client import AisaClient, BudgetExceeded
from src.intel import classify_postings, dedupe_orgs, score_org, is_software_industry, is_news_hit

OUT = Path("out")

DISCOVERY_TITLES = [
    ["AI enablement", "AI adoption", "AI transformation"],
    ["generative AI", "chief AI officer", "head of AI"],
]
SIZE_RANGES = ["501,1000", "1001,5000", "5001,10000", "10001,1000000"]
LEADER_TITLES = [
    "chief ai officer", "head of ai", "vp artificial intelligence", "director of ai",
    "ai transformation", "chief digital officer", "chief innovation officer",
    "chief people officer", "chief transformation officer",
]


def load_env():
    p = Path(".env")
    if p.exists():
        for line in p.read_text().splitlines():
            if "=" in line and not line.startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def discover(c, per_page, pages=2):
    orgs = []
    for titles in DISCOVERY_TITLES:
        for page in range(1, pages + 1):
            r = c.call("POST", "/apis/v1/apollo/mixed_companies/search", "apollo/mixed_companies/search",
                       params={"q_organization_job_titles[]": titles,
                               "organization_num_employees_ranges[]": SIZE_RANGES,
                               "per_page": per_page, "page": page})
            if r.get("_error"):
                print("discover error", r.get("status"), str(r.get("body"))[:300])
                continue
            for o in (r.get("organizations") or []) + (r.get("accounts") or []):
                o["_discovered_via"] = titles
                o["_discovered_at"] = now()
                orgs.append(o)
    return dedupe_orgs(orgs)


def org_industry(o):
    return (o.get("industry") or "").lower()


def run(limit, per_page):
    c = AisaClient(raw_dir="raw")
    t0 = time.time()
    orgs = discover(c, per_page)
    print(f"discovered {len(orgs)} unique orgs")
    # Stage 2: enrich (search returns no industry/headcount) until `limit` non-software orgs.
    picked, skipped_software = [], []
    for o in orgs:
        if len(picked) >= limit or not o.get("primary_domain"):
            continue
        try:
            e = c.call("GET", "/apis/v1/apollo/organizations/enrich", "apollo/organizations/enrich",
                       params={"domain": o["primary_domain"]})
        except BudgetExceeded as ex:
            print("STOP:", ex)
            break
        eo = {} if e.get("_error") else (e.get("organization") or {})
        o["_enriched"] = eo
        o["_enriched_at"] = now()
        if is_software_industry(eo.get("industry")):
            skipped_software.append({"name": o.get("name"), "industry": eo.get("industry")})
            continue
        picked.append(o)
    print(f"enriched; kept {len(picked)} non-software, skipped {len(skipped_software)} software orgs")

    results = []
    for o in picked:
        oid, name, dom = o.get("id") or o.get("organization_id"), o.get("name"), o.get("primary_domain")
        eo = o.get("_enriched") or {}
        rec = {
            "name": name, "domain": dom, "apollo_org_id": oid,
            "verified": {
                "industry": eo.get("industry"),
                "employees": eo.get("estimated_num_employees"),
                "linkedin_url": o.get("linkedin_url"),
                "hq": ", ".join(x for x in [eo.get("city"), eo.get("state"), eo.get("country")] if x),
                "headcount_12mo_growth": o.get("organization_headcount_twelve_month_growth"),
                "discovered_via_job_title_filter": o.get("_discovered_via"),
            },
            "provenance": [{"source": "AIsa > Apollo mixed_companies/search", "at": o.get("_discovered_at")},
                           {"source": "AIsa > Apollo organizations/enrich", "at": o.get("_enriched_at")}],
        }
        try:
            jp = c.call("GET", f"/apis/v1/apollo/organizations/{oid}/job_postings", "apollo/job_postings",
                        params={"per_page": 100, "page": 1})
            postings = [] if jp.get("_error") else (jp.get("organization_job_postings") or [])
            rec["verified"]["job_postings"] = classify_postings(postings)
            rec["provenance"].append({"source": "AIsa > Apollo job_postings", "at": now(),
                                      "status": "error" if jp.get("_error") else "ok"})

            pp = c.call("POST", "/apis/v1/apollo/mixed_people/api_search", "apollo/mixed_people/api_search",
                        params={"organization_ids[]": [oid], "person_titles[]": LEADER_TITLES,
                                "per_page": 10, "page": 1})
            people = [] if pp.get("_error") else (pp.get("people") or [])
            # Titles only: no names or contact details are stored.
            rec["verified"]["decision_maker_titles"] = sorted({p.get("title") for p in people if p.get("title")})
            rec["provenance"].append({"source": "AIsa > Apollo mixed_people/api_search", "at": now(),
                                      "status": "error" if pp.get("_error") else "ok"})

            nr = c.call("GET", "/apis/v1/brave/news/search", "brave/news/search",
                        params={"q": f'"{name}" AI employees', "count": 5, "freshness": "py"})
            news = [] if nr.get("_error") else (nr.get("results") or [])
            hits = [{"title": n.get("title"), "url": n.get("url"), "age": n.get("age")}
                    for n in news if is_news_hit(name, n)]
            rec["verified"]["news_evidence"] = hits
            rec["provenance"].append({"source": "AIsa > Brave news/search", "at": now(),
                                      "status": "error" if nr.get("_error") else "ok"})
        except BudgetExceeded as e:
            print("STOP:", e)
            results.append(rec)
            break

        jpc = rec["verified"].get("job_postings", {"ai_non_engineering": 0, "ai_total": 0})
        rec["inferred"] = score_org(
            industry=rec["verified"]["industry"],
            employees=rec["verified"]["employees"],
            postings=jpc,
            leader_titles=rec["verified"].get("decision_maker_titles", []),
            news_hits=len(rec["verified"].get("news_evidence", [])),
        )
        rec["inferred"]["note"] = "Fit score is SignalAF's weighting of the verified fields above, not AIsa data."
        results.append(rec)
        print(f"  {name:40s} score={rec['inferred']['score']:3d} tier={rec['inferred']['tier']} "
              f"ai_non_eng={jpc.get('ai_non_engineering')} spent=${c.ledger.spent_usd:.3f}")

    elapsed = round(time.time() - t0, 1)
    results.sort(key=lambda r: (r.get("inferred", {}).get("score", 0), r["verified"].get("job_postings", {}).get("ai_non_engineering", 0)), reverse=True)
    OUT.mkdir(exist_ok=True)
    (OUT / "results.json").write_text(json.dumps(results, indent=2))
    (OUT / "ledger.json").write_text(json.dumps({
        "cap_usd": c.ledger.cap_usd, "spent_est_usd": round(c.ledger.spent_usd, 4),
        "elapsed_s": elapsed, "calls": c.ledger.rows}, indent=2))
    print(f"done: {len(results)} orgs, est spend ${c.ledger.spent_usd:.3f}, {elapsed}s")


def probe():
    c = AisaClient(raw_dir="raw")
    r = c.call("POST", "/apis/v1/apollo/mixed_companies/search", "apollo/mixed_companies/search",
               params={"q_organization_job_titles[]": ["AI enablement"], "per_page": 2, "page": 1})
    if r.get("_error"):
        print("PROBE FAILED", r["status"], json.dumps(r["body"])[:400])
    else:
        orgs = r.get("organizations") or r.get("accounts") or []
        print("PROBE OK:", [o.get("name") for o in orgs], "keys:", sorted(r.keys())[:10])
    print("ledger:", c.ledger.rows)


if __name__ == "__main__":
    load_env()
    ap = argparse.ArgumentParser()
    ap.add_argument("--probe", action="store_true")
    ap.add_argument("--limit", type=int, default=20)
    ap.add_argument("--per-page", type=int, default=25)
    a = ap.parse_args()
    probe() if a.probe else run(a.limit, a.per_page)
