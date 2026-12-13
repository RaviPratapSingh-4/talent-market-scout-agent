"""Run the full agent live and save the brief.
Usage: python -m scripts.live_brief "Data Analyst" "Bangalore" samples/data_analyst_bangalore
If the agent pauses to ask questions, answer them in the terminal (Enter = skip)."""
import json
import os
import sys

from app.graph import build_graph
from app.store import get_store
from run import drive

QUESTION_KEYS = ("role_type", "seniority", "remote")      # same order as clarify.py

def ask(payload):
    answers = {}
    for q, k in zip(payload["questions"], QUESTION_KEYS):
        a = input(f"\n? {q}\n> ").strip()
        if a:
            answers[k] = a
    return answers or {"skipped": True}     # resume=={} is read by LangGraph as an interrupt-id map

role, location, out_dir = sys.argv[1], sys.argv[2], sys.argv[3]
graph = build_graph(get_store())
out, pauses = drive(graph, {"user_id": "demo", "request": {"role": role, "location": location}},
                    f"live-{role}-{location}", ask)
os.makedirs(out_dir, exist_ok=True)
brief = out["brief"]
with open(os.path.join(out_dir, "brief.json"), "w", encoding="utf-8") as f:
    json.dump(brief, f, indent=2, ensure_ascii=False)
with open(os.path.join(out_dir, "brief.md"), "w", encoding="utf-8") as f:
    f.write(out["brief_markdown"])
with open(os.path.join(out_dir, "questions.json"), "w", encoding="utf-8") as f:
    json.dump({"pauses": pauses, "questions_and_answers": brief["run_notes"]["questions_and_answers"]},
              f, indent=2, ensure_ascii=False)
print(out["brief_markdown"])
print(f"\nSaved to {out_dir}/ (pauses={pauses})")
