import json
import pathlib

from app.nodes.clean import clean_postings
from app.nodes.sufficiency import MAX_RETRIES, broaden, check_sufficiency, route_after_check
from app.nodes.clean import _matches

FX = pathlib.Path(__file__).parent / "fixtures"
load = lambda n: json.loads((FX / n).read_text())["postings"]

def test_bangalore_filters_and_accounts_for_every_posting():
    kept, s = clean_postings(load("in_data_analyst_bangalore.json"), ["data analyst"])
    assert s["irrelevant_title"] >= 1
    assert len({p["id"] for p in kept}) == len(kept)
    assert s["kept"] + s["irrelevant_title"] + s["duplicate_ids"] + s["merged_listings"] == s["raw"]

def test_texas_merges_same_ad_posted_in_two_cities():
    kept, s = clean_postings(load("us_engineer_texas.json"), ["engineer"])
    assert s["merged_listings"] >= 1
    merged = [p for p in kept if p["merged_ids"]]
    assert merged
    # every merge is accounted for, and each kept ad still has its own ID
    assert sum(len(p["merged_ids"]) for p in merged) == s["merged_listings"]
    assert all(p["id"] not in p["merged_ids"] for p in merged)
    assert len({p["id"] for p in kept}) == len(kept)

def test_retry_ladder_and_limit():
    plan = {"max_days_old": 30, "title_variants": ["a"], "fallback_title_variants": ["b"],
            "location": "X", "broader_location": "Y", "min_postings": 30}
    s = {"search_plan": plan, "retry_count": 0, "postings": []}
    assert check_sufficiency(s) == {"sufficient": False} and route_after_check({**s, "sufficient": False}) == "broaden"
    s.update(broaden(s))
    assert s["retry_count"] == 1 and s["search_plan"]["max_days_old"] == 90 and "b" in s["search_plan"]["title_variants"]
    s.update(broaden(s))
    assert s["search_plan"]["location"] == "Y" and s["retry_count"] == MAX_RETRIES
    out = check_sufficiency(s)
    assert out["limitations"] and route_after_check({**s, **out}) == "analyse"
    
def test_title_match_requires_adjacent_words():
    assert _matches("Senior Data Analyst", ["data analyst"])
    assert _matches("Sr. Data-Analyst (Remote)", ["data analyst"])
    assert not _matches("Analyst, Data Management", ["data analyst"])
    assert not _matches("Analyst - Supply Chain Analytics", ["analytics analyst"])