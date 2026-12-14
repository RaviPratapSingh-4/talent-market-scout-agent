"""Number guard: the LLM may only write numbers that exist in the computed stats."""
import math
import re

NUM = re.compile(r"(?<![A-Za-z\d.,])\d+(?:,\d{3})*(?:\.\d+)?")

def _collect(x, out):
    if isinstance(x, bool):
        return
    if isinstance(x, (int, float)):
        out.add(float(x))
        if isinstance(x, float):                     # text shows rounded figures: 145012.5 -> '145,012' or '145,013'
            out.update({float(round(x)), round(x, 1), float(math.floor(x)), float(math.ceil(x))})
    elif isinstance(x, dict):
        for v in x.values():
            _collect(v, out)
    elif isinstance(x, list):
        for v in x:
            _collect(v, out)

def allowed_numbers(stats, plan):
    out = set()
    _collect(stats, out)
    out.add(float(plan.get("max_days_old", 0)))
    out.update({7.0, 14.0, 30.0, 50.0})                    # window labels: 'last 14 days', 'middle 50%'
    return out

def bad_numbers(text, allowed, names=()):
    for n in sorted(set(filter(None, names)), key=len, reverse=True):
        text = text.replace(n, " ")                 # 'S3', '3M', 'Tata 1mg' are names, not claims
    bad = []
    for m in NUM.findall(text):
        v = float(m.replace(",", ""))
        if not any(abs(v - a) <= 0.05 for a in allowed):
            bad.append(m)
    return bad

def n_sentences(text):
    return len([s for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s])

def facts_text(request, plan, stats):
    vol, rec, sal, sk = stats["volume"], stats["recency"], stats["salary"], stats["skills"]
    cur = sal["currency"]
    if sal["status"] == "ok":
        s = (f"enough pay data to report; median={cur} {sal['median']:,.0f}; middle 50% = {cur} {sal['p25']:,.0f} to "
             f"{cur} {sal['p75']:,.0f}; comparable salaries n={sal['n_comparable']}; "
             f"share of postings disclosing pay={sal['disclosure_pct']}%")
    else:
        s = f"NOT ENOUGH pay data to report a median; share of postings disclosing pay={sal['disclosure_pct']}%"
    skills = "; ".join(f"{x['skill']}={x['count']} postings ({x['pct']}%)" for x in sk["top"][:10]) or "none"
    emps = "; ".join(f"{t['employer']} ({t['count']})" for t in vol["top_employers"][:5]) or "none"
    return (f"ROLE: {request.get('role')} | LOCATION: {request.get('location')}\n"
            f"SEARCH TITLE VARIANTS: {', '.join(plan['title_variants'])}\n"
            f"Postings analysed: {vol['total_postings']}; distinct employers: {vol['distinct_employers']}; "
            f"matching the requested titles exactly: {vol.get('primary_title_postings', vol['total_postings'])}\n"
            f"Posted in last 7/14/30 days: {rec['last_7_days']}/{rec['last_14_days']}/{rec['last_30_days']} "
            f"(of {rec['dated_postings']} dated)\n"
            f"Salary ({sal['period']}, {cur}): {s}\n"
            f"Skills (of {sk['postings_with_skills_analysed']} postings analysed): {skills}\n"
            f"Top employers: {emps}")

def check_prose(prose, request, plan, stats):
    """Returns a list of problems; empty list means the LLM prose is safe to publish."""
    problems = []
    top = [x["skill"] for x in stats["skills"]["top"]]
    names = top + [t["employer"] for t in stats["volume"]["top_employers"]] + \
            [str(request.get("role", "")), str(request.get("location", ""))]
    allowed = allowed_numbers(stats, plan)
    for field, text in (("summary", prose.summary), ("recommended_title", prose.recommended_title)):
        bad = bad_numbers(text, allowed, names)
        if bad:
            problems.append(f"{field} has numbers not in FACTS: {bad}")
    if not 2 <= n_sentences(prose.summary) <= 3:
        problems.append(f"summary must be 2-3 sentences, got {n_sentences(prose.summary)}")
    if not any(v.lower() in prose.recommended_title.lower() for v in plan["title_variants"]):
        problems.append("recommended_title must contain one of the SEARCH TITLE VARIANTS")
    known = {t.lower() for t in top}
    unknown = [s for s in prose.lead_skills if s.lower() not in known]
    if unknown:
        problems.append(f"lead_skills not in FACTS skills list: {unknown}")
    return problems
