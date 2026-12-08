from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class ConversationMessage(BaseModel):
    role: Literal["system", "user", "assistant"]
    content: str = Field(min_length=1, max_length=4000)


class TravelUnderstandingRequest(BaseModel):
    request: str = Field(min_length=3, max_length=8000)
    conversation: list[ConversationMessage] = Field(default_factory=list, max_length=30)


class ExtractedBudget(BaseModel):
    amount: Decimal | None = Field(default=None, gt=0)
    currency: str | None = Field(default=None, min_length=3, max_length=3)

    @field_validator("currency")
    @classmethod
    def normalize_currency(cls, value: str | None) -> str | None:
        return value.upper() if value else value


class TravelUnderstanding(BaseModel):
    destination: str | None = None
    destinations: list[str] = Field(default_factory=list, max_length=20)
    budget: ExtractedBudget
    duration_days: int | None = Field(default=None, ge=1, le=365)
    travelers: int | None = Field(default=None, ge=1, le=100)
    interests: list[str] = Field(default_factory=list, max_length=30)
    pace: Literal["relaxed", "balanced", "fast"] = "balanced"
    accommodation_type: str = "any"
    transportation: list[str] = Field(default_factory=list, max_length=30)
    dietary_requirements: list[str] = Field(default_factory=list, max_length=30)
    missing_fields: list[str] = Field(default_factory=list)


class PlanningDraftRequest(TravelUnderstandingRequest):
    pass


class PlanningDay(BaseModel):
    day_number: int = Field(ge=1, le=365)
    theme: str = Field(min_length=1, max_length=200)
    suggested_activities: list[str] = Field(default_factory=list, max_length=20)
    assumptions: list[str] = Field(default_factory=list, max_length=20)


class TravelPlanningDraft(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    provider: Literal["mock", "gemini", "openai-compatible"]
    model: str = Field(min_length=1, max_length=100)
    destination_summary: str = Field(min_length=1, max_length=500)
    duration_days: int = Field(ge=1, le=365)
    budget_summary: str | None = Field(default=None, max_length=500)
    travelers: int = Field(ge=1, le=100)
    pace: Literal["relaxed", "balanced", "fast"] = "balanced"
    interests: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    days: list[PlanningDay] = Field(default_factory=list)
    disclaimer: str = "Draft only. Verify live schedules, prices, availability, and travel conditions."
