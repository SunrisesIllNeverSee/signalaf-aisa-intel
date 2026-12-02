import pytest

from src.intel import (
    is_ai_role,
    is_engineering_role,
    classify_postings,
    dedupe_orgs,
    score_org,
)
from src.aisa_client import Ledger, BudgetExceeded


def test_ai_role_detected_in_business_title():
    assert is_ai_role("AI Enablement Lead, Finance")
    assert is_ai_role("Generative AI Program Manager")
    assert is_ai_role("Head of Artificial Intelligence Adoption")


def test_ai_word_inside_other_word_is_not_ai():
    assert not is_ai_role("Retail Sales Associate")
    assert not is_ai_role("Chair of the Board")


def test_engineering_titles_flagged():
    assert is_engineering_role("Senior Machine Learning Engineer")
    assert is_engineering_role("Software Developer")
    assert not is_engineering_role("AI Enablement Lead, Finance")


def test_classify_postings_counts_non_engineering_ai_roles():
    postings = [
        {"title": "AI Enablement Lead, HR"},
        {"title": "ML Engineer"},
        {"title": "Store Manager"},
        {"title": "GenAI Adoption Manager"},
    ]
    c = classify_postings(postings)
    assert c["total"] == 4
    assert c["ai_total"] == 3
    assert c["ai_non_engineering"] == 2
    assert c["ai_non_engineering_titles"] == ["AI Enablement Lead, HR", "GenAI Adoption Manager"]


def test_dedupe_by_domain_then_name():
    orgs = [
        {"id": "1", "name": "Acme", "primary_domain": "acme.com"},
        {"id": "2", "name": "ACME Inc", "primary_domain": "acme.com"},
        {"id": "3", "name": "Beta", "primary_domain": None},
        {"id": "4", "name": "beta", "primary_domain": None},
        {"id": "5", "name": "Gamma", "primary_domain": "gamma.io"},
    ]
    out = dedupe_orgs(orgs)
    assert [o["id"] for o in out] == ["1", "3", "5"]


def test_score_rewards_non_engineering_ai_hiring_and_leaders():
    strong = score_org(
        industry="financial services",
        employees=5000,
        postings={"ai_non_engineering": 3, "ai_total": 4},
        leader_titles=["Chief AI Officer"],
        news_hits=2,
    )
    weak = score_org(
        industry="computer software",
        employees=40,
        postings={"ai_non_engineering": 0, "ai_total": 0},
        leader_titles=[],
        news_hits=0,
    )
    assert strong["score"] > weak["score"]
    assert 0 <= weak["score"] <= 100 and 0 <= strong["score"] <= 100
    assert strong["tier"] == "A"
    assert weak["tier"] == "C"


def test_ledger_blocks_call_that_would_exceed_cap():
    led = Ledger(cap_usd=0.05)
    led.reserve("a", 0.02)
    led.record("a", 0.02, status=200, ms=10)
    led.reserve("b", 0.02)
    led.record("b", 0.02, status=200, ms=10)
    with pytest.raises(BudgetExceeded):
        led.reserve("c", 0.02)
    assert led.spent_usd == pytest.approx(0.04)


def test_ledger_does_not_bill_failed_calls():
    led = Ledger(cap_usd=1.0)
    led.reserve("a", 0.02)
    led.record("a", 0.02, status=500, ms=10)
    assert led.spent_usd == 0
    assert led.rows[0]["billed_est_usd"] == 0


def test_ledger_uses_actual_cost_header_when_present():
    led = Ledger(cap_usd=1.0)
    led.record("a", 0.02, status=200, ms=5, cost_headers={"x-aisa-customer-cost-micros-usd": "12000"})
    assert led.rows[0]["actual_usd"] == pytest.approx(0.012)
    assert led.spent_usd == pytest.approx(0.012)


def test_news_hit_needs_org_name_and_ai_term():
    from src.intel import is_news_hit
    assert is_news_hit("PepsiCo", {"title": "PepsiCo rolls out generative AI to 30,000 staff"})
    assert not is_news_hit("PepsiCo", {"title": "PepsiCo quarterly earnings beat"})
    assert not is_news_hit("PepsiCo", {"title": "Coca-Cola deploys AI agents"})


def test_software_industry_check():
    from src.intel import is_software_industry
    assert is_software_industry("Information Technology & Services")
    assert not is_software_industry("Food & Beverages")
    assert not is_software_industry(None)


def test_duplicate_posting_titles_count_once():
    postings = [{"title": "AI Governance Manager"}, {"title": "AI Governance Manager "},
                {"title": "ai governance manager"}, {"title": "GenAI Adoption Lead"}]
    c = classify_postings(postings)
    assert c["total"] == 4
    assert c["unique_titles"] == 2
    assert c["ai_total"] == 2
    assert c["ai_non_engineering"] == 2
