# Talent Market Scout Agent: write-up

## Architecture

The agent is a LangGraph `StateGraph` with 11 nodes: intake, clarify, plan, fetch, clean, check_sufficiency, broaden, analyse, compute_stats, brief, save_prefs. Two conditional edges make the routing decisions inside the graph: after intake (clarify or skip) and after check_sufficiency (analyse, or broaden and fetch again, at most twice).

The main design choice is a strict split of work. The LLM plans the search, chooses what to search through the `search_jobs` tool, extracts skills, and writes the summary. Python does everything else: API calls, pagination, validation, deduplication, and every statistic. The state is a typed dict where each field has one owner node. `run_notes`, `limitations`, `raw_postings` and `fetch_log` use append reducers, so retries and loops add to them instead of overwriting. `stats` is the single source for all numbers in the brief. I chose this split because the task is judged on whether every number traces to real postings, and an LLM cannot guarantee that.

Three guards keep the LLM honest. Extracted skills must literally appear in that posting's text, or they are dropped. The written summary is checked by a number guard, which allows only numbers that exist in `stats`. If the guard fails, the agent retries once, then falls back to a deterministic template. Fetch runs in my own node rather than `ToolNode`: the model picks the search terms, but country, location and date window come from the plan, so the model cannot drift to another market.

Salary is employer-disclosed only (Adzuna's predictions are excluded), annual, in the market currency, with no conversions. A median needs at least 10 comparable salaries, and values beyond 10x the median are excluded and listed.

## Human-in-the-loop

`clarify` calls `interrupt()` with 3 questions. The `MemorySaver` checkpointer holds the paused run under its `thread_id`. The UI (or `run.py`) resumes the same thread with `Command(resume=answers)`, and `interrupt()` returns the answers inside the same node, so the state before the pause is intact. Blank answers resume with `{"skipped": True}`, because an empty dict is read by LangGraph as an interrupt-id map and nothing resumes. A vague answer does not crash the run: the role stays generic and the brief says so. A separate LangGraph Store (SQLite by default) keeps explicitly stated preferences between runs.

## Failure modes

- **Sampling:** one search reads at most 250 postings, in Adzuna's relevance order. For big markets (Texas: 250 of 3,232) the analysis is a biased sample. The outlook thresholds count postings, so large markets lean towards "Hard to fill" partly because of the cap. The brief says when the fetch was capped.
- **Outlook is a proxy:** it uses demand only (postings and employers), with no candidate-supply data. The thresholds are my judgement, not fitted to data.
- **Skills are lower bounds:** Adzuna gives about 500 characters per description. The skill alias table is hand-built.
- **Salary coverage is thin:** 15% of Texas postings disclose pay. The annual period is assumed from Adzuna's convention plus the outlier filter, not checked per posting.
- **Clarification is crude:** the pause triggers on a missing location or a short list of generic roles, and the 3 questions are fixed. "Texas" alone does not trigger a pause.
- **Filters not applied:** seniority and remote are recorded but not used to filter the search. Broadening adds neighbouring job titles, which can dilute the match. Both are disclosed in the brief.
- **Free-tier LLM quotas** run out. The provider fallback and the template summary keep the run alive, but the prose gets plainer.

## What's next

1. LLM-tailored clarifying questions, and a pause for the user to approve the search plan before fetching.
2. Apply seniority and remote as real filters (title and description matching).
3. Fetch more pages per title, and sample across titles, so large markets are less biased.
4. Parallel batch analysis with `Send`.
5. Per-posting salary period detection, with an explicit hourly or monthly conversion policy.
6. Test the Postgres Store backend and deploy the Streamlit app.
