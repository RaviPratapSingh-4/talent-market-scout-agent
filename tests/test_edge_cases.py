"""Edge cases from the brief, all on mocks/fixtures (no API quota used)."""
import json
import pathlib

import httpx
import pytest
from langchain_core.messages import AIMessage
from langgraph.store.memory import InMemoryStore
from langgraph.types import Command

import app.llm as llm
import app.nodes.analyse as an
import app.nodes.brief as bn
import app.nodes.fetch as fetch_mod
import app.nodes.plan as plan_mod
import app.tools.adzuna as adz
from app.graph import build_graph
from app.models import PostingSkills, SearchPlan, SkillBatch
from app.stats import compute_stats, salary_stats

FX = pathlib.Path(__file__).parent / "fixtures"

# ---------- Adzuna HTTP failures ----------
def raw(i):
    return {"id": str(i), "title": "Data Analyst", "company": {"display_name": f"E{i}"},
            "created": "2026-12-10T00:00:00Z", "description": "SQL", "location": {"display_name": "X"},
            "redirect_url": "http://x"}

def client(handler):
    return httpx.Client(transport=httpx.MockTransport(handler))

@pytest.fixture(autouse=True)
def _env(monkeypatch):
    monkeypatch.setenv("ADZUNA_APP_ID", "id")
    monkeypatch.setenv("ADZUNA_APP_KEY", "key")
    monkeypatch.setattr(adz.time, "sleep", lambda s: None)
    monkeypatch.setattr(llm, "RETRY_WAIT", 0)
    llm._cool_until.clear()

def test_rate_limit_then_success():
    calls = []
    def h(req):
        calls.append(1)
        return httpx.Response(429, headers={"Retry-After": "1"}) if len(calls) == 1 else \
            httpx.Response(200, json={"count": 2, "results": [raw(1), raw(2)]})
    out = adz.fetch_postings("in", "data analyst", "Bangalore", client=client(h))
    assert len(out["postings"]) == 2 and out["log"]["errors"] == []

def test_persistent_503_returns_empty_with_error_not_a_crash():
    out = adz.fetch_postings("in", "x", "y", client=client(lambda r: httpx.Response(503)))
    assert out["postings"] == [] and "unavailable" in out["log"]["errors"][0]

def test_timeouts_are_retried_then_reported():
    def h(req):
        raise httpx.ConnectTimeout("slow")
    out = adz.fetch_postings("in", "x", "y", client=client(h))
    assert out["postings"] == [] and "timeout" in out["log"]["errors"][0]

def test_bad_credentials_raise_immediately():
    with pytest.raises(adz.AdzunaError) as e:
        adz.fetch_postings("in", "x", "y", client=client(lambda r: httpx.Response(401)))
    assert e.value.kind == "auth"

def test_failure_on_page_two_keeps_page_one():
    def h(req):
        if req.url.path.endswith("/1"):
            return httpx.Response(200, json={"count": 500, "results": [raw(i) for i in range(50)]})
        return httpx.Response(500)
    out = adz.fetch_postings("in", "x", "y", client=client(h))
    assert len(out["postings"]) == 50 and out["log"]["errors"]

def test_invalid_json_and_malformed_postings():
    out = adz.fetch_postings("in", "x", "y", client=client(lambda r: httpx.Response(200, text="<html>")))
    assert out["postings"] == [] and "bad_response" in out["log"]["errors"][0]
    ok = {"count": 3, "results": [raw(1), {"title": "no id"}, {"id": "9"}]}
    out = adz.fetch_postings("in", "x", "y", client=client(lambda r: httpx.Response(200, json=ok)))
    assert len(out["postings"]) == 1 and out["log"]["dropped_invalid"] == 2

def test_fetch_node_survives_one_failed_search(monkeypatch):
    plan = {"title_variants": ["a", "b"], "country": "us", "location": "Texas", "max_days_old": 30}
    def fake(country, what, where, max_days_old=30, max_pages=5, client=None):
        if what == "a":
            raise adz.AdzunaError("unavailable", "down")
        return json.loads((FX / "us_engineer_texas.json").read_text())
    monkeypatch.setattr(adz, "fetch_postings", fake)
    msg = AIMessage(content="", tool_calls=[{"name": "search_jobs", "args": {"what": w}, "id": w,
                                             "type": "tool_call"} for w in ("a", "b")])
    monkeypatch.setattr(fetch_mod, "run_tool_model", lambda m: (msg, "fake", []))
    out = fetch_mod.fetch({"search_plan": plan})
    assert len(out["raw_postings"]) == 100 and any(l["errors"] for l in out["fetch_log"])

# ---------- salary and stats edge cases ----------
def sp(i, v):
    return {"id": str(i), "salary_min": v, "salary_max": v, "salary_is_predicted": False}

def test_hourly_looking_values_are_excluded_not_mixed_in():
    ps = [sp(i, 100000 + i * 1000) for i in range(12)] + [sp(50, 25), sp(51, 30), sp(52, 45)]
    s = salary_stats(ps, "USD")
    assert s["n_comparable"] == 12 and sorted(s["outlier_ids"]) == ["50", "51", "52"]
    assert 100000 < s["median"] < 112000

