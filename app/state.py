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
    brief: dict              # final MarketBrief as a dict (JSON-ready)
    brief_markdown: str
    search_plan: dict        # title_variants, location, max_days_old, min_postings, fallbacks
    raw_postings: Annotated[list, operator.add]   # every fetch appends; clean dedupes
    postings: list           # cleaned, deduped postings
    clean_stats: dict
    fetch_log: Annotated[list, operator.add]
    retry_count: int
    sufficient: bool
    limitations: Annotated[list, operator.add]
    skills_by_posting: dict   # {posting_id: [skills]} filled by the skill-extraction step
    stats: dict               # every number in the brief comes from here