from app.core.config import Settings
from app.domain.external.factory import create_tool_registry
from app.domain.external.schemas import ToolRequest
from app.domain.agents.schemas import AccommodationOption, AccommodationPlan, CombinedTravelPlanRequest


class AccommodationAgent:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def run(self, payload: CombinedTravelPlanRequest) -> AccommodationPlan:
        registry = create_tool_registry(self.settings)
        result = registry.invoke(
            "accommodation_search",
            ToolRequest(
                query=payload.destination,
                parameters={
                    "location": payload.destination,
                    "budget": str(payload.budget) if payload.budget else None,
                    "currency": payload.currency,
                    "preference": payload.accommodation_preference,
                },
            ),
        )

        options = []
        for item in result.data.get("accommodations", []):
            price = item.get("price")
            currency = item.get("currency")
            if payload.budget is not None and price is not None and currency:
                try:
                    if str(currency).upper() == payload.currency.upper() and float(price) > float(payload.budget):
                        continue
                except (TypeError, ValueError):
                    pass
            options.append(AccommodationOption(
                name=str(item.get("name", "Unnamed accommodation")),
                location=payload.destination,
                category=item.get("category"),
                price=price,
                currency=currency,
                estimated=result.status != "live",
                booking_available=False,
                availability_status=result.status if result.status in ("live", "unavailable", "not_configured") else "estimated",
                source_url=item.get("url"),
                details=["Price and availability require direct provider confirmation."],
            ))

        status = result.status
        if status == "live" and not options:
            status = "partial"
        elif status == "mock":
            status = "mock"
        return AccommodationPlan(
            destination=payload.destination,
            status=status,
            options=options,
        )
