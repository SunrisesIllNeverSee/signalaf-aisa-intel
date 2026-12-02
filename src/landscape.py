"""AI Workforce Landscape: where AI roles are landing outside engineering, across mid-market organizations.

  python3 -m src.landscape --limit 120 --cap 10
"""
import argparse
import json
import threading
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

from src.aisa_client import AisaClient, BudgetExceeded, Ledger
from src.intel import dedupe_orgs, is_ai_role, is_engineering_role, is_software_industry, job_function
from src.profile import profile_org
from src.run import load_env

TITLE_GROUPS = [
    ["AI enablement", "AI adoption", "AI champion", "AI training"],
    ["AI governance", "AI risk", "responsible AI", "AI compliance"],
    ["AI strategy", "AI program manager", "AI transformation", "AI operations"],
    ["generative AI", "AI product manager", "AI analyst", "automation AI"],
]
SIZES = ["201,500", "501,1000", "1001,5000", "5001,10000"]  # mid-market: no 10k+ giants


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def discover(c, pages):
    orgs = []
    for titles in TITLE_GROUPS:
        for page in range(1, pages + 1):
            r = c.call("POST", "/apis/v1/apollo/mixed_companies/search", "apollo/mixed_companies/search",
                       params={"q_organization_job_titles[]": titles, "organization_num_employees_ranges[]": SIZES,
                               "per_page": 25, "page": page})
            if r.get("_error"):
                print("discover error", r.get("status"))
                break
            batch = r.get("organizations") or []
            at = now()
            for o in batch:
                o["_at"], o["_via"] = at, titles
            orgs += batch
            if len(batch) < 25:
                break
    return dedupe_orgs(orgs)


def main(limit, cap, pages, workers):
    c = AisaClient(ledger=Ledger(cap_usd=cap), raw_dir="raw")
    t0 = time.time()
    orgs = discover(c, pages)
    print(f"discovered {len(orgs)} unique mid-market orgs, spent ${c.ledger.spent_usd:.3f}")
    kept, skipped, lock, stop = [], [], threading.Lock(), threading.Event()

    def work(o):
        if stop.is_set() or not o.get("primary_domain"):
            return
        with lock:
            if len(kept) >= limit:
                stop.set()
                return
        try:
            e = c.call("GET", "/apis/v1/apollo/organizations/enrich", "apollo/organizations/enrich",
                       params={"domain": o["primary_domain"]})
            eo = (e.get("organization") or {}) if not e.get("_error") else {}
            if is_software_industry(eo.get("industry")) or not eo:
                with lock:
                    skipped.append({"name": o.get("name"), "industry": eo.get("industry")})
                return
            with lock:
                if len(kept) >= limit:
                    return
                kept.append(None)  # reserve a slot
            rec = profile_org(c, o, eo, discovered_at=o["_at"], discovered_via=o["_via"])
            with lock:
                kept[kept.index(None)] = rec
                n = len([k for k in kept if k])
            if n % 10 == 0:
                print(f"  {n} profiled, spent ${c.ledger.spent_usd:.2f}")
        except BudgetExceeded as ex:
            stop.set()
            print("budget stop:", ex)

    with ThreadPoolExecutor(max_workers=workers) as ex:
        list(ex.map(work, orgs))
    results = [k for k in kept if k]
    elapsed = round(time.time() - t0, 1)

    # Aggregate: every unique AI role outside engineering, tagged by business function and industry.
    roles = []
    for r in results:
        for t in r["verified"]["job_postings"]["ai_non_engineering_titles"]:
            roles.append({"org": r["name"], "industry": r["verified"]["industry"] or "unknown",
                          "employees": r["verified"]["employees"], "title": t, "function": job_function(t)})
    out = Path("out/landscape")
    out.mkdir(parents=True, exist_ok=True)
    (out / "orgs.json").write_text(json.dumps(results, indent=2))
    (out / "roles.json").write_text(json.dumps(roles, indent=2))
    (out / "ledger.json").write_text(json.dumps({"cap_usd": cap, "spent_usd": round(c.ledger.spent_usd, 4),
                                                 "elapsed_s": elapsed, "calls": c.ledger.rows}, indent=2))
    fn = Counter(r["function"] for r in roles)
    ind = Counter(r["verified"]["industry"] or "unknown" for r in results)
    with_ai = sum(1 for r in results if r["verified"]["job_postings"]["ai_non_engineering"] > 0)
    print(f"done: {len(results)} orgs ({with_ai} with AI roles outside eng), {len(roles)} roles, "
          f"skipped {len(skipped)}, spent ${c.ledger.spent_usd:.3f}, {elapsed}s")
    print("functions:", fn.most_common())
    print("industries:", ind.most_common(12))


if __name__ == "__main__":
    load_env()
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=120)
    ap.add_argument("--cap", type=float, default=10.0)
    ap.add_argument("--pages", type=int, default=3)
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    main(a.limit, a.cap, a.pages, a.workers)
