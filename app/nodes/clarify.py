from langgraph.types import interrupt

from app.nodes.intake import GENERIC_ROLES

def clarify(state):
    questions = [
        "What kind of role exactly (e.g. data, backend, mechanical)?",
        "Seniority: junior, mid or senior?",
        "Remote, hybrid or on-site?",
    ]
    answers = interrupt({"questions": questions})   # pauses here until resumed
    req, explicit = dict(state["request"]), dict(state.get("explicit", {}))
    if answers.get("role_type"):
        req["role"] = answers["role_type"]
    for k in ("seniority", "remote"):
        if answers.get(k):
            req[k] = explicit[k] = answers[k]
    limits = []
    if (req.get("role") or "").strip().lower() in GENERIC_ROLES:      # vague or empty answer
        limits.append(f"The role stayed generic ('{req['role']}') because the clarification did not "
                      "narrow it; results may mix several kinds of jobs.")
    return {"request": req, "explicit": explicit, "clarify_questions": questions, "limitations": limits,
            "clarify_answers": answers,
            "run_notes": [f"Clarification: {len(questions)} questions asked and answered"]}