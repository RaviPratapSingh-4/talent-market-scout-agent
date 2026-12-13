from langgraph.types import interrupt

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
    return {"request": req, "explicit": explicit, "clarify_questions": questions,
            "clarify_answers": answers,
            "run_notes": [f"Clarification: {len(questions)} questions asked and answered"]}