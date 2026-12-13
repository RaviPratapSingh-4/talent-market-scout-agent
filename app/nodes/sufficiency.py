MAX_RETRIES = 2

def check_sufficiency(state):
    n = len(state.get("postings", []))
    need = state.get("search_plan", {}).get("min_postings", 30)
    ok = n >= need
    out = {"sufficient": ok}
    if not ok and state.get("retry_count", 0) >= MAX_RETRIES:
        out["limitations"] = [f"Only {n} usable postings (target {need}) after {MAX_RETRIES} "
                              f"broadening attempts; treat results as low confidence."]
    return out

def route_after_check(state):
    if state["sufficient"] or state.get("retry_count", 0) >= MAX_RETRIES:
        return "analyse"
    return "broaden"

def broaden(state):
    plan = dict(state.get("search_plan", {}))
    rc = state.get("retry_count", 0) + 1
    if rc == 1:    # widen time window and add alternative titles
        plan["max_days_old"] = 90
        merged = plan.get("title_variants", []) + plan.get("fallback_title_variants", [])
        plan["title_variants"] = list(dict.fromkeys(merged))
        what = "date range widened to 90 days and alternative job titles added"
    else:          # widen date range, and geography if we have a broader location
        plan["max_days_old"] = max(plan.get("max_days_old", 90), 180)
        if plan.get("broader_location"):
            plan["location"] = plan["broader_location"]
            what = f"location widened to '{plan['location']}' and date range to 180 days"
        else:
            what = "date range widened to 180 days (no broader location available)"
    note = f"Broadening attempt {rc}: {what}"
    return {"search_plan": plan, "retry_count": rc, "run_notes": [note], "limitations": [note]}