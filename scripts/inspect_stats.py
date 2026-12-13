import json

from app.nodes.clean import clean_postings
from app.stats import compute_stats

d = json.load(open(".cache/last_run.json"))
kept, _ = clean_postings(d["raw"], d["plan"]["title_variants"])
s = compute_stats(kept, d["plan"]["currency"])
s["volume"]["top_employers"] = [(e["employer"], e["count"]) for e in s["volume"]["top_employers"][:5]]
s["salary"].pop("posting_ids")
s.pop("skills")
print(json.dumps(s, indent=1, default=str))