from fastapi import APIRouter, Depends

from app.domain.auth.dependencies import get_current_user
from app.domain.auth.models import User
from app.domain.budget.agent import TravelBudgetAgent
from app.domain.budget.schemas import TravelBudgetRequest, TravelBudgetResult

router = APIRouter(prefix="/budget", tags=["travel-budget"])


@router.post("/estimate", response_model=TravelBudgetResult)
def estimate_budget(
    payload: TravelBudgetRequest,
    current_user: User = Depends(get_current_user),
) -> TravelBudgetResult:
    return TravelBudgetAgent().estimate(payload)
