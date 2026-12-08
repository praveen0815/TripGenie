from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator


class BudgetOptionOverrides(BaseModel):
    transportation_per_traveler: Decimal | None = Field(default=None, gt=0, decimal_places=2)
    accommodation_per_night: Decimal | None = Field(default=None, gt=0, decimal_places=2)
    food_per_traveler_per_day: Decimal | None = Field(default=None, gt=0, decimal_places=2)
    activities_per_traveler_per_day: Decimal | None = Field(default=None, gt=0, decimal_places=2)


class TravelBudgetRequest(BaseModel):
    total_budget: Decimal = Field(gt=0, decimal_places=2)
    currency: str = Field(min_length=3, max_length=3)
    duration_days: int = Field(ge=1, le=365)
    travelers: int = Field(ge=1, le=100)
    nights: int | None = Field(default=None, ge=1, le=365)
    transportation_style: Literal["budget", "standard", "premium"] = "standard"
    overrides: BudgetOptionOverrides = Field(default_factory=BudgetOptionOverrides)

    @field_validator("currency")
    @classmethod
    def normalize_currency(cls, value: str) -> str:
        normalized = value.upper()
        if normalized not in {"USD", "EUR", "GBP", "INR"}:
            raise ValueError("Currency must be one of USD, EUR, GBP, or INR.")
        return normalized

    @model_validator(mode="after")
    def validate_nights(self) -> "TravelBudgetRequest":
        if self.nights is not None and self.nights > self.duration_days:
            raise ValueError("nights cannot exceed duration_days")
        return self


class BudgetBreakdown(BaseModel):
    transportation: Decimal
    accommodation: Decimal
    food: Decimal
    activities: Decimal
    contingency: Decimal
    total_estimated: Decimal


class TravelOptionEstimate(BaseModel):
    option: Literal["lower_cost", "balanced", "comfortable"]
    breakdown: BudgetBreakdown
    remaining_or_overrun: Decimal
    is_over_budget: bool
    alternatives: list[str] = Field(default_factory=list)


class TravelBudgetResult(BaseModel):
    currency: str
    total_budget: Decimal
    duration_days: int
    travelers: int
    options: list[TravelOptionEstimate]
    recommended_option: Literal["lower_cost", "balanced", "comfortable"] | None
    budget_overrun: bool
    disclaimer: str = "All costs are deterministic planning estimates, not confirmed prices."
