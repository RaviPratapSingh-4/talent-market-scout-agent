from pydantic import BaseModel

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