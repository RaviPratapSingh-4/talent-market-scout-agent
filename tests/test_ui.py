import json
import pathlib
import re

import pytest
from langchain_core.messages import AIMessage

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest

import app.nodes.analyse as an
import app.nodes.brief as bn
import app.nodes.fetch as fetch_mod
import app.nodes.plan as plan_mod
import app.tools.adzuna as adz
from app.models import PostingSkills, SearchPlan, SkillBatch

FX = pathlib.Path(__file__).parent / "fixtures"
APP = str(pathlib.Path(__file__).parent.parent / "streamlit_app.py")

@pytest.fixture
def fakes(monkeypatch, tmp_path):
    monkeypatch.setenv("PREFS_DB", str(tmp_path / "ui.sqlite"))
    monkeypatch.delenv("DATABASE_URL", raising=False)
    plan = SearchPlan(title_variants=["engineer"], country="us", location="Texas", target_postings=100)
    monkeypatch.setattr(plan_mod, "call_structured", lambda s, m: (plan, "fake", []))
    msg = AIMessage(content="", tool_calls=[{"name": "search_jobs", "args": {"what": "engineer"},
                                             "id": "1", "type": "tool_call"}])
    monkeypatch.setattr(fetch_mod, "run_tool_model", lambda m: (msg, "fake", []))
    data = json.loads((FX / "us_engineer_texas.json").read_text())
    monkeypatch.setattr(adz, "fetch_postings", lambda *a, **k: data)
    def skills(schema, msgs):
        ids = re.findall(r"^ID: (\S+)", msgs[-1].content, re.M)
        return SkillBatch(postings=[PostingSkills(id=i, skills=[]) for i in ids]), "fake", []
    monkeypatch.setattr(an, "call_structured", skills)
    def down(schema, msgs):
        raise RuntimeError("llm down")
    monkeypatch.setattr(bn, "call_structured", down)

def test_form_pause_resume_and_result(fakes):
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert not at.exception
    at.text_input(key="role").set_value("Engineer")
    at.text_input(key="location").set_value("Texas")
    at.button(key="start").click().run()
    assert not at.exception and at.session_state["phase"] == "clarify"     # paused on a generic role
    assert at.text_input(key="ans_role_type")
    at.text_input(key="ans_role_type").set_value("Data Engineer")
    at.button(key="resume").click().run()
    assert not at.exception and at.session_state["phase"] == "done"
    assert at.session_state["result"]["brief"]["hiring_outlook"]["rating"]
    assert any("Processing log" in e.label for e in at.expander)               # log is collapsed, not dropped

def test_blank_answers_still_resume(fakes):
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.text_input(key="role").set_value("Engineer")
    at.text_input(key="location").set_value("Texas")
    at.button(key="start").click().run()
    at.button(key="resume").click().run()                                   # all answers blank
    assert not at.exception and at.session_state["phase"] == "done"

def test_missing_fields_do_not_start_a_run(fakes):
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.button(key="start").click().run()
    assert at.session_state["phase"] == "form" and at.warning
