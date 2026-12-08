from app.core.config import Settings
from app.domain.agents.accommodation import AccommodationAgent
from app.domain.agents.itinerary import ItineraryAgent
from app.domain.agents.schemas import CombinedTravelPlanRequest


def test_itinerary_agent_generates_daywise_realistic_plan() -> None:
    request = CombinedTravelPlanRequest(
        destination="Rome",
        duration_days=3,
        travelers=2,
        budget=1200,
        currency="EUR",
        interests=["history", "food"],
        pace="relaxed",
    )
    plan = ItineraryAgent().run(request)
    assert plan.destination == "Rome"
    assert plan.duration_days == 3
    assert len(plan.days) == 3
    assert all(day.breaks_and_meals for day in plan.days)
    assert all(day.location_order == ["Rome"] for day in plan.days)
    assert plan.assumptions


def test_accommodation_agent_does_not_claim_availability() -> None:
    settings = Settings(
        external_provider_mode="mock",
        jwt_access_secret="test-access-secret-that-is-at-least-32-characters",
        jwt_refresh_secret="test-refresh-secret-that-is-at-least-32-characters",
    )
    request = CombinedTravelPlanRequest(
        destination="Rome",
        duration_days=3,
        travelers=2,
        budget=300,
        currency="EUR",
        accommodation_preference="hotel",
    )
    plan = AccommodationAgent(settings).run(request)
    assert plan.status == "mock"
    assert plan.options == []
    assert "not confirmed" in plan.disclaimer
