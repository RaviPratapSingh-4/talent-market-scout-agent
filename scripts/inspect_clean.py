import json
from collections import Counter

from app.nodes.clean import clean_postings

d = json.load(open(".cache/last_run.json"))
kept, s = clean_postings(d["raw"], d["plan"]["title_variants"])
print("variants:", d["plan"]["title_variants"], "|", s)
kept_ids = {p["id"] for p in kept}
print("kept   :", Counter(p["title"].lower() for p in kept).most_common(12))
print("removed:", Counter(p["title"].lower() for p in d["raw"] if p["id"] not in kept_ids).most_common(20))