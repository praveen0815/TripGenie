from decimal import Decimal, ROUND_HALF_UP

from app.domain.budget.schemas import (
    BudgetBreakdown,
    TravelBudgetRequest,
    TravelBudgetResult,
    TravelOptionEstimate,
)


CENT = Decimal("0.01")


class TravelBudgetAgent:
    DEFAULTS = {
        "USD": {
            "transportation": {"budget": Decimal("180"), "standard": Decimal("350"), "premium": Decimal("700")},
            "accommodation": {"budget": Decimal("70"), "standard": Decimal("150"), "premium": Decimal("300")},
            "food": {"budget": Decimal("25"), "standard": Decimal("45"), "premium": Decimal("90")},
            "activities": {"budget": Decimal("20"), "standard": Decimal("40"), "premium": Decimal("80")},
        },
        "EUR": {
            "transportation": {"budget": Decimal("160"), "standard": Decimal("320"), "premium": Decimal("650")},
            "accommodation": {"budget": Decimal("65"), "standard": Decimal("140"), "premium": Decimal("280")},
            "food": {"budget": Decimal("22"), "standard": Decimal("40"), "premium": Decimal("85")},
            "activities": {"budget": Decimal("18"), "standard": Decimal("38"), "premium": Decimal("75")},
        },
        "GBP": {
            "transportation": {"budget": Decimal("140"), "standard": Decimal("280"), "premium": Decimal("560")},
            "accommodation": {"budget": Decimal("55"), "standard": Decimal("120"), "premium": Decimal("240")},
            "food": {"budget": Decimal("20"), "standard": Decimal("35"), "premium": Decimal("70")},
            "activities": {"budget": Decimal("15"), "standard": Decimal("32"), "premium": Decimal("65")},
        },
        "INR": {
            "transportation": {"budget": Decimal("5000"), "standard": Decimal("10000"), "premium": Decimal("20000")},
            "accommodation": {"budget": Decimal("1800"), "standard": Decimal("4000"), "premium": Decimal("8000")},
            "food": {"budget": Decimal("700"), "standard": Decimal("1200"), "premium": Decimal("2500")},
            "activities": {"budget": Decimal("500"), "standard": Decimal("1000"), "premium": Decimal("2200")},
        },
    }

    def _money(self, value: Decimal) -> Decimal:
        return value.quantize(CENT, rounding=ROUND_HALF_UP)

    def estimate(self, payload: TravelBudgetRequest) -> TravelBudgetResult:
        nights = payload.nights if payload.nights is not None else max(payload.duration_days - 1, 1)
        defaults = self.DEFAULTS[payload.currency]
        styles = [
            ("lower_cost", "budget"),
            ("balanced", "standard"),
            ("comfortable", "premium"),
        ]
        options: list[TravelOptionEstimate] = []

        for option_name, style in styles:
            transportation = (
                payload.overrides.transportation_per_traveler
                if payload.overrides.transportation_per_traveler is not None
                else defaults["transportation"][style]
            ) * payload.travelers

            accommodation = (
                payload.overrides.accommodation_per_night
                if payload.overrides.accommodation_per_night is not None
                else defaults["accommodation"][style]
            ) * nights

            food = (
                payload.overrides.food_per_traveler_per_day
                if payload.overrides.food_per_traveler_per_day is not None
                else defaults["food"][style]
            ) * payload.travelers * payload.duration_days

            activities = (
                payload.overrides.activities_per_traveler_per_day
                if payload.overrides.activities_per_traveler_per_day is not None
                else defaults["activities"][style]
            ) * payload.travelers * payload.duration_days

            subtotal = transportation + accommodation + food + activities
            contingency = subtotal * Decimal("0.10")
            total = subtotal + contingency
            remaining = payload.total_budget - total

            alternatives = []
            if remaining < 0:
                alternatives = [
                    "Shorten the trip or reduce the number of nights.",
                    "Use lower-cost transportation and accommodation.",
                    "Limit paid activities and choose free local experiences.",
                ]

            breakdown = BudgetBreakdown(
                transportation=self._money(transportation),
                accommodation=self._money(accommodation),
                food=self._money(food),
                activities=self._money(activities),
                contingency=self._money(contingency),
                total_estimated=self._money(total),
            )
            options.append(TravelOptionEstimate(
                option=option_name,
                breakdown=breakdown,
                remaining_or_overrun=self._money(remaining),
                is_over_budget=remaining < 0,
                alternatives=alternatives,
            ))

        affordable = [option for option in options if not option.is_over_budget]
        recommended = affordable[0].option if affordable else None
        any_overrun = any(option.is_over_budget for option in options)
        return TravelBudgetResult(
            currency=payload.currency,
            total_budget=self._money(payload.total_budget),
            duration_days=payload.duration_days,
            travelers=payload.travelers,
            options=options,
            recommended_option=recommended,
            budget_overrun=any_overrun,
        )
