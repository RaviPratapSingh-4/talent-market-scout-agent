from typing import Literal

from pydantic import BaseModel
from pydantic import Field, field_validator
from app.config import COUNTRY_CURRENCY

class Posting(BaseModel):
    id: str
    title: str
    employer: str | None = None
    location: str | None = None
    url: str | None = None
    created: str | None = None
    category: str | None = None
    description: str = ""
    salary_min: float | None = None
    salary_max: float | None = None
    salary_is_predicted: bool = False
    country: str
    locations: list[str] = []
    merged_ids: list[str] = []


class SearchPlan(BaseModel):
    title_variants: list[str] = Field(min_length=1, max_length=3)
    fallback_title_variants: list[str] = Field(default_factory=list, max_length=5)
    country: str
    location: str
    broader_location: str | None = None
    max_days_old: int = Field(default=30, ge=7, le=90)
    target_postings: int = Field(default=100, ge=20, le=400)

    @field_validator("country")
    @classmethod
    def _country(cls, v):
        v = v.strip().lower()
        if v not in COUNTRY_CURRENCY:
            raise ValueError(f"country must be one of {sorted(COUNTRY_CURRENCY)}")
        return v
    
class PostingSkills(BaseModel):
    id: str
    skills: list[str] = Field(default_factory=list, max_length=15)

class SkillBatch(BaseModel):
    postings: list[PostingSkills]


# ---------- market brief (final output) ----------
class BriefProse(BaseModel):
    """The ONLY part of the brief the LLM writes. Everything else is deterministic."""
    summary: str
    recommended_title: str
    lead_skills: list[str] = Field(default_factory=list, max_length=8)

Confidence = Literal["High", "Medium", "Low"]

class Insight(BaseModel):
    kind: Literal["demand", "recency", "employers", "salary", "skill"]
    text: str
    confidence: Confidence
    supporting_postings: int
    posting_ids: list[str]

class SalaryBand(BaseModel):
    status: Literal["ok", "insufficient"]
    currency: str
    period: str = "annual"
    low: float | None = None          # middle 50% lower bound (p25)
    median: float | None = None
    high: float | None = None         # middle 50% upper bound (p75)
    n_comparable: int
    disclosure_pct: float
    note: str

class Recommendations(BaseModel):
    job_titles: list[str]
    salary_band: SalaryBand
    lead_skills: list[str]

class HiringOutlook(BaseModel):
    rating: Literal["Favourable", "Competitive", "Hard to fill"]
    reason: str

class QA(BaseModel):
    question: str
    answer: str

class RunNotes(BaseModel):
    questions_and_answers: list[QA]
    postings_analysed: int
    postings_with_skills_analysed: int
    assumptions: list[str]
    limitations: list[str]
    process_log: list[str]

class MarketBrief(BaseModel):
    role: str
    location: str
    summary: str
    summary_source: str               # "llm:<provider>" or "template"
    insights: list[Insight]
    recommendations: Recommendations
    hiring_outlook: HiringOutlook
    run_notes: RunNotes
    evidence: dict[str, dict]         # posting_id -> title, employer, location, url, created, salary
