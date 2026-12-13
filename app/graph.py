from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from app.nodes.clarify import clarify
from app.nodes.intake import intake
from app.nodes.save_prefs import save_prefs
from app.nodes.stubs import analyse, brief, clean, fetch, plan
from app.state import AgentState

def route_after_intake(state):
    return "clarify" if state["needs_clarification"] else "plan"

def build_graph(store):
    g = StateGraph(AgentState)
    for name, fn in [("intake", intake), ("clarify", clarify), ("plan", plan),
                     ("fetch", fetch), ("clean", clean), ("analyse", analyse),
                     ("brief", brief), ("save_prefs", save_prefs)]:
        g.add_node(name, fn)
    g.add_edge(START, "intake")
    g.add_conditional_edges("intake", route_after_intake,
                            {"clarify": "clarify", "plan": "plan"})
    g.add_edge("clarify", "plan")
    for a, b in [("plan", "fetch"), ("fetch", "clean"), ("clean", "analyse"),
                 ("analyse", "brief"), ("brief", "save_prefs"), ("save_prefs", END)]:
        g.add_edge(a, b)
    return g.compile(checkpointer=MemorySaver(), store=store)