# Talent market brief: Data Engineer, Texas

## Summary
In Texas, there are 216 Data Engineer postings from 138 distinct employers. Recent activity shows 87 postings in the last 7 days, 126 in the last 14 days, and all 216 in the last 30 days. Pay data is available, with a median salary of USD 143,200 and a middle 50% range of USD 111,385 to USD 165,200.

## Insights
- **[High confidence, 216 postings]** 216 relevant postings from 138 distinct employers were analysed.
- **[High confidence, 216 postings]** 126 of 216 dated postings (58.3%) were posted in the last 14 days and 216 in the last 30 days.
- **[High confidence, 49 postings]** Top employers by postings: IBM (20), Deloitte (8), Capital One (7), Charles Schwab (7), Eliassen Group (7).
- **[Medium confidence, 31 postings]** Median disclosed annual salary is USD 143,200; the middle 50% is USD 111,385 to USD 165,200 (n=31 of 216 postings; 15.3% disclose pay; employer-disclosed only, no currency conversion).
- **[High confidence, 31 postings]** SQL is mentioned in 31 of 216 analysed postings (14.4%), counted from the visible posting text, so this is a lower bound.
- **[Medium confidence, 29 postings]** Python is mentioned in 29 of 216 analysed postings (13.4%), counted from the visible posting text, so this is a lower bound.
- **[Medium confidence, 24 postings]** ETL is mentioned in 24 of 216 analysed postings (11.1%), counted from the visible posting text, so this is a lower bound.
- **[Medium confidence, 21 postings]** Databricks is mentioned in 21 of 216 analysed postings (9.7%), counted from the visible posting text, so this is a lower bound.
- **[Medium confidence, 20 postings]** Red Hat is mentioned in 20 of 216 analysed postings (9.3%), counted from the visible posting text, so this is a lower bound.

## Recommendations
- **Job titles:** Data Engineer, Data Platform Engineer, Data Integration Engineer
- **Salary band:** Employer-disclosed annual pay in USD; middle 50% of 31 postings.
  - USD 111,385 to 165,200 annual (median 143,200; n=31, 15.3% of postings disclose pay)
- **Skills to lead the job description with:** SQL, Python, ETL, Databricks, Red Hat

## Hiring outlook
**Hard to fill**: 216 postings from 138 employers; demand-side proxy only, no candidate-supply data. Fetch was capped, so true demand may be higher.

## Run notes
**Questions and answers**
- What kind of role exactly (e.g. data, backend, mechanical)? -> Data Engineer
- Seniority: junior, mid or senior? -> senior
- Remote, hybrid or on-site? -> remote

**Postings analysed:** 216 (216 analysed for skills)

**Assumptions**
- Salaries are annual, in USD (market currency of the search country); only employer-disclosed pay is used, Adzuna-estimated pay is excluded, nothing is converted.
- Search: titles ['data engineer', 'data platform engineer', 'data integration engineer'], location 'Texas', last 30 days.
- Confidence: High needs 30+ supporting postings, Medium 10-29, Low under 10; salary insights drop one level when under 20% of postings disclose pay (this run: 15.3%).
- Counts reflect postings indexed by Adzuna only, not total market size; coverage varies by country.
- Hiring outlook is a demand-side proxy from posting count and employer count (Favourable under 50 postings or 10 employers; Hard to fill at 200+ postings and 25+ employers; otherwise Competitive).
- Seniority preference 'senior' was recorded but NOT applied as a search filter; postings of all kinds are included.
- Remote preference 'remote' was recorded but NOT applied as a search filter; postings of all kinds are included.

**Limitations**
- Skills come from Adzuna's truncated description (about 500 characters) plus the title, so counts are a lower bound on what full job ads mention
- 'data engineer': analysed the first 250 of 3232 Adzuna matches
- 183 postings with Adzuna-estimated salaries were excluded
- 2 salary value(s) excluded as >10x from the median
- 1 salary range(s) wider than 3x (max/min)

**Processing log**
- Clarification: 3 questions asked and answered
- Plan (groq): titles=['data engineer', 'data platform engineer', 'data integration engineer'], Texas [us], last 30 days, target 200, market currency USD
- Fetch (groq): 1 search call(s), 250 postings pulled; Adzuna reports up to 3232 matches
- Cleaning: 250 fetched → 216 kept (0 duplicate IDs, 0 same-ad merges, 34 off-topic titles removed)
- LLM fallback: groq attempt 1 failed: rate limit/quota exceeded (provider says retry in 2s)
- LLM fallback: groq attempt 1 failed: rate limit/quota exceeded (provider says retry in 5s)
- LLM fallback: groq attempt 1 failed: rate limit/quota exceeded (provider says retry in 2s)
- LLM fallback: groq attempt 1 failed: rate limit/quota exceeded (provider says retry in 2s)
- LLM fallback: groq attempt 1 failed: rate limit/quota exceeded (provider says retry in 2s)
- LLM fallback: groq attempt 1 failed: rate limit/quota exceeded (provider says retry in 5s)
- LLM fallback: groq attempt 1 failed: rate limit/quota exceeded (provider says retry in 2s)
- LLM fallback: groq attempt 1 failed: rate limit/quota exceeded (provider says retry in 3s)
- LLM fallback: groq attempt 1 failed: rate limit/quota exceeded (provider says retry in 5s)
- LLM fallback: groq attempt 1 failed: rate limit/quota exceeded (provider says retry in 5s)
- Skills (groq): 216/216 postings analysed in 2 chunk(s); 6 ungrounded skill mention(s) rejected
- Stats: 216 postings, 138 employers; salary ok (n=31, disclosed 15.3%)

_Summary written by: llm:groq. Every statistic traces to posting IDs listed in the JSON (`insights[].posting_ids`, `evidence`)._
