import pytest

import app.nodes.brief as bn
from app.guard import allowed_numbers, bad_numbers, check_prose
from app.insights import build_insights, confidence, hiring_outlook
from app.models import BriefProse
from app.stats import compute_stats

PLAN = {"title_variants": ["data analyst"], "location": "Bangalore", "max_days_old": 30, "currency": "INR"}
REQ = {"role": "Data Analyst", "location": "Bangalore"}

def mk(n, employers=12, with_salary=0, created="2026-12-10T00:00:00Z"):
    ps = []
    for i in range(n):
        p = {"id": str(i), "title": "Data Analyst", "employer": f"Emp{i % employers}", "created": created,
             "description": "SQL and Python", "location": "Bangalore", "url": f"http://x/{i}"}
        if i < with_salary:
            p.update(salary_min=1_000_000 + i * 10_000, salary_max=1_000_000 + i * 10_000)
        ps.append(p)
    return ps

def state_for(ps):
    skills = {p["id"]: ["SQL", "Python"] for p in ps}
    return {"request": REQ, "search_plan": PLAN, "postings": ps, "limitations": ["x", "x"],
            "stats": compute_stats(ps, "INR", skills), "run_notes": [], "fetch_log": []}

def test_confidence_thresholds_and_drop():
    assert [confidence(n) for n in (0, 9, 10, 29, 30, 500)] == ["Low", "Low", "Medium", "Medium", "High", "High"]
    assert confidence(40, drop=1) == "Medium" and confidence(3, drop=1) == "Low"

@pytest.mark.parametrize("n,e,expect", [(10, 5, "Favourable"), (49, 30, "Favourable"), (80, 9, "Favourable"),
                                        (50, 10, "Competitive"), (199, 40, "Competitive"),
                                        (200, 25, "Hard to fill"), (300, 15, "Competitive")])
def test_outlook_rules(n, e, expect):
    assert hiring_outlook({"total_postings": n, "distinct_employers": e}).rating == expect

def test_salary_insight_drops_level_when_disclosure_low():
    st = state_for(mk(100, with_salary=30))
    sal = [i for i in build_insights(st["postings"], st["stats"]) if i.kind == "salary"][0]
    assert sal.supporting_postings == 30 and sal.confidence == "High"       # 30% disclose
    st = state_for(mk(200, with_salary=30))
    sal = [i for i in build_insights(st["postings"], st["stats"]) if i.kind == "salary"][0]
    assert sal.confidence == "Medium"                                       # 15% disclose -> drop

def test_insufficient_salary_is_said_plainly():
    st = state_for(mk(60, with_salary=3))
    sal = [i for i in build_insights(st["postings"], st["stats"]) if i.kind == "salary"][0]
    assert "not possible" in sal.text and sal.confidence == "Low"

def test_guard_flags_invented_numbers_and_ignores_names():
    st = state_for(mk(60, with_salary=12))
    allowed = allowed_numbers(st["stats"], PLAN)
    assert bad_numbers("60 postings from 12 employers", allowed) == []
    assert bad_numbers("About 75 postings", allowed) == ["75"]
    assert bad_numbers("Uses S3 and 3M tools, 60 postings", allowed, names=["S3", "3M"]) == []

def good():
    return BriefProse(summary="60 Data Analyst postings from 12 employers were analysed. SQL and Python lead.",
                      recommended_title="Senior Data Analyst", lead_skills=["sql", "Python"])

def run(monkeypatch, outcomes):
    it = iter(outcomes)
    def fake(schema, msgs):
        o = next(it)
        if isinstance(o, Exception):
            raise o
        return o, "fake", []
    monkeypatch.setattr(bn, "call_structured", fake)
    return bn.brief(state_for(mk(60, with_salary=12)))

def test_brief_uses_llm_prose_when_valid(monkeypatch):
    out = run(monkeypatch, [good()])
    b = out["brief"]
    assert b["summary_source"] == "llm:fake" and b["recommendations"]["lead_skills"] == ["SQL", "Python"]
    assert b["hiring_outlook"]["rating"] == "Competitive" and "## Hiring outlook" in out["brief_markdown"]
    assert b["run_notes"]["limitations"] == ["x"] and len(b["evidence"]) == 60

def test_brief_retries_once_then_accepts(monkeypatch):
    bad = BriefProse(summary="About 75 postings exist. Great market.", recommended_title="Data Analyst")
    out = run(monkeypatch, [bad, good()])
    assert out["brief"]["summary_source"] == "llm:fake"
    assert any("Number guard rejected" in n for n in out["run_notes"])

def test_brief_falls_back_to_template_after_two_bad_answers(monkeypatch):
    bad = BriefProse(summary="About 75 postings exist. Great market.", recommended_title="Data Analyst")
    out = run(monkeypatch, [bad, bad])
    b = out["brief"]
    assert b["summary_source"] == "template" and "60 relevant" in b["summary"]
    assert b["recommendations"]["job_titles"] == ["Data Analyst"] and b["recommendations"]["lead_skills"]

def test_brief_survives_llm_outage(monkeypatch):
    out = run(monkeypatch, [RuntimeError("all providers failed")])
    assert out["brief"]["summary_source"] == "template"

def test_brief_with_no_salary_no_skills(monkeypatch):
    st = state_for(mk(5))
    st["stats"] = compute_stats(st["postings"], "INR", {})
    monkeypatch.setattr(bn, "call_structured", lambda s, m: (_ for _ in ()).throw(RuntimeError("down")))
    b = bn.brief(st)["brief"]
    assert b["recommendations"]["salary_band"]["status"] == "insufficient"
    assert b["hiring_outlook"]["rating"] == "Favourable" and "Very small sample" in b["hiring_outlook"]["reason"]

def test_requested_currency_that_differs_is_disclosed_not_converted(monkeypatch):
    st = state_for(mk(60, with_salary=12))
    st["request"] = {**REQ, "currency": "USD"}
    monkeypatch.setattr(bn, "call_structured", lambda s, m: (_ for _ in ()).throw(RuntimeError("down")))
    a = bn.brief(st)["brief"]["run_notes"]["assumptions"]
    assert any("USD' was requested" in x and "no conversion" in x for x in a)

def test_broadened_titles_are_disclosed_in_the_demand_insight():
    from app.nodes.stats_node import compute_stats_node
    ps = mk(40)
    ps[0]["title"] = ps[1]["title"] = "Data Scientist"
    plan = {**PLAN, "title_variants": ["data analyst", "data scientist"], "fallback_title_variants": ["data scientist"]}
    st = {"search_plan": plan, "postings": ps, "skills_by_posting": {}, "fetch_log": []}
    stats = compute_stats_node(st)["stats"]
    assert stats["volume"]["primary_title_postings"] == 38
    demand = build_insights(ps, stats)[0]
    assert "Only 38 match" in demand.text and "other 2 match" in demand.text

def test_guard_accepts_rounded_and_label_numbers():
    allowed = allowed_numbers({"salary": {"median": 145012.5, "pct": 16.04}}, PLAN)
    assert bad_numbers("median USD 145,012 or 145,013, middle 50%, 16.0%", allowed) == []
    assert bad_numbers("median USD 150,000", allowed) == ["150,000"]

def test_acronyms_in_titles():
    assert bn._title("etl engineer") == "ETL Engineer" and bn._title("data analyst") == "Data Analyst"
