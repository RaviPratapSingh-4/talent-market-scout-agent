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