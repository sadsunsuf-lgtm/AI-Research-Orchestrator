from typing import List, Literal

from pydantic import BaseModel, Field


class Credentials(BaseModel):
    email: str = Field(max_length=254)
    password: str = Field(max_length=200)


class ResearchRequest(BaseModel):
    topic: str = Field(min_length=3, max_length=300, examples=["solar power in Pakistan"])
    subtopics: List[str] = Field(default_factory=list, max_length=4)
    depth: Literal["Quick", "Standard", "Deep"] = "Standard"
    citation_style: Literal["APA", "MLA", "IEEE", "Chicago"] = "APA"
