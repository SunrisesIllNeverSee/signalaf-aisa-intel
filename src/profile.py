"""Profile one organization through AIsa: enrich -> job postings -> leader titles -> news -> score."""
from datetime import datetime, timezone

from src.intel import classify_postings, is_news_hit, score_org

LEADER_TITLES = [
    "chief ai officer", "head of ai", "vp artificial intelligence", "director of ai",
    "ai transformation", "chief digital officer", "chief innovation officer",
    "chief people officer", "chief transformation officer",
]


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _ok(r):
    return not r.get("_error")


def profile_org(c, org, enriched, discovered_at=None, discovered_via=None):
    """org: Apollo org dict with id/name/primary_domain. enriched: Apollo enrich `organization`."""
    oid = org.get("id") or enriched.get("id")
    name = org.get("name") or enriched.get("name")
    rec = {
        "name": name,
        "domain": org.get("primary_domain") or enriched.get("primary_domain"),
        "apollo_org_id": oid,
        "verified": {
            "industry": enriched.get("industry"),
            "employees": enriched.get("estimated_num_employees"),
            "linkedin_url": enriched.get("linkedin_url") or org.get("linkedin_url"),
            "hq": ", ".join(x for x in [enriched.get("city"), enriched.get("state"), enriched.get("country")] if x),
        },
        "provenance": [],
    }
    if discovered_via:
        rec["verified"]["discovered_via_job_title_filter"] = discovered_via
        rec["provenance"].append({"source": "AIsa > Apollo mixed_companies/search", "at": discovered_at})
    rec["provenance"].append({"source": "AIsa > Apollo organizations/enrich", "at": _now()})

    jp = c.call("GET", f"/apis/v1/apollo/organizations/{oid}/job_postings", "apollo/job_postings",
                params={"per_page": 100, "page": 1})
    rec["verified"]["job_postings"] = classify_postings(jp.get("organization_job_postings") or [] if _ok(jp) else [])
    rec["provenance"].append({"source": "AIsa > Apollo job_postings", "at": _now(), "status": "ok" if _ok(jp) else "error"})

    pp = c.call("POST", "/apis/v1/apollo/mixed_people/api_search", "apollo/mixed_people/api_search",
                params={"organization_ids[]": [oid], "person_titles[]": LEADER_TITLES, "per_page": 10, "page": 1})
    people = (pp.get("people") or []) if _ok(pp) else []
    # Titles only: names and contact details are never stored.
    rec["verified"]["decision_maker_titles"] = sorted({p.get("title") for p in people if p.get("title")})
    rec["provenance"].append({"source": "AIsa > Apollo mixed_people/api_search", "at": _now(), "status": "ok" if _ok(pp) else "error"})

    nr = c.call("GET", "/apis/v1/brave/news/search", "brave/news/search",
                params={"q": f'"{name}" AI employees', "count": 5, "freshness": "py"})
    news = (nr.get("results") or []) if _ok(nr) else []
    rec["verified"]["news_evidence"] = [
        {"title": n.get("title"), "url": n.get("url"), "age": n.get("age")} for n in news if is_news_hit(name, n)]
    rec["provenance"].append({"source": "AIsa > Brave news/search", "at": _now(), "status": "ok" if _ok(nr) else "error"})

    rec["inferred"] = score_org(
        industry=rec["verified"]["industry"],
        employees=rec["verified"]["employees"],
        postings=rec["verified"]["job_postings"],
        leader_titles=rec["verified"]["decision_maker_titles"],
        news_hits=len(rec["verified"]["news_evidence"]),
    )
    rec["inferred"]["note"] = "Fit score is SignalAF's weighting of the verified fields, not AIsa data. News = candidate evidence."
    return rec


def profile_domain(c, domain):
    e = c.call("GET", "/apis/v1/apollo/organizations/enrich", "apollo/organizations/enrich", params={"domain": domain})
    org = (e.get("organization") or {}) if _ok(e) else {}
    if not org.get("id"):
        return {"domain": domain, "error": f"No organization found for {domain} (status {e.get('status', 200)})."}
    return profile_org(c, org, org)
