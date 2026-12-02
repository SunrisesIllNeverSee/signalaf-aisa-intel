"""Profile the vendors AI engines cite instead of SignalAF (Apollo enrich + jobs + leader titles + news via AIsa).

  python3 -m src.vendors --cap 0.62
"""
import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from src.aisa_client import AisaClient, BudgetExceeded, Ledger
from src.profile import profile_domain
from src.run import load_env

VENDORS = ["worklytics.co", "larridin.com", "activtrak.com", "visier.com", "nudgesecurity.com",
           "jellyfish.co", "insightful.io", "hubstaff.com", "nebuly.com", "axify.io"]


def main(cap):
    c = AisaClient(ledger=Ledger(cap_usd=cap), raw_dir="raw")

    def run(d):
        try:
            return profile_domain(c, d)
        except BudgetExceeded as ex:
            return {"domain": d, "error": f"budget: {ex}"}

    with ThreadPoolExecutor(max_workers=5) as ex:
        rows = list(ex.map(run, VENDORS))
    out = Path("out/vendors")
    out.mkdir(parents=True, exist_ok=True)
    (out / "vendors.json").write_text(json.dumps(rows, indent=2))
    (out / "ledger.json").write_text(json.dumps({"cap_usd": cap, "spent_usd": round(c.ledger.spent_usd, 4),
                                                 "calls": c.ledger.rows}, indent=2))
    print("spent", round(c.ledger.spent_usd, 4))


if __name__ == "__main__":
    load_env()
    ap = argparse.ArgumentParser()
    ap.add_argument("--cap", type=float, default=0.62)
    main(ap.parse_args().cap)
