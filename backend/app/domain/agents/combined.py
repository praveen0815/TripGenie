from app.core.config import Settings
from app.domain.agents.accommodation import AccommodationAgent
from app.domain.agents.itinerary import ItineraryAgent
from app.domain.agents.schemas import CombinedTravelPlanRequest


def build_combined_plan(payload: CombinedTravelPlanRequest, settings: Settings) -> dict:
    itinerary = ItineraryAgent().run(payload)
    accommodation = AccommodationAgent(settings).run(payload)
    return {
        "destination": payload.destination,
        "duration_days": payload.duration_days,
        "travelers": payload.travelers,
        "itinerary": itinerary.model_dump(mode="json"),
        "accommodation": accommodation.model_dump(mode="json"),
        "data_notice": "Itinerary and accommodation estimates are planning drafts. Live availability and booking status are never inferred.",
    }
