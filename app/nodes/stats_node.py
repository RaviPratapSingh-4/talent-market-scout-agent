from app.nodes.clean import _matches
from app.stats import compute_stats

def compute_stats_node(state):
    plan = state["search_plan"]
    s = compute_stats(state["postings"], plan.get("currency"), state.get("skills_by_posting"))
    sal = s["salary"]
    fallback = set(plan.get("fallback_title_variants", []))
    primary = [v for v in plan.get("title_variants", []) if v not in fallback] or plan.get("title_variants", [])
    s["volume"]["primary_titles"] = primary
    s["volume"]["primary_title_postings"] = sum(_matches(p["title"], primary) for p in state["postings"])
    limits = []
    for l in state.get("fetch_log", []):
        got = l["pages_fetched"] * 50
        if l.get("api_total") and l["api_total"] > got:
            limits.append(f"'{l['what']}': analysed the first {got} of {l['api_total']} Adzuna matches")
    if sal["excluded_predicted"]:
        limits.append(f"{sal['excluded_predicted']} postings with Adzuna-estimated salaries were excluded")
    if sal["status"] == "insufficient":
        limits.append(f"Salary statistics withheld: {sal['reason']}")
    if sal["outlier_ids"]:
        limits.append(f"{len(sal['outlier_ids'])} salary value(s) excluded as >{10}x from the median")
    if sal["wide_range_count"]:
        limits.append(f"{sal['wide_range_count']} salary range(s) wider than 3x (max/min)")
    note = (f"Stats: {s['volume']['total_postings']} postings, {s['volume']['distinct_employers']} employers; "
            f"salary {sal['status']} (n={sal['n_comparable']}, disclosed {sal['disclosure_pct']}%)")
    return {"stats": s, "limitations": limits, "run_notes": [note]}