"""Deterministic insights, confidence tags, salary band and hiring outlook. No LLM here."""
from app.models import HiringOutlook, Insight, SalaryBand
from app.stats import _parse

MIN_SKILL_POSTINGS = 2             # a skill seen in 1 posting is noise, not a finding
HIGH_MIN, MEDIUM_MIN = 30, 10      # supporting postings: High >= 30, Medium 10-29, Low < 10
LOW_DISCLOSURE_PCT = 20            # salary insights drop one level below this share of postings with pay
_LEVELS = ["Low", "Medium", "High"]

def confidence(n, drop=0):
    base = 2 if n >= HIGH_MIN else 1 if n >= MEDIUM_MIN else 0
    return _LEVELS[max(0, base - drop)]

def money(x, cur):
    return f"{cur} {x:,.0f}"

def build_insights(postings, stats, top_skills=5):
    vol, rec, sal, sk = stats["volume"], stats["recency"], stats["salary"], stats["skills"]
    cur, out = sal["currency"], []
    all_ids = [p["id"] for p in postings]

    n, e = vol["total_postings"], vol["distinct_employers"]
    text = f"{n} relevant postings from {e} distinct employers were analysed."
    if vol["missing_employer"]:
        text += f" {vol['missing_employer']} postings had no employer name."
    pp = vol.get("primary_title_postings", n)
    if pp < n:
        text += (f" Only {pp} match the requested title(s) {vol['primary_titles']}; the other {n - pp} match "
                 "neighbouring titles that were added when the search was broadened.")
    out.append(Insight(kind="demand", text=text, confidence=confidence(n),
                       supporting_postings=n, posting_ids=all_ids))

    dated_ids = [p["id"] for p in postings if _parse(p.get("created"))]
    d = rec["dated_postings"]
    if d:
        pct = round(100 * rec["last_14_days"] / d, 1)
        out.append(Insight(
            kind="recency", confidence=confidence(d), supporting_postings=d, posting_ids=dated_ids,
            text=(f"{rec['last_14_days']} of {d} dated postings ({pct}%) were posted in the last 14 days "
                  f"and {rec['last_30_days']} in the last 30 days.")))

    top = vol["top_employers"][:5]
    if top:
        ids = [i for t in top for i in t["posting_ids"]]
        out.append(Insight(
            kind="employers", confidence=confidence(len(ids)), supporting_postings=len(ids), posting_ids=ids,
            text="Top employers by postings: " + ", ".join(f"{t['employer']} ({t['count']})" for t in top) + "."))

    if sal["status"] == "ok":
        drop = 1 if sal["disclosure_pct"] < LOW_DISCLOSURE_PCT else 0
        out.append(Insight(
            kind="salary", confidence=confidence(sal["n_comparable"], drop),
            supporting_postings=sal["n_comparable"], posting_ids=sal["posting_ids"],
            text=(f"Median disclosed {sal['period']} salary is {money(sal['median'], cur)}; the middle 50% "
                  f"is {money(sal['p25'], cur)} to {money(sal['p75'], cur)} "
                  f"(n={sal['n_comparable']} of {sal['total_postings']} postings; {sal['disclosure_pct']}% "
                  f"disclose pay; employer-disclosed only, no currency conversion).")))
    else:
        out.append(Insight(
            kind="salary", confidence="Low", supporting_postings=sal["n_comparable"],
            posting_ids=sal["posting_ids"],
            text=(f"Salary comparison is not possible: {sal['reason']}. Only {sal['disclosure_pct']}% of "
                  f"postings disclose pay.")))

    m = sk["postings_with_skills_analysed"]
    for s in [x for x in sk["top"] if x["count"] >= MIN_SKILL_POSTINGS][:top_skills]:
        out.append(Insight(
            kind="skill", confidence=confidence(s["count"]), supporting_postings=s["count"],
            posting_ids=s["posting_ids"],
            text=(f"{s['skill']} is mentioned in {s['count']} of {m} analysed postings ({s['pct']}%), "
                  "counted from the visible posting text, so this is a lower bound.")))
    return out

def salary_band(sal):
    cur = sal["currency"]
    if sal["status"] == "ok":
        return SalaryBand(status="ok", currency=cur, period=sal["period"], low=sal["p25"],
                          median=sal["median"], high=sal["p75"], n_comparable=sal["n_comparable"],
                          disclosure_pct=sal["disclosure_pct"],
                          note=f"Employer-disclosed {sal['period']} pay in {cur}; middle 50% of {sal['n_comparable']} postings.")
    return SalaryBand(status="insufficient", currency=cur, period=sal["period"],
                      n_comparable=sal["n_comparable"], disclosure_pct=sal["disclosure_pct"],
                      note=f"No salary band given: {sal['reason']}.")

def hiring_outlook(vol, capped=False):
    """Demand-side proxy only (posting volume and employer count); no candidate-supply data."""
    n, e = vol["total_postings"], vol["distinct_employers"]
    if n < 50 or e < 10:
        rating = "Favourable"
    elif n >= 200 and e >= 25:
        rating = "Hard to fill"
    else:
        rating = "Competitive"
    reason = f"{n} postings from {e} employers; demand-side proxy only, no candidate-supply data."
    if n < 10:
        reason = f"Very small sample: {n} postings from {e} employers; directional only, no candidate-supply data."
    if capped:
        reason += " Fetch was capped, so true demand may be higher."
    return HiringOutlook(rating=rating, reason=reason)
