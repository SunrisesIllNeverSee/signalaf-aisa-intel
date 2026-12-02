"""AI share of voice: how often SignalAF and the vendors AI engines cite instead are mentioned
across DataForSEO's LLM Mentions database (Google AI answers and ChatGPT), via AIsa.

  python3 -m src.share_of_voice --cap 2.6
"""
import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from src import aisa_client as ac
from src.run import load_env

DOMAINS = ["signalaf.com", "worklytics.co", "larridin.com", "activtrak.com", "visier.com",
           "nudgesecurity.com", "jellyfish.co", "insightful.io", "hubstaff.com", "nebuly.com"]
PLATFORMS = ["google", "chat_gpt"]
BASE = "/apis/v1/dataforseo/ai_optimization/llm_mentions/"


def post(c, ep, body):
    return c.call("POST", BASE + ep, f"dfs/llm_mentions/{ep}", body=[body])


def result(r):
    if r.get("_error"):
        return {"error": r.get("status"), "body": str(r.get("body"))[:300]}
    t = (r.get("tasks") or [{}])[0]
    return {"status": t.get("status_message"), "result": t.get("result")}


def main(cap):
    for ep in ["multi_target_metrics/live", "search_mentions/live"]:
        ac.PRICE[f"dfs/llm_mentions/{ep}"] = 0.101
    c = ac.AisaClient(ledger=ac.Ledger(cap_usd=cap), raw_dir="raw")
    jobs = []
    for pf in PLATFORMS:
        jobs.append(("multi", pf, None, "multi_target_metrics/live", {
            "platform": pf, "language_code": "en", "location_code": 2840,
            "targets": [{"key": d.split(".")[0], "target": [{"domain": d}]} for d in DOMAINS]}))
        for d in DOMAINS:
            jobs.append(("mentions", pf, d, "search_mentions/live", {
                "platform": pf, "language_code": "en", "location_code": 2840, "limit": 10,
                "order_by": ["ai_search_volume,desc"], "target": [{"domain": d}]}))

    def run(j):
        kind, pf, d, ep, body = j
        try:
            return {"kind": kind, "platform": pf, "domain": d, **result(post(c, ep, body))}
        except ac.BudgetExceeded as ex:
            return {"kind": kind, "platform": pf, "domain": d, "error": f"budget: {ex}"}

    with ThreadPoolExecutor(max_workers=6) as ex:
        rows = list(ex.map(run, jobs))
    out = Path("out/share_of_voice")
    out.mkdir(parents=True, exist_ok=True)
    (out / "results.json").write_text(json.dumps(rows, indent=2))
    (out / "ledger.json").write_text(json.dumps({"cap_usd": cap, "spent_usd": round(c.ledger.spent_usd, 4),
                                                 "calls": c.ledger.rows}, indent=2))
    print("spent", round(c.ledger.spent_usd, 4), "errors", sum(1 for r in rows if r.get("error")))


if __name__ == "__main__":
    load_env()
    ap = argparse.ArgumentParser()
    ap.add_argument("--cap", type=float, default=2.6)
    main(ap.parse_args().cap)
