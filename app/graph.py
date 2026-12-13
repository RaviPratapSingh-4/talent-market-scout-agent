from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from app.nodes.clarify import clarify
from app.nodes.clean import clean
from app.nodes.fetch import fetch
from app.nodes.intake import intake
from app.nodes.plan import plan
from app.nodes.save_prefs import save_prefs
from app.nodes.stats_node import compute_stats_node
from app.nodes.analyse import analyse
from app.nodes.stubs import brief
from app.nodes.sufficiency import broaden, check_sufficiency, route_after_check
from app.state import AgentState


def route_after_intake(state):
    return "clarify" if state["needs_clarification"] else "plan"


def build_graph(store):
    g = StateGraph(AgentState)
    for name, fn in [("intake", intake), ("clarify", clarify), ("plan", plan),
                     ("fetch", fetch), ("clean", clean),
                     ("check_sufficiency", check_sufficiency), ("broaden", broaden),
                     ("analyse", analyse), ("compute_stats", compute_stats_node),
                     ("brief", brief), ("save_prefs", save_prefs)]:
        g.add_node(name, fn)

    g.add_edge(START, "intake")
    g.add_conditional_edges("intake", route_after_intake,
                            {"clarify": "clarify", "plan": "plan"})
    g.add_edge("clarify", "plan")
    for a, b in [("plan", "fetch"), ("fetch", "clean"), ("clean", "check_sufficiency"),
                 ("broaden", "fetch"), ("analyse", "compute_stats"),
                 ("compute_stats", "brief"), ("brief", "save_prefs"), ("save_prefs", END)]:
        g.add_edge(a, b)
    g.add_conditional_edges("check_sufficiency", route_after_check,
                            {"analyse": "analyse", "broaden": "broaden"})
    return g.compile(checkpointer=MemorySaver(), store=store)