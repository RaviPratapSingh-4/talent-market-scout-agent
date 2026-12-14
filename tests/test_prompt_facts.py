from app.guard import facts_text

def _stats(salary):
    return {"volume": {"total_postings": 41, "distinct_employers": 35, "top_employers": []},
            "recency": {"last_7_days": 17, "last_14_days": 29, "last_30_days": 41, "dated_postings": 41},
            "salary": salary, "skills": {"postings_with_skills_analysed": 41, "top": []}}

def test_facts_do_not_leak_internal_status_words():
    sal = {"currency": "INR", "period": "annual", "status": "insufficient", "disclosure_pct": 9.8}
    text = facts_text({"role": "Data Analyst", "location": "Bangalore"}, {"title_variants": ["data analyst"]}, _stats(sal))
    assert "NOT ENOUGH pay data" in text
    assert "status" not in text.lower() and "insufficient" not in text.lower()
