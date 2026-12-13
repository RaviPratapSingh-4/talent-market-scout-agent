from collections import Counter
from app.tools.adzuna import search_jobs

call = {"name": "search_jobs", "id": "c1", "type": "tool_call",
        "args": {"what": "Data Analyst", "where": "Bangalore", "country": "in"}}
msg = search_jobs.invoke(call)
print("LLM sees:", msg.content)
posts = msg.artifact["postings"]
print("log:", msg.artifact["log"])
print("unique ids:", len({p["id"] for p in posts}), "of", len(posts))
print("predicted:", Counter(p["salary_is_predicted"] for p in posts))
for p in [p for p in posts if p["salary_min"]][:8]:
    print(" salary:", p["salary_min"], p["salary_max"], "|", p["title"][:35], "|", p["employer"])