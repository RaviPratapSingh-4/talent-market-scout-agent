# Talent market brief: Data Analyst, Pune

## Summary
In Pune, there are 35 postings for data analyst‑type roles, posted by 22 distinct employers, with 16 using the exact requested titles. Recent activity shows 8 postings in the last 7 days, 13 in the last 14 days, and 22 in the last 30 days. Pay data is too sparse to compare, and because only 16 of the 35 postings match the requested titles, some postings are neighbouring roles.

## Insights
- **[High confidence, 35 postings]** 35 relevant postings from 22 distinct employers were analysed. Only 16 match the requested title(s) ['data analyst', 'analytics analyst', 'data insights analyst']; the other 19 match neighbouring titles that were added when the search was broadened.
- **[High confidence, 35 postings]** 13 of 35 dated postings (37.1%) were posted in the last 14 days and 22 in the last 30 days.
- **[Medium confidence, 15 postings]** Top employers by postings: Citigroup (4), Cummins Inc. (4), EXL (3), Advanced Energy (2), Comscore (2).
- **[Low confidence, 3 postings]** Salary comparison is not possible: only 3 comparable salaries; need 10. Only 8.6% of postings disclose pay.
- **[Low confidence, 5 postings]** Python is mentioned in 5 of 35 analysed postings (14.3%), counted from the visible posting text, so this is a lower bound.
- **[Low confidence, 4 postings]** AWS is mentioned in 4 of 35 analysed postings (11.4%), counted from the visible posting text, so this is a lower bound.
- **[Low confidence, 4 postings]** SQL is mentioned in 4 of 35 analysed postings (11.4%), counted from the visible posting text, so this is a lower bound.
- **[Low confidence, 3 postings]** dbt is mentioned in 3 of 35 analysed postings (8.6%), counted from the visible posting text, so this is a lower bound.
- **[Low confidence, 2 postings]** Apache Spark is mentioned in 2 of 35 analysed postings (5.7%), counted from the visible posting text, so this is a lower bound.

## Recommendations
- **Job titles:** Data Analyst, Analytics Analyst, Data Insights Analyst
- **Salary band:** No salary band given: only 3 comparable salaries; need 10.
- **Skills to lead the job description with:** Python, AWS, SQL, dbt, Apache Spark

## Hiring outlook
**Favourable**: 35 postings from 22 employers; demand-side proxy only, no candidate-supply data.

## Run notes
**Questions and answers**
- No clarification was needed.

**Postings analysed:** 35 (35 analysed for skills)

**Assumptions**
- Salaries are annual, in INR (market currency of the search country); only employer-disclosed pay is used, Adzuna-estimated pay is excluded, nothing is converted.
- Search: titles ['data analyst', 'analytics analyst', 'data insights analyst', 'business analyst', 'data scientist', 'data engineer', 'reporting analyst', 'market analyst'], location 'Pune', last 90 days.
- Confidence: High needs 30+ supporting postings, Medium 10-29, Low under 10; salary insights drop one level when under 20% of postings disclose pay (this run: 8.6%).
- Counts reflect postings indexed by Adzuna only, not total market size; coverage varies by country.
- Hiring outlook is a demand-side proxy from posting count and employer count (Favourable under 50 postings or 10 employers; Hard to fill at 200+ postings and 25+ employers; otherwise Competitive).

**Limitations**
- Broadening attempt 1: date range widened to 90 days and alternative job titles added
- Skills come from Adzuna's truncated description (about 500 characters) plus the title, so counts are a lower bound on what full job ads mention
- Salary statistics withheld: only 3 comparable salaries; need 10
- 1 salary range(s) wider than 3x (max/min)

**Processing log**
- Plan (groq): titles=['data analyst', 'analytics analyst', 'data insights analyst'], Pune [in], last 30 days, target 150, market currency INR
- Fetch (groq): 1 search call(s), 53 postings pulled; Adzuna reports up to 53 matches
- Cleaning: 53 fetched → 11 kept (0 duplicate IDs, 0 same-ad merges, 42 off-topic titles removed)
- Broadening attempt 1: date range widened to 90 days and alternative job titles added
- Fetch (groq): 1 search call(s), 96 postings pulled; Adzuna reports up to 96 matches
- Cleaning: 149 fetched → 35 kept (53 duplicate IDs, 1 same-ad merges, 60 off-topic titles removed)
- Skills (groq): 35/35 postings analysed in 1 chunk(s); 0 ungrounded skill mention(s) rejected
- Stats: 35 postings, 22 employers; salary insufficient (n=3, disclosed 8.6%)

_Summary written by: llm:groq. Every statistic traces to posting IDs listed in the JSON (`insights[].posting_ids`, `evidence`)._
