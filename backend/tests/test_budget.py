from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.domain.budget.agent import TravelBudgetAgent
from app.domain.budget.schemas import BudgetOptionOverrides, TravelBudgetRequest


def test_budget_agent_calculates_deterministic_total() -> None:
    request = TravelBudgetRequest(
        total_budget=Decimal("1500"),
        currency="USD",
        duration_days=5,
        travelers=2,
        nights=4,
        overrides=BudgetOptionOverrides(
            transportation_per_traveler=Decimal("100"),
            accommodation_per_night=Decimal("100"),
            food_per_traveler_per_day=Decimal("30"),
            activities_per_traveler_per_day=Decimal("20"),
        ),
    )
    result = TravelBudgetAgent().estimate(request)
    balanced = result.options[1]
    assert balanced.breakdown.transportation == Decimal("200.00")
    assert balanced.breakdown.accommodation == Decimal("400.00")
    assert balanced.breakdown.food == Decimal("300.00")
    assert balanced.breakdown.activities == Decimal("200.00")
    assert balanced.breakdown.contingency == Decimal("110.00")
    assert balanced.breakdown.total_estimated == Decimal("1210.00")
    assert balanced.remaining_or_overrun == Decimal("290.00")
    assert balanced.is_over_budget is False


def test_budget_agent_identifies_overrun_and_alternatives() -> None:
    request = TravelBudgetRequest(
        total_budget=Decimal("100"),
        currency="USD",
        duration_days=7,
        travelers=4,
    )
    result = TravelBudgetAgent().estimate(request)
    assert result.budget_overrun is True
    assert result.recommended_option is None
    assert result.options
    assert result.options[0].alternatives
    assert "not confirmed" in result.disclaimer.lower()


def test_budget_validation_rejects_invalid_values() -> None:
    with pytest.raises(ValidationError):
        TravelBudgetRequest(
            total_budget=Decimal("-10"),
            currency="USD",
            duration_days=3,
            travelers=2,
        )
    with pytest.raises(ValidationError):
        TravelBudgetRequest(
            total_budget=Decimal("500"),
            currency="CAD",
            duration_days=3,
            travelers=2,
        )
    with pytest.raises(ValidationError):
        TravelBudgetRequest(
            total_budget=Decimal("500"),
            currency="USD",
            duration_days=3,
            travelers=2,
            nights=4,
        )
