"""Render out/report.md from out/results.json and out/ledger.json."""
import json
from collections import Counter
from pathlib import Path

OUT = Path("out")


def main():
    res = json.loads((OUT / "results.json").read_text())
    led = json.loads((OUT / "ledger.json").read_text())
    calls = led["calls"]
    final = [c for c in calls if not c["note"].startswith("retry")]
    ok = [c for c in final if 200 <= c["status"] < 300]
    by_ep = Counter(c["endpoint"] for c in final)
    ok_ep = Counter(c["endpoint"] for c in ok)
    spend_ep = Counter()
    for c in ok:
        spend_ep[c["endpoint"]] += c["billed_est_usd"]
    qualified = [r for r in res if r.get("inferred", {}).get("tier") in ("A", "B")]

    L = ["# SignalAF × AIsa: enterprise AI-adoption intelligence run", ""]
    L.append(f"- Organizations profiled: **{len(res)}**; qualified (tier A/B): **{len(qualified)}**")
    L.append(f"- AIsa calls: **{len(final)}** final ({len(ok)} succeeded), {len(calls) - len(final)} retries")
    L.append(f"- Estimated spend: **${led['spent_est_usd']:.3f}** (cap ${led['cap_usd']:.2f}); "
             f"cost per qualified org: **${(led['spent_est_usd'] / max(1, len(qualified))):.3f}**")
    L.append(f"- Wall time: {led['elapsed_s']} s")
    L += ["", "## Calls by endpoint", "", "| Endpoint | Calls | Succeeded | Est. spend |", "|---|---|---|---|"]
    for ep, n in by_ep.most_common():
        L.append(f"| {ep} | {n} | {ok_ep[ep]} | ${spend_ep[ep]:.3f} |")

    L += ["", "## Ranked organizations", "",
          "| # | Org | Industry | Employees | AI roles (non-eng / all) | Leader titles found | Candidate news | Score | Tier |",
          "|---|---|---|---|---|---|---|---|---|"]
    for i, r in enumerate(res, 1):
        v, inf = r["verified"], r.get("inferred", {})
        jp = v.get("job_postings", {})
        L.append(f"| {i} | {r['name']} ({r.get('domain') or '—'}) | {v.get('industry') or '—'} | "
                 f"{v.get('employees') or '—'} | {jp.get('ai_non_engineering', '—')} / {jp.get('ai_total', '—')} | "
                 f"{len(v.get('decision_maker_titles', []))} | {len(v.get('news_evidence', []))} | "
                 f"{inf.get('score', '—')} | {inf.get('tier', '—')} |")

    L += ["", "## Evidence for the top organizations", ""]
    for r in res[:8]:
        v = r["verified"]
        L.append(f"### {r['name']}")
        t = v.get("job_postings", {}).get("ai_non_engineering_titles", [])[:5]
        if t:
            L.append("- AI roles outside engineering (Apollo job postings): " + "; ".join(t))
        if v.get("decision_maker_titles"):
            L.append("- Decision-maker titles (Apollo people search): " + "; ".join(v["decision_maker_titles"][:6]))
        for n in v.get("news_evidence", [])[:3]:
            L.append(f"- Candidate news (Brave, unreviewed): [{n['title']}]({n['url']}) {n.get('age') or ''}")
        L.append(f"- Score components (inferred): {r.get('inferred', {}).get('components')}")
        L.append("")
    L.append("_Verified = values returned by AIsa endpoints (job titles deduplicated across locations). Candidate news = Brave results naming the org and an AI term; not individually reviewed. Score/tier = SignalAF's own weighting (inferred)._")
    (OUT / "report.md").write_text("\n".join(L))
    print(f"wrote out/report.md ({len(res)} orgs, {len(qualified)} qualified)")


if __name__ == "__main__":
    main()
