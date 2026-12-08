from fastapi import APIRouter, Depends

from app.core.config import get_settings
from app.domain.agents.schemas import CombinedTravelPlanRequest
from app.domain.auth.dependencies import get_current_user
from app.domain.auth.models import User
from app.domain.orchestration.schemas import TravelPlanState
from app.domain.orchestration.workflow import TravelCoordinator

router = APIRouter(prefix="/planning", tags=["orchestration"])


@router.post("/coordinate", response_model=TravelPlanState)
def coordinate_travel_plan(
    payload: CombinedTravelPlanRequest,
    current_user: User = Depends(get_current_user),
) -> TravelPlanState:
    return TravelCoordinator(get_settings()).run(payload)
