from fastapi import APIRouter, Depends

from app.core.config import get_settings
from app.domain.agents.accommodation import AccommodationAgent
from app.domain.agents.combined import build_combined_plan
from app.domain.agents.itinerary import ItineraryAgent
from app.domain.agents.schemas import (
    AccommodationPlan,
    CombinedTravelPlanRequest,
    ItineraryPlan,
)
from app.domain.auth.dependencies import get_current_user
from app.domain.auth.models import User

router = APIRouter(prefix="/agents", tags=["agents"])


@router.post("/itinerary", response_model=ItineraryPlan)
def generate_itinerary(
    payload: CombinedTravelPlanRequest,
    current_user: User = Depends(get_current_user),
) -> ItineraryPlan:
    return ItineraryAgent().run(payload)


@router.post("/accommodation", response_model=AccommodationPlan)
def search_accommodation(
    payload: CombinedTravelPlanRequest,
    current_user: User = Depends(get_current_user),
) -> AccommodationPlan:
    return AccommodationAgent(get_settings()).run(payload)


@router.post("/plan")
def generate_combined_plan(
    payload: CombinedTravelPlanRequest,
    current_user: User = Depends(get_current_user),
) -> dict:
    return build_combined_plan(payload, get_settings())
