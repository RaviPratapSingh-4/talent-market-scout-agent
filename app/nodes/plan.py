import json

from langchain_core.messages import HumanMessage, SystemMessage

from app.config import COUNTRY_CURRENCY, SENIORITY_WORDS
from app.llm import call_structured
from app.models import SearchPlan
from app.prompts import PLAN_SYSTEM

def _strip(title):
    words = [w for w in title.lower().split() if w not in SENIORITY_WORDS]
    return " ".join(words)

def _clean_titles(titles):
    return list(dict.fromkeys(t for t in (_strip(x) for x in titles) if t))

def plan(state):
    req = state["request"]
    parsed, provider, failures = call_structured(
        SearchPlan, [SystemMessage(PLAN_SYSTEM), HumanMessage(json.dumps(req))])
    d = parsed.model_dump()
    d["title_variants"] = _clean_titles(d["title_variants"]) or [req["role"].lower()]
    d["fallback_title_variants"] = _clean_titles(d["fallback_title_variants"])
    d["min_postings"] = min(30, d["target_postings"])    # 30 = High-confidence threshold; niche roles may go lower
    d["currency"] = COUNTRY_CURRENCY[d["country"]]
    note = (f"Plan ({provider}): titles={d['title_variants']}, {d['location']} [{d['country']}], "
            f"last {d['max_days_old']} days, target {d['target_postings']}, market currency {d['currency']}")
    return {"search_plan": d, "run_notes": [note] + [f"LLM fallback: {f}" for f in failures]}