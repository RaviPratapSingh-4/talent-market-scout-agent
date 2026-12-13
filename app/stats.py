import statistics
from collections import Counter
from datetime import datetime, timezone
from app.skills import normalize, skill_key

from app.skills import normalize

MIN_SALARY_N = 10        # fewer comparable salaries than this -> we refuse to report a median
OUTLIER_FACTOR = 10      # value < median/10 or > median*10 is excluded and listed
WIDE_RANGE_FACTOR = 3    # max/min above this is reported as a data-quality caveat

def _parse(ts):
    try:
        d = datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except (AttributeError, ValueError):
        return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)

def volume_stats(postings, top_n=10):
    emp, shown = {}, {}
    for p in postings:
        name = (p.get("employer") or "").strip()
        if name:
            emp.setdefault(name.lower(), []).append(p["id"])
            shown.setdefault(name.lower(), name)
    top = sorted(emp.items(), key=lambda kv: (-len(kv[1]), kv[0]))[:top_n]
    return {"total_postings": len(postings), "distinct_employers": len(emp),
            "missing_employer": sum(1 for p in postings if not (p.get("employer") or "").strip()),
            "top_employers": [{"employer": shown[k], "count": len(v), "posting_ids": v} for k, v in top]}

def recency_stats(postings, now=None):
    now, ages, bad = now or datetime.now(timezone.utc), [], 0
    for p in postings:
        d = _parse(p.get("created"))
        if d is None:
            bad += 1
        else:
            ages.append(max(0, (now - d).days))
    return {"last_7_days": sum(a <= 7 for a in ages), "last_14_days": sum(a <= 14 for a in ages),
            "last_30_days": sum(a <= 30 for a in ages), "dated_postings": len(ages),
            "unparseable_dates": bad, "newest_days_ago": min(ages) if ages else None,
            "oldest_days_ago": max(ages) if ages else None}

def salary_stats(postings, currency):
    predicted = no_salary = invalid = 0
    pts = []
    for p in postings:
        lo, hi = p.get("salary_min"), p.get("salary_max")
        vals = [v for v in (lo, hi) if v is not None]
        if not vals:
            no_salary += 1
            continue
        if p.get("salary_is_predicted"):
            predicted += 1                      # Adzuna's estimate, not employer-disclosed
            continue
        if any(v <= 0 for v in vals) or (lo is not None and hi is not None and lo > hi):
            invalid += 1
            continue
        two = lo is not None and hi is not None
        pts.append({"id": p["id"], "value": (lo + hi) / 2 if two else vals[0],
                    "single_sided": not two, "wide": two and hi / lo > WIDE_RANGE_FACTOR})
    disclosed = len(pts) + invalid
    outlier_ids = []
    if len(pts) >= 5:
        med = statistics.median(x["value"] for x in pts)
        outlier_ids = [x["id"] for x in pts if x["value"] < med / OUTLIER_FACTOR or x["value"] > med * OUTLIER_FACTOR]
        pts = [x for x in pts if x["id"] not in outlier_ids]
    values = [x["value"] for x in pts]
    out = {"currency": currency, "period": "annual",
           "period_basis": "Adzuna reports annual figures; consistent with observed values",
           "total_postings": len(postings), "disclosed_count": disclosed,
           "disclosure_pct": round(100 * disclosed / len(postings), 1) if postings else 0.0,
           "excluded_predicted": predicted, "no_salary": no_salary, "excluded_invalid": invalid,
           "outlier_ids": outlier_ids, "n_comparable": len(values),
           "single_sided_count": sum(x["single_sided"] for x in pts),
           "wide_range_count": sum(x["wide"] for x in pts), "posting_ids": [x["id"] for x in pts]}
    if len(values) >= MIN_SALARY_N:
        q1, _, q3 = statistics.quantiles(values, n=4, method="inclusive")
        out.update(status="ok", median=statistics.median(values), p25=q1, p75=q3,
                   min=min(values), max=max(values))
    else:
        out.update(status="insufficient", median=None, p25=None, p75=None, min=None, max=None,
                   reason=f"only {len(values)} comparable salaries; need {MIN_SALARY_N}")
    return out

def skill_stats(postings, skills_by_posting, top_n=15):
    analysed = [p["id"] for p in postings if p["id"] in skills_by_posting]
    ids, shown = {}, {}
    for pid in analysed:
        seen = set()
        for raw in skills_by_posting[pid]:
            s = normalize(raw)
            k = skill_key(s)
            if k and k not in seen:              # each skill counts once per posting
                seen.add(k)
                shown.setdefault(k, s)
                ids.setdefault(k, []).append(pid)
    ranked = sorted(ids.items(), key=lambda kv: (-len(kv[1]), kv[0]))[:top_n]
    return {"postings_with_skills_analysed": len(analysed),
            "top": [{"skill": shown[k], "count": len(v),
                     "pct": round(100 * len(v) / len(analysed), 1), "posting_ids": v}
                    for k, v in ranked]}

def compute_stats(postings, currency, skills_by_posting=None, now=None):
    return {"volume": volume_stats(postings), "recency": recency_stats(postings, now),
            "salary": salary_stats(postings, currency),
            "skills": skill_stats(postings, skills_by_posting or {})}