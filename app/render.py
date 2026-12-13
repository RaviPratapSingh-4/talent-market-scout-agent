from app.models import MarketBrief

def to_markdown(b: MarketBrief) -> str:
    r, o, n = b.recommendations, b.hiring_outlook, b.run_notes
    L = [f"# Talent market brief: {b.role}, {b.location}", "", "## Summary", b.summary, "", "## Insights"]
    L += [f"- **[{i.confidence} confidence, {i.supporting_postings} posting{"" if i.supporting_postings == 1 else "s"}]** {i.text}" for i in b.insights]
    L += ["", "## Recommendations",
          "- **Job titles:** " + ", ".join(r.job_titles),
          f"- **Salary band:** {r.salary_band.note}"]
    sb = r.salary_band
    if sb.status == "ok":
        L.append(f"  - {sb.currency} {sb.low:,.0f} to {sb.high:,.0f} {sb.period} "
                 f"(median {sb.median:,.0f}; n={sb.n_comparable}, {sb.disclosure_pct}% of postings disclose pay)")
    L.append("- **Skills to lead the job description with:** " + (", ".join(r.lead_skills) or "none identified"))
    L += ["", "## Hiring outlook", f"**{o.rating}**: {o.reason}", "", "## Run notes", "**Questions and answers**"]
    L += [f"- {q.question} -> {q.answer}" for q in n.questions_and_answers] or ["- No clarification was needed."]
    L += ["", f"**Postings analysed:** {n.postings_analysed} "
              f"({n.postings_with_skills_analysed} analysed for skills)", "", "**Assumptions**"]
    L += [f"- {a}" for a in n.assumptions]
    L += ["", "**Limitations**"] + ([f"- {x}" for x in n.limitations] or ["- None recorded."])
    L += ["", "**Processing log**"] + [f"- {x}" for x in n.process_log]
    L += ["", f"_Summary written by: {b.summary_source}. Every statistic traces to posting IDs listed in the JSON "
              "(`insights[].posting_ids`, `evidence`)._", ""]
    return "\n".join(L)
