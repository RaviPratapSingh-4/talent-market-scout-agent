# Talent Market Scout Agent

**Live demo:** https://ravi-talent-scout.streamlit.app/ (free tier: the first load can take a minute to wake up, and a run takes 2 to 5 minutes).

**Demo video (2-3 min):** https://drive.google.com/file/d/1_VpceZ4H9hu4bDqRl_Ib2i_DALXV9aDB/view?usp=sharing

A human-in-the-loop agent (LangGraph + LangChain) that turns a hiring request such as *"Data Analyst, Bangalore"* into an evidence-backed market brief: how many jobs are open, what they pay, which skills employers mention, and how hard the role looks to fill. The brief is produced as JSON and Markdown, and every number traces back to real job postings.

**Core rule: Python computes every number; the LLM only plans, extracts skills, and writes prose.** A number guard checks the written summary against the computed stats before it is published.

## How it works

```mermaid
flowchart TD
    A[intake] -->|request unclear| B[clarify: interrupt, ask user]
    A -->|clear| C[plan]
    B --> C
    C --> D[fetch: LLM calls search_jobs tool]
    D --> E[clean: dedupe, drop off-topic titles]
    E --> F{check_sufficiency}
    F -->|too few, retries < 2| G[broaden]
    G --> D
    F -->|enough, or retries used up| H[analyse: skills in batches]
    H --> I[compute_stats: deterministic]
    I --> J[brief: prose + number guard]
    J --> K[save_prefs]
```

| Node | What it does |
|---|---|
| `intake` | Loads saved preferences from the Store, decides whether the request needs clarification. |
| `clarify` | Calls `interrupt()` with 3 questions. Resumes with `Command(resume=answers)`. |
| `plan` | LLM drafts title variants, location, country, date window, target count (structured output). |
| `fetch` | LLM is bound to the `search_jobs` tool and decides what to search. Country, location and date window are taken from the plan, not the model. Full postings go to state, not into the LLM context. |
| `clean` | Dedupes by ID, merges the same ad posted for several cities, drops titles that do not match any variant. |
| `check_sufficiency` / `broaden` | Fewer than the target postings: widen the date window, add neighbouring titles, then widen the location. At most 2 retries, then continue and disclose it. |
| `analyse` | LLM extracts skills in batches of 15 postings (datasets over 200 are split into chunks). Each skill must literally appear in that posting's text, otherwise it is rejected. |
| `compute_stats` | Pure Python: volume, recency, employers, salary, skill counts. |
| `brief` | Insights, confidence tags, salary band and outlook are built in Python. The LLM writes only the summary and title, which the guard validates (retry once, then a deterministic template). |
| `save_prefs` | Saves only preferences the user stated explicitly (currency, seniority, remote). |

### State (`app/state.py`)

| Field | Meaning |
|---|---|
| `user_id` | Key for long-term preferences. |
| `request` | Role, location, seniority, remote, currency (after merging saved preferences and clarification answers). |
| `explicit` | Only what the user actually stated; this is what gets saved. |
| `loaded_prefs` | What the Store returned for this user. |
| `needs_clarification`, `clarify_questions`, `clarify_answers` | Drive the routing decision and the pause. |
| `search_plan` | Title variants, fallback titles, location, country, date window, target and minimum postings, currency. |
| `raw_postings` | Every fetch appends (reducer `operator.add`). |
| `postings`, `clean_stats` | Deduped postings and what cleaning removed. |
| `fetch_log` | Per-call pages fetched, Adzuna total matches, errors. |
| `retry_count`, `sufficient` | Drive the broaden loop. |
| `skills_by_posting` | `{posting_id: [skills]}` after grounding checks. |
| `stats` | Every number in the brief comes from here. |
| `limitations`, `run_notes` | Append-only lists (reducer `operator.add`) that end up in the brief's Run notes. |
| `brief`, `brief_markdown` | Final output. |

### Human-in-the-loop

`clarify` calls `interrupt()`. The `MemorySaver` checkpointer stores the paused run under its `thread_id`; resuming the same thread with `Command(resume=...)` re-runs the node and `interrupt()` returns the answers. Blank answers resume with `{"skipped": True}` because LangGraph treats an empty dict as an interrupt-id map and would not resume. A vague answer is allowed: the brief says the role stayed generic.

### Rules behind the numbers

