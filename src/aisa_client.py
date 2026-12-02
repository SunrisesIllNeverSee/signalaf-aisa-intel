"""Minimal AIsa REST client: one Bearer key, budget ledger, retries, raw capture."""
import json
import os
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

BASE = "https://api.aisa.one"


class BudgetExceeded(RuntimeError):
    pass


class Ledger:
    """Tracks estimated spend per call. Failed calls (non-2xx) are not billed
    (AIsa bills per successful result)."""

    def __init__(self, cap_usd):
        self.cap_usd = cap_usd
        self.spent_usd = 0.0
        self.rows = []
        self.lock = threading.RLock()
        self.pending = 0.0

    def reserve(self, endpoint, est_usd):
      with self.lock:
        if self.spent_usd + self.pending + est_usd > self.cap_usd + 1e-9:
            raise BudgetExceeded(
                f"{endpoint}: est ${est_usd:.4f} would exceed cap ${self.cap_usd:.2f} "
                f"(spent ${self.spent_usd:.4f})"
            )
        self.pending += est_usd

    def record(self, endpoint, est_usd, status, ms, cost_headers=None, note=""):
      with self.lock:
        self.pending = max(0.0, self.pending - est_usd)
        billed = est_usd if 200 <= status < 300 else 0.0
        actual = None
        for k, v in (cost_headers or {}).items():
            if k.lower() == "x-aisa-customer-cost-micros-usd":
                try:
                    actual = int(v) / 1_000_000
                except ValueError:
                    pass
        self.spent_usd += actual if actual is not None else billed
        self.rows.append(
            {
                "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "endpoint": endpoint,
                "status": status,
                "ms": ms,
                "billed_est_usd": round(billed, 5),
                "actual_usd": actual,
                "cost_headers": cost_headers or {},
                "note": note,
            }
        )


# Reference per-request prices from AIsa's OpenAPI x-aisa-pricing (default_request_estimate_usd).
PRICE = {
    "apollo/mixed_companies/search": 0.01975,
    "apollo/organizations/enrich": 0.01975,
    "apollo/job_postings": 0.01975,
    "apollo/mixed_people/api_search": 0.012,
    "apollo/news_articles/search": 0.01975,
    "brave/news/search": 0.005,
}


class AisaClient:
    def __init__(self, key=None, ledger=None, raw_dir="raw", max_retries=3):
        self.key = key or os.environ.get("AISA_API_KEY")
        if not self.key:
            raise SystemExit("AISA_API_KEY not set (see .env.example)")
        self.ledger = ledger or Ledger(cap_usd=float(os.environ.get("AISA_CAP_USD", "6")))
        self.raw_dir = Path(raw_dir)
        self.raw_dir.mkdir(parents=True, exist_ok=True)
        self.max_retries = max_retries

    def call(self, method, path, price_key, params=None, body=None):
        est = PRICE[price_key]
        self.ledger.reserve(price_key, est)
        qs = urllib.parse.urlencode(params or {}, doseq=True)
        url = f"{BASE}{path}" + (f"?{qs}" if qs else "")
        data = json.dumps(body).encode() if body is not None else None
        headers = {"Authorization": f"Bearer {self.key}", "Accept": "application/json"}
        if data is not None:
            headers["Content-Type"] = "application/json"
        attempt = 0
        while True:
            attempt += 1
            t0 = time.time()
            req = urllib.request.Request(url, data=data, method=method, headers=headers)
            try:
                with urllib.request.urlopen(req, timeout=60) as r:
                    status, raw, hdrs = r.status, r.read(), dict(r.headers)
            except urllib.error.HTTPError as e:
                status, raw, hdrs = e.code, e.read(), dict(e.headers or {})
            except urllib.error.URLError as e:
                status, raw, hdrs = 0, str(e).encode(), {}
            ms = int((time.time() - t0) * 1000)
            cost_h = {k: v for k, v in hdrs.items() if re.search(r"cost|price|balance|ratelimit|charge", k, re.I)}
            retryable = status in (0, 429, 500, 502, 503, 504)
            if retryable and attempt <= self.max_retries:
                self.ledger.record(price_key, est, status, ms, cost_h, note=f"retry {attempt}")
                wait = float(hdrs.get("Retry-After") or 2 ** attempt)
                time.sleep(min(wait, 20))
                continue
            self.ledger.record(price_key, est, status, ms, cost_h)
            self._save_raw(price_key, path, params, body, status, raw)
            try:
                payload = json.loads(raw) if raw else {}
            except json.JSONDecodeError:
                payload = {"_non_json": raw[:500].decode("utf-8", "replace")}
            if not 200 <= status < 300:
                return {"_error": True, "status": status, "body": payload}
            return payload

    def _save_raw(self, price_key, path, params, body, status, raw):
        ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f")
        slug = price_key.replace("/", "_")
        rec = {
            "endpoint": price_key,
            "path": path,
            "params": params,
            "body": body,
            "status": status,
            "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "response": raw.decode("utf-8", "replace"),
        }
        (self.raw_dir / f"{ts}_{slug}.json").write_text(json.dumps(rec))
