from fastapi import APIRouter, Depends, HTTPException
from fastapi import status

from app.core.config import get_settings
from app.domain.auth.dependencies import get_current_user
from app.domain.auth.models import User
from app.domain.planning.provider import create_llm_provider
from app.domain.planning.schemas import (
    PlanningDraftRequest,
    TravelPlanningDraft,
    TravelUnderstanding,
    TravelUnderstandingRequest,
)
from app.domain.planning.service import PlanningService

router = APIRouter(prefix="/planning", tags=["planning"])


def get_planning_service() -> PlanningService:
    settings = get_settings()
    try:
        provider = create_llm_provider(settings)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    return PlanningService(provider)


@router.get("/providers/status")
def provider_status(
    current_user: User = Depends(get_current_user),
) -> dict:
    settings = get_settings()
    provider = settings.llm_provider.strip().lower() or "mock"
    return {
        "provider": provider,
        "model": settings.llm_model,
        "status": "mock" if provider == "mock" else ("configured" if settings.llm_api_key else "not_configured"),
    }


@router.post("/understand", response_model=TravelUnderstanding)
def understand_request(
    payload: TravelUnderstandingRequest,
    service: PlanningService = Depends(get_planning_service),
    current_user: User = Depends(get_current_user),
) -> TravelUnderstanding:
    try:
        return service.understand(payload)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except RuntimeError as exc:
        message = str(exc)
        code = status.HTTP_502_BAD_GATEWAY
        if "not configured" in message.lower():
            code = status.HTTP_503_SERVICE_UNAVAILABLE
        raise HTTPException(status_code=code, detail=message)


@router.post("/draft", response_model=TravelPlanningDraft)
def generate_draft(
    payload: PlanningDraftRequest,
    service: PlanningService = Depends(get_planning_service),
    current_user: User = Depends(get_current_user),
) -> TravelPlanningDraft:
    try:
        return service.draft(payload)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except RuntimeError as exc:
        message = str(exc)
        code = status.HTTP_502_BAD_GATEWAY
        if "not configured" in message.lower():
            code = status.HTTP_503_SERVICE_UNAVAILABLE
        raise HTTPException(status_code=code, detail=message)