- **Data:** Adzuna raw postings only. Adzuna's salary and histogram endpoints are not used.
- **Salary:** only employer-disclosed pay (Adzuna-predicted salaries excluded), annual per Adzuna's convention, in the market currency of the search country. Nothing is converted; a different requested currency is disclosed. A median needs at least 10 comparable salaries, otherwise the brief says so. Values beyond 10x the median are excluded and listed.
- **Skills:** counted once per posting, equivalent terms merged (Postgres/PostgreSQL), shown only if mentioned in at least 2 postings.
- **Confidence:** High at 30+ supporting postings, Medium 10-29, Low under 10. Salary insights drop one level when under 20% of postings disclose pay.
- **Hiring outlook:** a demand-side proxy. Favourable under 50 postings or under 10 employers; Hard to fill at 200+ postings and 25+ employers; otherwise Competitive.
- **LLM providers:** Gemini and Groq with an explicit fallback loop (`app/llm.py`). Quota errors park a provider, short "try again in Ns" hints are waited out, and every fallback is logged in the brief's process log.

## Setup

Python 3.12. From the repo root (PowerShell):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env     # then fill in the keys
```

`.env` keys:

| Key | Purpose |
|---|---|
| `ADZUNA_APP_ID`, `ADZUNA_APP_KEY` | Free Adzuna key (jobs data). |
| `ADZUNA_COUNTRY` | Default country code. |
| `GOOGLE_API_KEY` | Gemini (optional if Groq is set). |
| `GROQ_API_KEY` | Groq (optional if Gemini is set). |
| `GEMINI_MODEL`, `GROQ_MODEL` | Model names (defaults in `.env.example`). |
| `LLM_ORDER` | Provider order, e.g. `groq,gemini` (default `gemini,groq`). Free tiers are small, so pick the one with quota. |
| `DATABASE_URL` | Optional Postgres for saved preferences. Without it, SQLite at `.data/prefs.sqlite`. |

Never commit `.env`.

## Run

```powershell
streamlit run streamlit_app.py     # web UI: form, clarifying pause, brief, JSON, evidence table
python run.py demo                 # CLI: one ambiguous and one clear request, scripted answers
python -m pytest -q                # 65 tests, mocks and fixtures only, no API calls or keys needed
```

### Docker

```powershell
docker build -t talent-scout .
docker run --rm -p 8501:8501 --env-file .env -v scout-data:/app/.data talent-scout
```

Then open http://localhost:8501. The keys come from your local `.env` at run time and are never copied into the image (`.dockerignore` excludes it). The named volume `scout-data` keeps saved preferences between runs.

Scripts in `scripts/` are small live checks (`python -m scripts.<name>`), for example `llm_check`, `tool_check`, `live_brief`.

## Samples

`samples/` holds three complete runs, each with `brief.json`, `brief.md` and `questions.json`:

- `data_analyst_bangalore`: clear request, goes straight through.
- `engineer_texas`: ambiguous request, pauses and asks 3 questions.
- `data_analyst_pune`: extra clear request.

## Project layout

```
app/graph.py        StateGraph wiring and routing
app/state.py        typed state
app/nodes/          one file per node
app/tools/adzuna.py search_jobs @tool, pagination, retries, validation
app/stats.py        all statistics (pure Python)
app/insights.py     insights, confidence tags, salary band, outlook
app/guard.py        number guard for LLM prose
app/llm.py          provider fallback, structured output
app/store.py        long-term preference Store
streamlit_app.py    UI
Dockerfile          container image for the Streamlit app
tests/              65 tests with fixtures
```

## Known limitations

- **Fetch cap:** one search call reads at most 5 pages of 50 postings, and at most 3 calls run per fetch. For big markets this is a sample (the Texas sample analysed 250 of 3,232 matches), ordered by Adzuna's relevance, not random. The outlook thresholds count postings, so a large market tends to land on "Hard to fill" partly because of this cap; the brief says when the fetch was capped.
- **Outlook is demand-only.** There is no candidate-supply data, so it is a proxy, and the thresholds are judgement calls, not fitted to data.
- **Skills are lower bounds.** Adzuna returns about 500 characters of each description, so skills are "mentioned", never "required". The alias table is hand-built.
- **Salary:** often few postings disclose pay (15% in the Texas sample). The annual period comes from Adzuna's convention plus the outlier filter, not from a per-posting check.
- **Seniority and remote** are recorded but not applied as search filters; the brief says so.
- **Clarification is simple.** Whether to pause is a rule (location missing, or role in a short generic list such as "engineer"), and the 3 questions are fixed, not tailored to the request. An ambiguous location such as "Texas" does not trigger a pause by itself.
- **Broadening adds neighbouring job titles;** the brief reports how many postings match the requested titles exactly.
- **Coverage:** counts reflect postings indexed by Adzuna, not total market size, and vary by country.
- **LLM quota:** free tiers run out. The fallback and the deterministic summary template keep the run alive, but quality drops.
- **Not built:** plan-approval pause and parallel batch analysis with `Send` (batches run sequentially). The Postgres Store backend is untested; SQLite is what was verified.
- **Paused runs live in memory** (`MemorySaver`); restarting the app loses a paused run.
- **Deployed app storage:** saved preferences use a local SQLite file, which may reset when the Streamlit Cloud app restarts.