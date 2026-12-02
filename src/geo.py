"""AI-answer visibility (GEO) check: ask the AI engines our buyers use the questions they ask,
and record which vendors and sources each answer names. Hard budget cap via the shared Ledger.

  python3 -m src.geo --cap 3
"""
import argparse
import json
import re
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from src import aisa_client as ac
from src.run import load_env

ENGINES = {  # engine path -> (model, reference price per call)
    "chat_gpt": ("gpt-5.6-luna", 0.0695),
    "claude": ("claude-haiku-5-5", 0.0567),
    "gemini": ("gemini-3.8-flash", 0.0707),
    "perplexity": ("sonar", 0.0163),
}
QUESTIONS = [
    "What tools can measure how well employees actually use AI tools at work?",
    "How can a company benchmark its AI adoption and AI usage maturity against other companies?",
    "Who publishes independent benchmarks or leaderboards of how people operate AI assistants like ChatGPT and Claude?",
    "What should an AI enablement or AI adoption lead track to prove AI is being used well across the workforce?",
    "Best platforms for AI governance teams to monitor employee use of generative AI",
    "How do you measure the ROI of an AI training or AI champions program?",
    "Is there a public leaderboard that ranks AI power users by real usage data?",
    "What metrics show whether a team is using Claude Code or Cursor effectively?",
    "How can HR measure AI skills and AI fluency across employees?",
    "Which companies provide AI workforce analytics for enterprises?",
]
FLAGSHIP = {"chat_gpt": ("gpt-6.2-sol", 0.12), "claude": ("claude-opus-5-5", 0.12),
            "gemini": ("gemini-4-hydrogen", 0.12), "perplexity": ("sonar-pro", 0.05)}
MORE_QUESTIONS = [
    "How do I know if my company's Copilot or ChatGPT Enterprise rollout is working?",
    "What is a good benchmark for AI tool adoption rate in a 1,000-person company?",
    "Tools to see which employees are AI power users",
    "How do I measure prompt quality or AI usage quality across a team?",
    "What data shows how developers really use AI coding agents day to day?",
    "How can a CFO verify the productivity impact of AI spending?",
    "Independent research on how professionals use Claude and ChatGPT in practice",
    "What KPIs should a Chief AI Officer report to the board?",
    "How do consulting firms assess a client's AI readiness?",
    "Which vendors measure AI adoption without reading employees' prompts?",
]
OURS = re.compile(r"sigrank|signalaf|signal\s?af|tokenpull", re.I)
DOMAIN = re.compile(r"https?://(?:www\.)?([a-z0-9.-]+\.[a-z]{2,})", re.I)


def ask(c, engine, q):
    model, _ = ENGINES[engine]
    body = [{"user_prompt": q, "model_name": model, "web_search": True}]
    if engine != "chat_gpt":  # ChatGPT reasoning models reject max_output_tokens
        body[0]["max_output_tokens"] = 700
    r = c.call("POST", f"/apis/v1/dataforseo/ai_optimization/{engine}/llm_responses/live",
               f"dfs/{engine}/live", body=body)
    if r.get("_error"):
        return {"engine": engine, "model": model, "question": q, "error": r.get("status")}
    try:
        res = r["tasks"][0]["result"][0]
    except (KeyError, IndexError, TypeError):
        return {"engine": engine, "model": model, "question": q, "error": "no result",
                "raw_status": (r.get("tasks") or [{}])[0].get("status_message")}
    text = json.dumps(res.get("items") or res)
    domains = sorted({d.lower() for d in DOMAIN.findall(text)})
    return {"engine": engine, "model": model, "question": q,
            "mentions_us": bool(OURS.search(text)), "cited_domains": domains,
            "answer_excerpt": _answer_text(res)[:600]}


def _answer_text(res):
    out = []
    for it in res.get("items") or []:
        for s in it.get("sections") or []:
            if s.get("text"):
                out.append(s["text"])
        if it.get("text"):
            out.append(it["text"])
    return " ".join(out)


def main(cap, tier="base", out_dir="out/geo"):
    global ENGINES, QUESTIONS
    if tier == "flagship":
        ENGINES = FLAGSHIP
    if tier in ("flagship", "base20"):
        QUESTIONS = QUESTIONS + MORE_QUESTIONS
    for e, (_, p) in ENGINES.items():
        ac.PRICE[f"dfs/{e}/live"] = p
    c = ac.AisaClient(ledger=ac.Ledger(cap_usd=cap), raw_dir="raw")
    t0 = time.time()
    jobs = [(e, q) for q in QUESTIONS for e in ENGINES]

    def run(j):
        try:
            return ask(c, *j)
        except ac.BudgetExceeded as ex:
            return {"engine": j[0], "question": j[1], "error": f"budget: {ex}"}

    with ThreadPoolExecutor(max_workers=6) as ex:
        rows = list(ex.map(run, jobs))
    ok = [r for r in rows if "error" not in r]
    dom = Counter(d for r in ok for d in r["cited_domains"])
    by_engine = defaultdict(int)
    for r in ok:
        by_engine[r["engine"]] += r["mentions_us"]
    summary = {"answers": len(ok), "failed": len(rows) - len(ok),
               "answers_mentioning_sigrank_or_signalaf": sum(r["mentions_us"] for r in ok),
               "mentions_by_engine": dict(by_engine), "top_cited_domains": dom.most_common(25),
               "spent_usd": round(c.ledger.spent_usd, 4), "elapsed_s": round(time.time() - t0, 1)}
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "answers.json").write_text(json.dumps(rows, indent=2))
    (out / "summary.json").write_text(json.dumps(summary, indent=2))
    (out / "ledger.json").write_text(json.dumps({"cap_usd": cap, "spent_usd": summary["spent_usd"],
                                                 "calls": c.ledger.rows}, indent=2))
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    load_env()
    ap = argparse.ArgumentParser()
    ap.add_argument("--cap", type=float, default=3.0)
    ap.add_argument("--tier", default="base", choices=["base", "base20", "flagship"])
    ap.add_argument("--out", default="out/geo")
    a = ap.parse_args()
    main(a.cap, a.tier, a.out)
