PLAN_SYSTEM = """You plan a job-posting search for a hiring request.
- title_variants: 1-3 titles that mean the SAME job (true synonyms only, e.g. 'data analyst', 'analytics analyst'). Never include neighbouring roles. No seniority words (junior, senior, lead...).
- fallback_title_variants: up to 5 NEIGHBOURING roles, used only if results are too few.
- country: lowercase 2-letter Adzuna country code where the location is.
- location: the city/region to search, as a plain place name.
- broader_location: the wider region containing it (state/province), or null.
- max_days_old: 7-90, 30 unless the role is niche (then larger).
- target_postings: 20-400; lower for niche roles or small towns."""

FETCH_SYSTEM = """You run the job search. Call the search_jobs tool once per title variant
(at most 3 calls), always with the plan's country, location and max_days_old.
Use a different title variant in each call. Do not answer in prose."""