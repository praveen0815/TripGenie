from datetime import date, datetime, time
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import AliasChoices, BaseModel, ConfigDict, Field, field_validator, model_validator


class DestinationInput(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    country: str | None = Field(default=None, max_length=100)
    stay_nights: int | None = Field(default=None, ge=1, le=365)


class TravelerInput(BaseModel):
    traveler_type: str = Field(default="adult", max_length=50)
    age: int | None = Field(default=None, ge=0, le=120)
    name: str | None = Field(default=None, max_length=100)
    needs: dict = Field(default_factory=dict)


class BudgetBreakdownInput(BaseModel):
    category: str = Field(min_length=1, max_length=100)
    amount: Decimal = Field(gt=0, decimal_places=2)
    currency: str = Field(default="USD", min_length=3, max_length=3)
    notes: str | None = Field(default=None, max_length=500)

    @field_validator("currency")
    @classmethod
    def normalize_currency(cls, value: str) -> str:
        return value.upper()


class AccommodationPreferenceInput(BaseModel):
    accommodation_type: str = Field(default="any", max_length=50)
    star_rating: int | None = Field(default=None, ge=1, le=5)
    max_price_per_night: Decimal | None = Field(default=None, gt=0, decimal_places=2)
    amenities: dict = Field(default_factory=dict)


class TravelPreferenceInput(BaseModel):
    pace: Literal["relaxed", "balanced", "fast"] = "balanced"
    interests: list[str] = Field(default_factory=list, max_length=30)
    dietary_requirements: list[str] = Field(default_factory=list, max_length=30)
    accessibility_needs: list[str] = Field(default_factory=list, max_length=30)
    transportation: list[str] = Field(default_factory=list, max_length=30)
    notes: str | None = Field(default=None, max_length=1000)


class TripCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    origin: str | None = Field(default=None, max_length=200)
    start_date: date | None = None
    end_date: date | None = None
    flexible_dates: bool = True
    budget_amount: Decimal | None = Field(default=None, gt=0, decimal_places=2)
    budget_currency: str | None = Field(default=None, min_length=3, max_length=3)
    status: Literal["draft", "planning", "ready", "archived"] = "draft"
    destinations: list[DestinationInput] = Field(default_factory=list, max_length=20)
    travelers: list[TravelerInput] = Field(default_factory=list, max_length=50)
    budget_breakdowns: list[BudgetBreakdownInput] = Field(default_factory=list, max_length=20)
    accommodation_preferences: list[AccommodationPreferenceInput] = Field(default_factory=list, max_length=10)
    travel_preferences: TravelPreferenceInput | None = None

    @field_validator("budget_currency")
    @classmethod
    def normalize_currency(cls, value: str | None) -> str | None:
        return value.upper() if value else value

    @model_validator(mode="after")
    def validate_dates(self) -> "TripCreate":
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValueError("end_date must be on or after start_date")
        return self


class TripUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    origin: str | None = Field(default=None, max_length=200)
    start_date: date | None = None
    end_date: date | None = None
    flexible_dates: bool | None = None
    budget_amount: Decimal | None = Field(default=None, gt=0, decimal_places=2)
    budget_currency: str | None = Field(default=None, min_length=3, max_length=3)
    status: Literal["draft", "planning", "ready", "archived"] | None = None

    @field_validator("budget_currency")
    @classmethod
    def normalize_currency(cls, value: str | None) -> str | None:
        return value.upper() if value else value


class DestinationResponse(DestinationInput):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    sequence: int


class TravelerResponse(TravelerInput):
    model_config = ConfigDict(from_attributes=True)
    id: UUID


class BudgetBreakdownResponse(BudgetBreakdownInput):
    model_config = ConfigDict(from_attributes=True)
    id: UUID


class AccommodationPreferenceResponse(AccommodationPreferenceInput):
    model_config = ConfigDict(from_attributes=True)
    id: UUID


class TravelPreferenceResponse(TravelPreferenceInput):
    model_config = ConfigDict(from_attributes=True)
    id: UUID


class TripResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    origin: str | None
    start_date: date | None
    end_date: date | None
    flexible_dates: bool
    budget_amount: Decimal | None
    budget_currency: str | None
    status: str
    created_at: datetime
    updated_at: datetime
    destinations: list[DestinationResponse] = Field(default_factory=list)
    travelers: list[TravelerResponse] = Field(default_factory=list)
    budget_breakdowns: list[BudgetBreakdownResponse] = Field(default_factory=list)
    accommodation_preferences: list[AccommodationPreferenceResponse] = Field(default_factory=list)
    travel_preferences: TravelPreferenceResponse | None = None


class DailyActivityInput(BaseModel):
    day_number: int = Field(ge=1, le=365)
    sequence: int = Field(default=0, ge=0, le=100)
    title: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    activity_type: Literal["transport", "lodging", "activity", "meal", "free_time"] = "activity"
    location_name: str | None = Field(default=None, max_length=200)
    start_time: time | None = None
    end_time: time | None = None
    estimated_cost: Decimal | None = Field(default=None, ge=0, decimal_places=2)
    currency: str | None = Field(default=None, min_length=3, max_length=3)
    metadata: dict = Field(default_factory=dict)

    @field_validator("currency")
    @classmethod
    def normalize_currency(cls, value: str | None) -> str | None:
        return value.upper() if value else value


class DailyActivityResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    day_number: int
    sequence: int
    title: str
    description: str | None = None
    activity_type: str
    location_name: str | None = None
    start_time: time | None = None
    end_time: time | None = None
    estimated_cost: Decimal | None = None
    currency: str | None = None
    metadata_: dict = Field(
        default_factory=dict,
        validation_alias=AliasChoices("metadata_", "metadata"),
        serialization_alias="metadata",
    )


class ItineraryCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    status: Literal["draft", "generated", "edited", "approved"] = "draft"
    assumptions: list[str] = Field(default_factory=list, max_length=100)
    model_name: str | None = Field(default=None, max_length=100)
    prompt_version: str = Field(default="phase-4-v1", max_length=100)
    created_by: Literal["user", "agent"] = "user"
    activities: list[DailyActivityInput] = Field(default_factory=list, max_length=500)


class ItineraryUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    status: Literal["draft", "generated", "edited", "approved"] | None = None
    assumptions: list[str] | None = None
    model_name: str | None = Field(default=None, max_length=100)
    activities: list[DailyActivityInput] | None = None


class ItineraryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    trip_id: UUID
    version_number: int
    title: str
    status: str
    assumptions: list[str]
    model_name: str | None
    prompt_version: str
    created_by: str
    created_at: datetime
    activities: list[DailyActivityResponse] = Field(default_factory=list)
