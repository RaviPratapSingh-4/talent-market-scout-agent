import re

from langchain_core.messages import HumanMessage

import app.nodes.analyse as an
from app.models import PostingSkills, SkillBatch

def P(i, text):
    return {"id": str(i), "title": "Data Analyst", "description": text}

def test_validate_rejects_invented_ids_and_ungrounded_skills_but_accepts_aliases():
    batch = [P(1, "We use Postgres and Python daily."), P(2, "Excel reporting.")]
    parsed = SkillBatch(postings=[
        PostingSkills(id="1", skills=["PostgreSQL", "Python", "Kubernetes"]),   # k8s never mentioned
        PostingSkills(id="2", skills=["Excel", "Tableau"]),                     # tableau never mentioned
        PostingSkills(id="999", skills=["Python"])])                            # invented ID
    out, dropped = an.validate_batch(parsed, batch)
    assert out == {"1": ["PostgreSQL", "Python"], "2": ["Excel"]} and dropped == 2

def test_analyse_batches_merges_and_survives_a_failed_batch(monkeypatch):
    posts = [P(i, "Python and SQL required") for i in range(60)]
    calls = []
    def fake(schema, msgs):
        calls.append(1)
        if len(calls) == 1:
            raise RuntimeError("provider down")
        ids = re.findall(r"^ID: (\S+)", msgs[-1].content, re.M)
        return SkillBatch(postings=[PostingSkills(id=i, skills=["Python", "SQL"]) for i in ids]), "fake", []
    monkeypatch.setattr(an, "call_structured", fake)
    out = an.analyse({"postings": posts})
    n_batches = -(-60 // an.BATCH)                           # ceiling division
    assert len(calls) == n_batches
    assert len(out["skills_by_posting"]) == 60 - an.BATCH    # first batch failed
    assert any(f"{an.BATCH} of 60" in l for l in out["limitations"])
    
def test_title_words_are_not_skills_but_tools_in_the_title_are():
    batch = [{"id": "1", "title": "Business Intelligence Analyst", "description": "Build reports."},
             {"id": "2", "title": "Power BI Developer", "description": "Build reports."}]
    parsed = SkillBatch(postings=[PostingSkills(id="1", skills=["Business Intelligence"]),
                                  PostingSkills(id="2", skills=["Power BI"])])
    out, dropped = an.validate_batch(parsed, batch)
    assert out == {"1": [], "2": ["Power BI"]} and dropped == 1