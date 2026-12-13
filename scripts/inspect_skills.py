import json

from app.nodes.analyse import analyse
from app.nodes.clean import clean_postings
from app.stats import skill_stats

d = json.load(open(".cache/last_run.json"))
kept, _ = clean_postings(d["raw"], d["plan"]["title_variants"])
out = analyse({"postings": kept})
for n in out["run_notes"]:
    print("-", n)
print(out["limitations"])
s = skill_stats(kept, out["skills_by_posting"])
print(s["postings_with_skills_analysed"], [(x["skill"], x["count"]) for x in s["top"][:15]])