def test_no_salary_at_all_and_empty_input():
    s = compute_stats([{"id": "1", "employer": "A", "created": "2026-12-10T00:00:00Z"}], "INR", {})
    assert s["salary"]["status"] == "insufficient" and s["salary"]["disclosure_pct"] == 0.0
    e = compute_stats([], "INR", {})
    assert e["volume"]["total_postings"] == 0 and e["salary"]["status"] == "insufficient"

# ---------- more than 200 postings ----------
def test_over_200_postings_are_split_into_chunks_and_merged(monkeypatch):
    posts = [{"id": str(i), "title": "Data Analyst", "description": "Python"} for i in range(450)]
    calls = []
    def fake(schema, msgs):
        calls.append(1)
        import re
        ids = re.findall(r"^ID: (\S+)", msgs[-1].content, re.M)
        return SkillBatch(postings=[PostingSkills(id=i, skills=["Python"]) for i in ids]), "fake", []
    monkeypatch.setattr(an, "call_structured", fake)
    out = an.analyse({"postings": posts})
    expected = sum(-(-n // an.BATCH) for n in (200, 200, 50))
    assert len(calls) == expected and len(out["skills_by_posting"]) == 450
    assert any("3 chunk(s)" in n for n in out["run_notes"])

# ---------- malformed LLM output ----------
class FakeModel:
    def __init__(self, outputs):
        self.outputs, self.seen = list(outputs), []
    def with_structured_output(self, schema, include_raw=True, **kw):
        return self
    def invoke(self, msgs):
        self.seen.append(msgs)
        return self.outputs.pop(0)

def test_malformed_output_gets_one_feedback_retry(monkeypatch):
    good = SkillBatch(postings=[])
    m = FakeModel([{"parsed": None, "parsing_error": "bad json"}, {"parsed": good}])
    monkeypatch.setattr(llm, "_providers", lambda: [("fake", lambda: m)])
    parsed, provider, _ = llm.call_structured(SkillBatch, ["hi"])
    assert parsed is good and "invalid" in m.seen[1][-1].content

def test_malformed_twice_raises(monkeypatch):
    bad = {"parsed": None, "parsing_error": "bad"}
    monkeypatch.setattr(llm, "_providers", lambda: [("fake", lambda: FakeModel([bad, bad]))])
    with pytest.raises(ValueError):
        llm.call_structured(SkillBatch, ["hi"])

# ---------- whole graph: pause, vague answer, empty results ----------
PLAN = SearchPlan(title_variants=["engineer"], country="us", location="Texas",
                  broader_location=None, max_days_old=30, target_postings=100)

def wire(monkeypatch, postings_result):
    monkeypatch.setattr(plan_mod, "call_structured", lambda s, m: (PLAN, "fake", []))
    msg = AIMessage(content="", tool_calls=[{"name": "search_jobs", "args": {"what": "engineer"},
                                             "id": "1", "type": "tool_call"}])
    monkeypatch.setattr(fetch_mod, "run_tool_model", lambda m: (msg, "fake", []))
    monkeypatch.setattr(adz, "fetch_postings", lambda *a, **k: postings_result)
    import re
    def skills(schema, msgs):
        ids = re.findall(r"^ID: (\S+)", msgs[-1].content, re.M)
        return SkillBatch(postings=[PostingSkills(id=i, skills=[]) for i in ids]), "fake", []
    monkeypatch.setattr(an, "call_structured", skills)
    def down(schema, msgs):
        raise RuntimeError("llm down")
    monkeypatch.setattr(bn, "call_structured", down)

def test_graph_pauses_resumes_same_thread_and_notes_vague_answer(monkeypatch):
    wire(monkeypatch, json.loads((FX / "us_engineer_texas.json").read_text()))
    g = build_graph(InMemoryStore())
    cfg = {"configurable": {"thread_id": "t"}}
    out = g.invoke({"user_id": "u", "request": {"role": "Engineer", "location": "Texas"}}, cfg)
    assert out["__interrupt__"] and "brief" not in out
    out = g.invoke(Command(resume={"skipped": True}), cfg)    # vague: no answers (NEVER resume with {})
    assert "__interrupt__" not in out and out["brief"]["recommendations"]
    assert any("stayed generic" in l for l in out["brief"]["run_notes"]["limitations"])

def test_graph_with_zero_results_broadens_twice_and_still_returns_a_brief(monkeypatch):
    wire(monkeypatch, {"postings": [], "log": {"pages_fetched": 1, "api_total": 0, "errors": [],
                                               "what": "engineer"}})
    g = build_graph(InMemoryStore())
    out = g.invoke({"user_id": "u", "request": {"role": "Data Engineer", "location": "Tinytown"}},
                   {"configurable": {"thread_id": "z"}})
    b = out["brief"]
    assert out["retry_count"] == 2 and b["run_notes"]["postings_analysed"] == 0
    assert any("Only 0 usable postings" in l for l in b["run_notes"]["limitations"])
    assert b["recommendations"]["salary_band"]["status"] == "insufficient"
