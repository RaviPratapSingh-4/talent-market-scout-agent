import sys
from langgraph.types import Command
from app.graph import build_graph
from app.store import get_store

def drive(graph, init, thread_id, answer_fn):
    cfg = {"configurable": {"thread_id": thread_id}}
    out, pauses = graph.invoke(init, cfg), 0
    while out.get("__interrupt__"):
        pauses += 1
        payload = out["__interrupt__"][0].value
        out = graph.invoke(Command(resume=answer_fn(payload)), cfg)
    return out, pauses

def demo():
    graph = build_graph(get_store())
    scripted = lambda p: {"role_type": "Data Engineer", "seniority": "junior", "remote": "remote"}
    for tid, req in [("t1", {"role": "Engineer", "location": "Texas"}),
                     ("t2", {"role": "Data Analyst", "location": "Bangalore"})]:
        out, pauses = drive(graph, {"user_id": "ravi", "request": req}, tid, scripted)
        print(f"\n[{tid}] pauses={pauses} request={out['request']}")
        for n in out["run_notes"]:
            print("  -", n)

if __name__ == "__main__":
    demo() if sys.argv[1:] == ["demo"] else print("usage: python run.py demo")