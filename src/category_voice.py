"""Which domains AI answers cite for the category keywords themselves (LLM Mentions via AIsa).

  python3 -m src.category_voice --cap 0.32
"""
import argparse
import json
from pathlib import Path

from src import aisa_client as ac
from src.run import load_env

KEYWORDS = ["ai adoption", "ai usage analytics", "ai enablement"]


def main(cap):
    ac.PRICE["dfs/llm_mentions/top_domains"] = 0.101
    c = ac.AisaClient(ledger=ac.Ledger(cap_usd=cap), raw_dir="raw")
    rows = []
    for kw in KEYWORDS:
        try:
            r = c.call("POST", "/apis/v1/dataforseo/ai_optimization/llm_mentions/top_mentioned_domains_lite/live",
                       "dfs/llm_mentions/top_domains",
                       body=[{"platform": "google", "language_code": "en", "location_code": 2840,
                              "target": [{"keyword": kw, "search_scope": ["question"]}], "limit": 15}])
        except ac.BudgetExceeded as ex:
            rows.append({"keyword": kw, "error": f"budget: {ex}"})
            continue
        t = (r.get("tasks") or [{}])[0] if not r.get("_error") else {}
        rows.append({"keyword": kw, "status": t.get("status_message") or r.get("status"), "result": t.get("result")})
    out = Path("out/category_voice")
    out.mkdir(parents=True, exist_ok=True)
    (out / "results.json").write_text(json.dumps(rows, indent=2))
    (out / "ledger.json").write_text(json.dumps({"cap_usd": cap, "spent_usd": round(c.ledger.spent_usd, 4),
                                                 "calls": c.ledger.rows}, indent=2))
    print("spent", round(c.ledger.spent_usd, 4), [r.get("status") for r in rows])


if __name__ == "__main__":
    load_env()
    ap = argparse.ArgumentParser()
    ap.add_argument("--cap", type=float, default=0.32)
    main(ap.parse_args().cap)
