from src.aisa_client import Ledger
from src.profile import profile_domain


class FakeClient:
    def __init__(self, responses):
        self.responses = responses
        self.calls = []
        self.ledger = Ledger(cap_usd=1.0)

    def call(self, method, path, price_key, params=None, body=None):
        self.calls.append(price_key)
        return self.responses[price_key]


def test_profile_domain_chains_four_apis_and_separates_verified_from_inferred():
    c = FakeClient({
        "apollo/organizations/enrich": {"organization": {
            "id": "org1", "name": "HSBC", "industry": "financial services",
            "estimated_num_employees": 209000, "primary_domain": "hsbc.com"}},
        "apollo/job_postings": {"organization_job_postings": [
            {"title": "AI Governance Manager"}, {"title": "AI Governance Manager"},
            {"title": "ML Engineer"}, {"title": "Branch Manager"}]},
        "apollo/mixed_people/api_search": {"people": [
            {"title": "AI Transformation Lead", "first_name": "X", "email": "x@hsbc.com"}]},
        "brave/news/search": {"results": [
            {"title": "HSBC rolls out generative AI to staff", "url": "https://n/1", "age": "1d"},
            {"title": "HSBC quarterly results", "url": "https://n/2"}]},
    })
    r = profile_domain(c, "hsbc.com")
    assert c.calls == ["apollo/organizations/enrich", "apollo/job_postings",
                       "apollo/mixed_people/api_search", "brave/news/search"]
    v = r["verified"]
    assert r["name"] == "HSBC" and v["industry"] == "financial services"
    assert v["job_postings"]["ai_non_engineering"] == 1
    assert v["job_postings"]["ai_total"] == 2
    assert v["decision_maker_titles"] == ["AI Transformation Lead"]
    assert "x@hsbc.com" not in str(r)  # no personal data kept
    assert [n["url"] for n in v["news_evidence"]] == ["https://n/1"]
    assert r["inferred"]["tier"] in ("A", "B", "C")
    assert len(r["provenance"]) == 4


def test_profile_domain_reports_unknown_domain_without_further_calls():
    c = FakeClient({"apollo/organizations/enrich": {"_error": True, "status": 404, "body": {}}})
    r = profile_domain(c, "no-such-company.example")
    assert r["error"]
    assert c.calls == ["apollo/organizations/enrich"]
