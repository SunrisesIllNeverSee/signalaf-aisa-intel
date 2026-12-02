"""Pure logic: role classification, dedupe and scoring. No network."""
import re

_AI = re.compile(
    r"(\bA\.?I\.?\b|\bgen ?ai\b|generative ai|artificial intelligence|\bllm\b|machine learning|\bml\b|copilot|\bagentic\b|ai agents?)",
    re.I,
)
_ENG = re.compile(
    r"(?<![a-z])(engineers?|engineering|developers?|scientists?|architects?|architecture|programmer|devops|sre|researcher|software|algorithm|mlops|data scien\w*|qa)(?![a-z])",
    re.I,
)
# Industries where AI adoption is "traditional software engineering" territory.
_SOFTWARE_INDUSTRIES = {
    "computer software",
    "information technology & services",
    "information technology and services",
    "internet",
    "computer & network security",
}


def is_ai_role(title: str) -> bool:
    return bool(title and _AI.search(title))


def is_engineering_role(title: str) -> bool:
    return bool(title and _ENG.search(title))


def classify_postings(postings):
    raw = [(p.get("title") or "").strip() for p in postings]
    seen, titles = set(), []
    for t in raw:  # same role posted in several locations counts once
        k = re.sub(r"\s+", " ", t.lower())
        if k and k not in seen:
            seen.add(k)
            titles.append(t)
    ai = [t for t in titles if is_ai_role(t)]
    ai_non_eng = [t for t in ai if not is_engineering_role(t)]
    return {
        "total": len(raw),
        "unique_titles": len(titles),
        "ai_total": len(ai),
        "ai_non_engineering": len(ai_non_eng),
        "ai_non_engineering_titles": ai_non_eng,
    }


def _norm_name(name):
    n = (name or "").lower()
    n = re.sub(r"\b(inc|llc|ltd|corp|corporation|co|plc|group|gmbh|sa)\b\.?", "", n)
    return re.sub(r"[^a-z0-9]", "", n)


def dedupe_orgs(orgs):
    seen, out = set(), []
    for o in orgs:
        dom = (o.get("primary_domain") or "").lower().strip()
        key = ("d", dom) if dom else ("n", _norm_name(o.get("name")))
        if key in seen:
            continue
        seen.add(key)
        out.append(o)
    return out


def score_org(industry, employees, postings, leader_titles, news_hits):
    """Inferred fit score for SignalAF (0-100). Every input is an observed API value;
    the weighting itself is SignalAF's judgment and is labeled as inferred."""
    s = 0
    parts = {}
    non_software = (industry or "").lower() not in _SOFTWARE_INDUSTRIES
    parts["non_software_industry"] = 20 if non_software else 0
    e = employees or 0
    parts["scale"] = 20 if e >= 1000 else 12 if e >= 200 else 5 if e >= 50 else 0
    n = postings.get("ai_non_engineering", 0)
    parts["ai_non_eng_hiring"] = min(30, n * 10)
    parts["ai_any_hiring"] = 5 if postings.get("ai_total", 0) > 0 else 0
    parts["ai_leadership"] = 15 if leader_titles else 0
    parts["public_evidence"] = min(10, (news_hits or 0) * 5)
    s = sum(parts.values())
    s = max(0, min(100, s))
    tier = "A" if s >= 70 else "B" if s >= 45 else "C"
    return {"score": s, "tier": tier, "components": parts}


def is_software_industry(industry):
    return (industry or "").lower().strip() in _SOFTWARE_INDUSTRIES


def is_news_hit(org_name, item):
    text = f"{item.get('title') or ''} {item.get('description') or ''}"
    key = re.sub(r"[^a-z0-9 ]", "", (org_name or "").lower()).split()
    if not key:
        return False
    return key[0] in text.lower() and bool(_AI.search(text))


# Ordered: the first matching function wins (specific functions before generic strategy words).
_FUNCTIONS = [
    ("Early Careers", r"\b(intern|internship|co-op|graduate|apprentice|studentship|phd student)\b"),
    ("Academia", r"\b(professor|lecturer|faculty|phd|postdoc\w*|teaching)\b"),
    ("Finance", r"\b(finance|financial|fp&a|accounting|accountant|treasury|tax|audit|auditor|controller|payroll|billing|investment)\b"),
    ("Legal, Risk & Security", r"\b(legal|counsel|compliance|risk|governance|privacy|regulatory|policy|ethics|responsible|security|grc|soc)\b"),
    ("Customer Service", r"\b(customer|support|service desk|care|cx|contact cent(er|re)|client service)\b"),
    ("Marketing & Sales", r"\b(marketing|sales|commercial|growth|brand|content|seo|aeo|geo|communications|go-to-market|gtm|account|business development)\b"),
    ("HR & People", r"\b(hr|human resources|people|talent|recruit\w*|workforce|employee experience)\b"),
    ("Clinical & Research", r"\b(clinical|medical|patient|health|healthcare|research|scientific|pharma\w*|nurs\w*|drug|pathology)\b"),
    ("Operations & Supply Chain", r"\b(operations?|ops|supply chain|logistics|procurement|manufactur\w*|plant|quality|finops|automation)\b"),
    ("Training & Enablement", r"\b(training|learning|enablement|curriculum|instructional|coach|literacy|champion|engagement)\b"),
    ("Design & Creative", r"\b(design|designer|ux|ui|artist|creative|motion graphic\w*)\b"),
    ("Data & Analytics", r"\b(data|analytics|analyst|bi|insights)\b"),
    ("Strategy & Transformation", r"\b(strategy|strategist|strategic|transformation|adoption|innovation|program|programme|portfolio|change|consult\w*|product|solutions?|value)\b"),
    ("AI Leadership", r"\b(head|director|vice president|vp|chief|lead|leader|manager|principal)\b"),
]
_FUNCTIONS = [(n, re.compile(p, re.I)) for n, p in _FUNCTIONS]


def job_function(title):
    t = title or ""
    for name, rx in _FUNCTIONS:
        if rx.search(t):
            return name
    return "Other"
