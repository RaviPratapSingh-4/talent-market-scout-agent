from langgraph.store.base import BaseStore

def save_prefs(state, *, store: BaseStore):
    explicit = state.get("explicit", {})
    if not explicit:
        return {}
    ns = ("user_prefs", state["user_id"])
    item = store.get(ns, "profile")
    store.put(ns, "profile", {**(item.value if item else {}), **explicit})
    return {"run_notes": [f"Saved preferences: {explicit}"]}