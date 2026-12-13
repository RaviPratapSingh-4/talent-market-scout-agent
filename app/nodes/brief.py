from langchain_core.messages import HumanMessage, SystemMessage

from app.guard import check_prose, facts_text
from app.insights import MIN_SKILL_POSTINGS, build_insights, hiring_outlook, money, salary_band
from app.llm import call_structured
from app.models import BriefProse, MarketBrief, QA, Recommendations, RunNotes
from app.prompts import BRIEF_SYSTEM
from app.render import to_markdown

ANSWER_KEYS = ("role_type", "seniority", "remote")      # same order as the questions in clarify.py

def template_prose(request, stats):
    vol, sal = stats["volume"], stats["salary"]
    top = [x for x in stats["skills"]["top"] if x["count"] >= MIN_SKILL_POSTINGS]
    s1 = (f"{vol['total_postings']} relevant {request.get('role')} postings from "
          f"{vol['distinct_employers']} employers were analysed for {request.get('location')}.")
    s2 = (f"Median disclosed {sal['period']} salary is {money(sal['median'], sal['currency'])} "
          f"(n={sal['n_comparable']})." if sal["status"] == "ok"
          else "Pay data is too sparse to report a median salary.")
    s3 = ("Most-mentioned skills: " + ", ".join(x["skill"] for x in top[:5]) + ".") if top \
        else f"No skill appeared in at least {MIN_SKILL_POSTINGS} postings."
    return " ".join([s1, s2, s3])

ACRONYMS = {"etl", "bi", "ai", "ml", "sql", "it", "qa", "sap", "sre", "ui", "ux", "hr", "erp", "crm"}

def _title(v):
    return " ".join(w.upper() if w in ACRONYMS else w.capitalize() for w in v.split())

def _dedupe(xs):
    return list(dict.fromkeys(xs))

def brief(state):
    req, plan, stats, postings = state["request"], state["search_plan"], state["stats"], state["postings"]
    notes, msgs = [], [SystemMessage(BRIEF_SYSTEM), HumanMessage(facts_text(req, plan, stats))]
    prose, source = None, "template"
    for attempt in (1, 2):                               # one retry, then the deterministic template
        try:
            cand, provider, failures = call_structured(BriefProse, msgs)
        except Exception as e:
            notes.append(f"Brief prose LLM failed, using template: {e}")
            break
        notes += [f"LLM fallback: {f}" for f in failures]
        problems = check_prose(cand, req, plan, stats)
        if not problems:
            prose, source = cand, f"llm:{provider}"
            break
        notes.append(f"Number guard rejected LLM prose (attempt {attempt}): {'; '.join(problems)} | text: {cand.summary[:200]}")
        msgs = msgs + [HumanMessage("Rejected: " + "; ".join(problems) + ". Rewrite using only FACTS.")]
    if prose is None:
        notes.append("Summary uses the deterministic template.")
        prose = BriefProse(summary=template_prose(req, stats), recommended_title="", lead_skills=[])

    top = [x["skill"] for x in stats["skills"]["top"]]
    counts = {x["skill"]: x["count"] for x in stats["skills"]["top"]}
    lead = _dedupe([next(t for t in top if t.lower() == s.lower()) for s in prose.lead_skills])
    lead = [s for s in lead if counts[s] >= MIN_SKILL_POSTINGS] or \
           [s for s in top if counts[s] >= MIN_SKILL_POSTINGS][:5]
    main_title = prose.recommended_title.strip() or _title(plan["title_variants"][0])
    titles = [main_title] + [_title(v) for v in plan["title_variants"] if v.lower() not in main_title.lower()]

    capped = any(l["api_total"] and l["api_total"] > l["pages_fetched"] * 50 for l in state.get("fetch_log", []))
    outlook = hiring_outlook(stats["volume"], capped)
    sal = stats["salary"]
    answers = state.get("clarify_answers", {})
    qa = [QA(question=q, answer=str(answers.get(k) or "(no answer given)"))
          for q, k in zip(state.get("clarify_questions", []), ANSWER_KEYS)]
    assumptions = [
        f"Salaries are annual, in {sal['currency']} (market currency of the search country); "
        "only employer-disclosed pay is used, Adzuna-estimated pay is excluded, nothing is converted.",
        f"Search: titles {plan['title_variants']}, location '{plan['location']}', last {plan['max_days_old']} days.",
        "Confidence: High needs 30+ supporting postings, Medium 10-29, Low under 10; salary insights drop one "
        f"level when under 20% of postings disclose pay (this run: {sal['disclosure_pct']}%).",
        "Counts reflect postings indexed by Adzuna only, not total market size; coverage varies by country.",
        "Hiring outlook is a demand-side proxy from posting count and employer count (Favourable under 50 "
        "postings or 10 employers; Hard to fill at 200+ postings and 25+ employers; otherwise Competitive).",
    ]
    for k in ("seniority", "remote"):
        if req.get(k):
            assumptions.append(f"{k.capitalize()} preference '{req[k]}' was recorded but NOT applied as a "
                               "search filter; postings of all kinds are included.")
    if req.get("currency") and str(req["currency"]).upper() != sal["currency"]:
        assumptions.append(f"Currency '{req['currency']}' was requested, but salaries are reported in the "
                           f"market currency {sal['currency']}; no conversion is applied.")
    log = list(state.get("run_notes", [])) + notes
    mb = MarketBrief(
        role=str(req.get("role")), location=str(plan["location"] or req.get("location")),
        summary=prose.summary.strip(), summary_source=source,
        insights=build_insights(postings, stats),
        recommendations=Recommendations(job_titles=titles[:3], salary_band=salary_band(sal), lead_skills=lead),
        hiring_outlook=outlook,
        run_notes=RunNotes(questions_and_answers=qa, postings_analysed=len(postings),
                           postings_with_skills_analysed=stats["skills"]["postings_with_skills_analysed"],
                           assumptions=assumptions, limitations=_dedupe(state.get("limitations", [])),
                           process_log=log),
        evidence={p["id"]: {k: p.get(k) for k in ("title", "employer", "location", "url", "created",
                                                  "salary_min", "salary_max")} for p in postings})
    return {"brief": mb.model_dump(), "brief_markdown": to_markdown(mb),
            "run_notes": notes + [f"Brief built (summary: {source}; outlook: {outlook.rating})"]}
