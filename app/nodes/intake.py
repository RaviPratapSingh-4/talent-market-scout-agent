from langgraph.store.base import BaseStore

GENERIC_ROLES = {"engineer", "developer", "manager", "analyst", "consultant"}
PREF_FIELDS = ("currency", "remote", "seniority")

def intake(state, *, store: BaseStore):
    uid = state["user_id"]
    req = dict(state["request"])
    explicit = {k: req[k] for k in PREF_FIELDS if req.get(k)}   # before filling from store
    item = store.get(("user_prefs", uid), "profile")
    prefs = item.value if item else {}
    notes = []
    for k, v in prefs.items():
        if not req.get(k):
            req[k] = v
            notes.append(f"Used saved preference: {k} = {v} (from a previous run)")
    role = (req.get("role") or "").strip().lower()
    needs = (not req.get("location")) or role in GENERIC_ROLES
    return {"request": req, "explicit": explicit, "loaded_prefs": prefs,
            "needs_clarification": needs, "run_notes": notes}