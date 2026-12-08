from datetime import time
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field


class ItineraryActivity(BaseModel):
    start_time: time | None = None
    title: str = Field(min_length=1, max_length=200)
    location: str | None = Field(default=None, max_length=200)
    category: Literal["transport", "lodging", "activity", "meal", "break", "free_time"] = "activity"
    duration_minutes: int | None = Field(default=None, ge=15, le=1440)
    travel_time_minutes: int | None = Field(default=None, ge=0, le=1440)
    opening_hours_verified: bool = False
    source_url: str | None = None
    notes: str | None = Field(default=None, max_length=500)


class ItineraryDay(BaseModel):
    day_number: int = Field(ge=1, le=365)
    theme: str = Field(min_length=1, max_length=200)
    activities: list[ItineraryActivity] = Field(default_factory=list, max_length=30)
    breaks_and_meals: list[str] = Field(default_factory=list, max_length=20)
    location_order: list[str] = Field(default_factory=list, max_length=30)


class ItineraryPlan(BaseModel):
    destination: str
    duration_days: int = Field(ge=1, le=365)
    status: Literal["draft", "partial", "mock"] = "draft"
    days: list[ItineraryDay] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    source_urls: list[str] = Field(default_factory=list)


class AccommodationOption(BaseModel):
    name: str
    location: str
    category: str | None = None
    price: Decimal | None = None
    currency: str | None = None
    estimated: bool = True
    booking_available: bool = False
    availability_status: Literal["live", "estimated", "unavailable", "not_configured"] = "unavailable"
    source_url: str | None = None
    details: list[str] = Field(default_factory=list)


class AccommodationPlan(BaseModel):
    destination: str
    status: Literal["live", "mock", "partial", "unavailable", "not_configured"] = "unavailable"
    options: list[AccommodationOption] = Field(default_factory=list)
    disclaimer: str = "Accommodation availability and prices are not confirmed until verified with the provider."


class CombinedTravelPlanRequest(BaseModel):
    destination: str = Field(min_length=1, max_length=200)
    duration_days: int = Field(ge=1, le=365)
    travelers: int = Field(ge=1, le=100)
    budget: Decimal | None = Field(default=None, gt=0)
    currency: str = Field(default="USD", min_length=3, max_length=3)
    interests: list[str] = Field(default_factory=list, max_length=30)
    pace: Literal["relaxed", "balanced", "fast"] = "balanced"
    accommodation_preference: str = Field(default="any", max_length=100)
