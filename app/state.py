import operator
from typing import Annotated, TypedDict

class AgentState(TypedDict, total=False):
    user_id: str
    request: dict            # role, location, seniority, remote, currency
    explicit: dict           # only what the user actually stated (safe to save)
    loaded_prefs: dict       # what the store returned for this user
    needs_clarification: bool
    clarify_questions: list
    clarify_answers: dict
    run_notes: Annotated[list, operator.add]   # nodes append, never overwrite
    brief: str