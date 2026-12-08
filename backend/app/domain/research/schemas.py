from typing import Literal

from pydantic import BaseModel, Field

from app.domain.external.schemas import ToolResult


class DestinationResearchRequest(BaseModel):
    destination: str = Field(min_length=1, max_length=200)
    interests: list[str] = Field(default_factory=list, max_length=30)
    include_weather: bool = True
    include_accommodation: bool = False


class ResearchItem(BaseModel):
    name: str
    category: str
    description: str | None = None
    source_url: str | None = None


class DestinationResearchResult(BaseModel):
    destination: str
    status: Literal["live", "mock", "partial", "unavailable"]
    summary: str
    attractions: list[ResearchItem] = Field(default_factory=list)
    sightseeing_locations: list[ResearchItem] = Field(default_factory=list)
    local_experiences: list[ResearchItem] = Field(default_factory=list)
    food: list[ResearchItem] = Field(default_factory=list)
    categories: list[str] = Field(default_factory=list)
    sources: list[dict] = Field(default_factory=list)
    weather: dict | None = None
    accommodations: dict | None = None
    missing_or_unreliable: list[str] = Field(default_factory=list)
    disclaimer: str = "Information may require independent verification. Real-time availability or prices are not guaranteed."
