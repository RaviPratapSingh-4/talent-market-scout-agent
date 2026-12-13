import json
import pathlib

import pytest
from langchain_core.messages import AIMessage
from pydantic import ValidationError

import app.nodes.fetch as fetch_mod
import app.nodes.plan as plan_mod
import app.tools.adzuna as adz
from app.models import SearchPlan

FX = pathlib.Path(__file__).parent / "fixtures"
PLAN = {"title_variants": ["data analyst", "bi analyst"], "country": "in", "location": "Bangalore",
        "max_days_old": 30}

class FakeLLM:
    def __init__(self, calls):
        self.calls = calls
    def invoke(self, msgs):
        return AIMessage(content="", tool_calls=[
            {"name": "search_jobs", "args": a, "id": f"c{i}", "type": "tool_call"}
            for i, a in enumerate(self.calls)])

@pytest.fixture
def seen_calls(monkeypatch):
    seen = []
    def fake_fetch(country, what, where, max_days_old=30, max_pages=5, client=None):
        seen.append((country, what, where, max_days_old))
        return json.loads((FX / "in_data_analyst_bangalore.json").read_text())
    monkeypatch.setattr(adz, "fetch_postings", fake_fetch)
    return seen

def test_fetch_runs_llm_tool_calls_and_enforces_plan_fields(monkeypatch, seen_calls):
    llm = FakeLLM([{"what": "data analyst", "where": "WRONG", "country": "us"},
                   {"what": "Data Analyst"},                      # duplicate, skipped
                   {"what": "bi analyst"}])
    monkeypatch.setattr(fetch_mod, "run_tool_model", lambda msgs: (llm.invoke(msgs), "fake", []))
    out = fetch_mod.fetch({"search_plan": PLAN})
    assert seen_calls == [("in", "data analyst", "Bangalore", 30), ("in", "bi analyst", "Bangalore", 30)]
    assert len(out["raw_postings"]) == 402 and len(out["fetch_log"]) == 2
    assert any("corrected" in n for n in out["run_notes"])

def test_fetch_falls_back_when_llm_skips_the_tool(monkeypatch, seen_calls):
    monkeypatch.setattr(fetch_mod, "run_tool_model", lambda msgs: (FakeLLM([]).invoke(msgs), "fake", []))
    out = fetch_mod.fetch({"search_plan": PLAN})
    assert seen_calls == [("in", "data analyst", "Bangalore", 30)]
    assert any("no tool call" in n for n in out["run_notes"])

def test_plan_strips_seniority_and_derives_thresholds(monkeypatch):
    p = SearchPlan(title_variants=["Senior Data Analyst", "Data Analyst"],
                   fallback_title_variants=["BI Analyst"], country="IN",
                   location="Bangalore", target_postings=100)
    monkeypatch.setattr(plan_mod, "call_structured", lambda schema, msgs: (p, "fake-model", []))
    d = plan_mod.plan({"request": {"role": "Data Analyst", "location": "Bangalore"}})["search_plan"]
    assert d["title_variants"] == ["data analyst"] and d["country"] == "in"
    assert d["min_postings"] == 30 and d["currency"] == "INR"   # target 100 -> bar capped at 30
    
def test_plan_rejects_unknown_country():
    with pytest.raises(ValidationError):
        SearchPlan(title_variants=["x"], country="zz", location="y")
        
def test_plan_niche_role_lowers_the_bar(monkeypatch):
    p = SearchPlan(title_variants=["welder"], country="ca", location="Calgary", target_postings=20)
    monkeypatch.setattr(plan_mod, "call_structured", lambda schema, msgs: (p, "fake-model", []))
    d = plan_mod.plan({"request": {"role": "Welder", "location": "Calgary"}})["search_plan"]
    assert d["min_postings"] == 20