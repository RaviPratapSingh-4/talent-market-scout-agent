# Talent market brief: Data Analyst, Bangalore

## Summary
In Bangalore, there are 41 recent Data Analyst postings, representing 35 distinct employers. Of these, 17 were posted in the last 7 days, 29 in the last 14 days, and all 41 in the last 30 days. Pay data is too sparse to compare, as only 9.8% of postings disclosed salary.

## Insights
- **[High confidence, 41 postings]** 41 relevant postings from 35 distinct employers were analysed.
- **[High confidence, 41 postings]** 29 of 41 dated postings (70.7%) were posted in the last 14 days and 41 in the last 30 days.
- **[Medium confidence, 11 postings]** Top employers by postings: Eurofins GSC IT DC (3), Cisco (2), Euromonitor (2), Smiths Detection (2), Target (2).
- **[Low confidence, 4 postings]** Salary comparison is not possible: only 4 comparable salaries; need 10. Only 9.8% of postings disclose pay.
- **[Low confidence, 3 postings]** SQL is mentioned in 3 of 41 analysed postings (7.3%), counted from the visible posting text, so this is a lower bound.
- **[Low confidence, 2 postings]** Power BI is mentioned in 2 of 41 analysed postings (4.9%), counted from the visible posting text, so this is a lower bound.

## Recommendations
- **Job titles:** Data Analyst, Analytics Analyst, Data Insights Analyst
- **Salary band:** No salary band given: only 4 comparable salaries; need 10.
- **Skills to lead the job description with:** SQL, Power BI

## Hiring outlook
**Favourable**: 41 postings from 35 employers; demand-side proxy only, no candidate-supply data.

## Run notes
**Questions and answers**
- No clarification was needed.

**Postings analysed:** 41 (41 analysed for skills)

**Assumptions**
- Salaries are annual, in INR (market currency of the search country); only employer-disclosed pay is used, Adzuna-estimated pay is excluded, nothing is converted.
- Search: titles ['data analyst', 'analytics analyst', 'data insights analyst'], location 'Bangalore', last 30 days.
- Confidence: High needs 30+ supporting postings, Medium 10-29, Low under 10; salary insights drop one level when under 20% of postings disclose pay (this run: 9.8%).
- Counts reflect postings indexed by Adzuna only, not total market size; coverage varies by country.
- Hiring outlook is a demand-side proxy from posting count and employer count (Favourable under 50 postings or 10 employers; Hard to fill at 200+ postings and 25+ employers; otherwise Competitive).

**Limitations**
- Skills come from Adzuna's truncated description (about 500 characters) plus the title, so counts are a lower bound on what full job ads mention
- Salary statistics withheld: only 4 comparable salaries; need 10

**Processing log**
- Plan (groq): titles=['data analyst', 'analytics analyst', 'data insights analyst'], Bangalore [in], last 30 days, target 200, market currency INR
- Fetch (groq): 1 search call(s), 199 postings pulled; Adzuna reports up to 199 matches
- Cleaning: 199 fetched → 41 kept (0 duplicate IDs, 0 same-ad merges, 158 off-topic titles removed)
- LLM fallback: groq attempt 1 failed: rate limit/quota exceeded (provider says retry in 2s)
- Skills (groq): 41/41 postings analysed in 1 chunk(s); 0 ungrounded skill mention(s) rejected
- Stats: 41 postings, 35 employers; salary insufficient (n=4, disclosed 9.8%)

_Summary written by: llm:groq. Every statistic traces to posting IDs listed in the JSON (`insights[].posting_ids`, `evidence`)._
