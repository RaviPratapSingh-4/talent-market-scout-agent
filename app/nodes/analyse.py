from langchain_core.messages import HumanMessage, SystemMessage

from app.llm import call_structured
from app.models import SkillBatch
from app.prompts import SKILL_SYSTEM
from app.skills import is_grounded, normalize

CHUNK, BATCH = 200, 25     # datasets above 200 are split into chunks; LLM calls take 25 postings

def _chunks(xs, n):
    return [xs[i:i + n] for i in range(0, len(xs), n)]

def _render(batch):
    return "\n\n".join(f"ID: {p['id']}\nTITLE: {p['title']}\nTEXT: {p.get('description', '')}" for p in batch)

def validate_batch(parsed, batch):
    """Keep only known IDs and skills that literally appear in that posting's text."""
    by_id = {p["id"]: p for p in batch}
    out, dropped = {}, 0
    for item in parsed.postings:
        p = by_id.get(item.id)
        if p is None or item.id in out:
            continue                                   # invented or repeated ID
        kept = []
        for s in item.skills:
            s = s.strip()
            if 0 < len(s) <= 40 and is_grounded(s, p["title"], p.get("description", "")):
                kept.append(normalize(s))
            else:
                dropped += 1
        out[item.id] = list(dict.fromkeys(kept))
    return out, dropped

def analyse(state):
    postings = state["postings"]
    result, unextracted, dropped, providers, notes = {}, [], 0, set(), []
    chunks = _chunks(postings, CHUNK)
    for chunk in chunks:
        for batch in _chunks(chunk, BATCH):
            try:
                parsed, provider, failures = call_structured(
                    SkillBatch, [SystemMessage(SKILL_SYSTEM), HumanMessage(_render(batch))])
            except Exception as e:
                unextracted += [p["id"] for p in batch]
                notes.append(f"Skill extraction failed for {len(batch)} postings: {str(e)[:120]}")
                continue
            notes += [f"LLM fallback: {f}" for f in failures]
            providers.add(provider)
            got, d = validate_batch(parsed, batch)
            dropped += d
            result.update(got)                          # merging chunks is just a dict update
            unextracted += [p["id"] for p in batch if p["id"] not in got]
    limits = []
    if unextracted:
        limits.append(f"Skills could not be extracted for {len(unextracted)} of {len(postings)} postings; "
                      "skill percentages use only the postings that were analysed")
    limits.append("Skills come from Adzuna's truncated description (about 500 characters) plus the title, "
                  "so counts are a lower bound on what full job ads mention")
    notes.append(f"Skills ({', '.join(sorted(providers)) or 'none'}): {len(result)}/{len(postings)} postings "
                 f"analysed in {len(chunks)} chunk(s); {dropped} ungrounded skill mention(s) rejected")
    return {"skills_by_posting": result, "limitations": limits, "run_notes": notes}