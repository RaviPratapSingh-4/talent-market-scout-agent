import os
from collections import Counter

import httpx
from dotenv import load_dotenv

load_dotenv()
APP = {"app_id": os.environ["ADZUNA_APP_ID"], "app_key": os.environ["ADZUNA_APP_KEY"]}

def probe(country, what, where):
    url = f"https://api.adzuna.com/v1/api/jobs/{country}/search/1"
    params = {**APP, "what": what, "where": where,
              "results_per_page": 50, "max_days_old": 30}
    r = httpx.get(url, params=params, timeout=20)
    print(f"\n=== {country} | {what} | {where} -> HTTP {r.status_code}")
    print("rate headers:", {k: v for k, v in r.headers.items() if "limit" in k.lower()})
    if r.status_code != 200:
        print(r.text[:300]); return
    d = r.json()
    res = d.get("results", [])
    print("count (API total):", d.get("count"), "| fetched:", len(res))
    if not res:
        return
    print("result keys:", sorted(res[0].keys()))
    print("predicted flag values:", Counter(str(j.get("salary_is_predicted")) for j in res))
    print("has salary_min:", sum(1 for j in res if j.get("salary_min")))
    print("description length (max):", max(len(j.get("description") or "") for j in res))
    for j in res[:5]:
        print(" -", j["id"], "|", j["title"][:40], "|", j.get("company", {}).get("display_name"),
              "|", j.get("location", {}).get("display_name"),
              "|", j.get("salary_min"), j.get("salary_max"), "pred=", j.get("salary_is_predicted"),
              "|", j.get("created"))

probe("in", "Data Analyst", "Bangalore")
probe("us", "Engineer", "Texas")