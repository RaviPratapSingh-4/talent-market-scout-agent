import json
import os

from app.graph import build_graph
from app.store import get_store

g = build_graph(get_store())
out = g.invoke({"user_id": "probe", "request": {"role": "Data Analyst", "location": "Bangalore"}},
               {"configurable": {"thread_id": "live1"}})
print(json.dumps(out["search_plan"], indent=1))
for n in out["run_notes"]:
    print("-", n)
print("raw:", len(out["raw_postings"]), "| clean:", len(out["postings"]))
print([(l["what"], l["pages_fetched"], l["api_total"], l["errors"]) for l in out["fetch_log"]])

os.makedirs(".cache", exist_ok=True)
with open(".cache/last_run.json", "w") as f:
    json.dump({"plan": out["search_plan"], "raw": out["raw_postings"]}, f)