import json
from app.tools.adzuna import fetch_postings

for name, args in {"in_data_analyst_bangalore": ("in", "Data Analyst", "Bangalore", 30, 8),
                   "us_engineer_texas": ("us", "Engineer", "Texas", 30, 2)}.items():
    json.dump(fetch_postings(*args), open(f"tests/fixtures/{name}.json", "w"))
    print("saved", name)