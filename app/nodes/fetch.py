import json

from langchain_core.messages import HumanMessage, SystemMessage

from app.llm import invoke_with_fallback
from app.prompts import FETCH_SYSTEM
from app.tools.adzuna import AdzunaError, search_jobs

MAX_CALLS = 3

def run_tool_model(messages):
    return invoke_with_fallback(lambda m: m.bind_tools([search_jobs]), messages)

def fetch(state):
    plan = state["search_plan"]
    ctx = {k: plan[k] for k in ("title_variants", "country", "location", "max_days_old")}
    ctx["attempt"] = state.get("retry_count", 0)
    msg, provider, failures = run_tool_model(
        [SystemMessage(FETCH_SYSTEM), HumanMessage(json.dumps(ctx))])
    notes = [f"LLM fallback: {f}" for f in failures]
    calls = [c for c in (msg.tool_calls or []) if c.get("name") == "search_jobs"]
    if not calls:                                   # model skipped the tool: deterministic default
        calls = [{"name": "search_jobs", "id": "default", "type": "tool_call",
                  "args": {"what": plan["title_variants"][0]}}]
        notes.append("LLM made no tool call; ran a default search from the plan")

    raw, logs, seen, overridden = [], [], set(), 0
    for c in calls:
        if len(seen) >= MAX_CALLS:
            break
        # the LLM chooses WHAT to search; where/country/date window come from the plan
        args = {"what": c["args"].get("what") or plan["title_variants"][0],
                "where": plan["location"], "country": plan["country"],
                "max_days_old": plan["max_days_old"]}
        if (c["args"].get("country"), c["args"].get("where")) != (args["country"], args["where"]):
            overridden += 1
        key = args["what"].strip().lower()
        if key in seen:
            continue
        seen.add(key)
        try:
            tm = search_jobs.invoke({**c, "args": args})
        except AdzunaError as e:
            if e.kind == "auth":
                raise                                # retrying cannot fix bad credentials
            logs.append({**args, "pages_fetched": 0, "api_total": None, "errors": [str(e)]})
            continue
        raw += tm.artifact["postings"]
        logs.append(tm.artifact["log"])
    if overridden:
        notes.append(f"{overridden} tool call(s) had country/location corrected to match the plan")
    totals = [l["api_total"] for l in logs if l.get("api_total") is not None]
    notes.append(f"Fetch ({provider}): {len(logs)} search call(s), {len(raw)} postings pulled"
                 + (f"; Adzuna reports up to {max(totals)} matches" if totals else ""))
    return {"raw_postings": raw, "fetch_log": logs, "run_notes": notes}