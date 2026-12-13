from datetime import datetime, timezone

from app.stats import recency_stats, salary_stats, skill_stats, volume_stats

def P(i, lo=None, hi=None, pred=False, emp="A", created="2026-12-10T00:00:00Z"):
    return {"id": str(i), "salary_min": lo, "salary_max": hi, "salary_is_predicted": pred,
            "employer": emp, "created": created}

def test_salary_excludes_predicted_and_reports_exact_median():
    ps = [P(i, 100000 * (i + 1), 100000 * (i + 1)) for i in range(10)]
    ps += [P(100 + i, 50000, 50000, pred=True) for i in range(5)] + [P(200)]
    s = salary_stats(ps, "INR")
    assert s["n_comparable"] == 10 and s["excluded_predicted"] == 5 and s["no_salary"] == 1
    assert s["median"] == 550000 and s["p25"] == 325000 and s["p75"] == 775000

def test_salary_insufficient_below_minimum():
    s = salary_stats([P(i, 100000, 200000) for i in range(9)], "INR")
    assert s["status"] == "insufficient" and s["median"] is None and s["n_comparable"] == 9

def test_salary_outlier_and_invalid_are_excluded_but_reported():
    ps = [P(i, 1000000, 1000000) for i in range(10)] + [P(50, 5000, 5000), P(51, 900000, 100000)]
    s = salary_stats(ps, "INR")
    assert s["n_comparable"] == 10 and s["outlier_ids"] == ["50"] and s["excluded_invalid"] == 1
    assert s["disclosed_count"] == 12

def test_skills_counted_once_per_posting_with_aliases():
    out = skill_stats([P(1), P(2), P(3)],
                      {"1": ["Postgres", "PostgreSQL", "python"], "2": ["PostgreSQL"], "3": []})
    top = {x["skill"]: x for x in out["top"]}
    assert top["PostgreSQL"]["count"] == 2 and top["PostgreSQL"]["posting_ids"] == ["1", "2"]
    assert out["postings_with_skills_analysed"] == 3

def test_recency_buckets():
    now = datetime(2026, 12, 13, tzinfo=timezone.utc)
    r = recency_stats([P(1, created="2026-12-12T00:00:00Z"), P(2, created="2026-11-20T00:00:00Z"),
                       P(3, created="bad")], now)
    assert r["last_7_days"] == 1 and r["last_30_days"] == 2 and r["unparseable_dates"] == 1

def test_top_employers_case_insensitive():
    v = volume_stats([P(1, emp="Acme"), P(2, emp="ACME"), P(3, emp="Zed"), P(4, emp=None)])
    assert v["top_employers"][0]["count"] == 2 and v["missing_employer"] == 1
    assert v["distinct_employers"] == 2
    
def test_plural_variants_count_once():
    out = skill_stats([P(1), P(2)], {"1": ["dashboard"], "2": ["Dashboards"]})
    assert len(out["top"]) == 1 and out["top"][0]["count"] == 2
    
