import json

from langchain_core.messages import HumanMessage, SystemMessage

from app.llm import _gemini, _groq
from app.models import SearchPlan
from app.prompts import PLAN_SYSTEM

req = json.dumps({"role": "Data Analyst", "location": "Bangalore"})
for name, make in [("gemini", _gemini), ("groq", _groq)]:
    try:
        m = make().with_structured_output(SearchPlan, include_raw=True)
        out = m.invoke([SystemMessage(PLAN_SYSTEM), HumanMessage(req)])
        print(name, "OK | parsed:", out["parsed"] is not None, "| parse error:", out.get("parsing_error"))
    except Exception as e:
        print(name, "FAILED:", type(e).__name__, str(e)[:400])