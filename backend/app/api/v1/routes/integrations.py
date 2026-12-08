from fastapi import APIRouter, Depends

from app.core.config import get_settings
from app.domain.auth.dependencies import get_current_user
from app.domain.auth.models import User
from app.domain.external.factory import create_tool_registry
from app.domain.external.schemas import ToolRequest, ToolResult

router = APIRouter(prefix="/tools", tags=["external-tools"])


def get_registry():
    return create_tool_registry(get_settings())


@router.get("/status")
def tools_status(
    current_user: User = Depends(get_current_user),
) -> dict:
    settings = get_settings()
    registry = get_registry()
    return {
        "provider_mode": settings.external_provider_mode,
        "registered_tools": registry.names(),
        "live_results_allowed": settings.external_provider_mode.strip().lower() == "live",
    }


@router.post("/destination/search", response_model=ToolResult)
def destination_search(
    payload: ToolRequest,
    current_user: User = Depends(get_current_user),
) -> ToolResult:
    return get_registry().invoke("destination_search", payload)


@router.post("/maps/search", response_model=ToolResult)
def maps_search(
    payload: ToolRequest,
    current_user: User = Depends(get_current_user),
) -> ToolResult:
    return get_registry().invoke("maps_places", payload)


@router.post("/weather/search", response_model=ToolResult)
def weather_search(
    payload: ToolRequest,
    current_user: User = Depends(get_current_user),
) -> ToolResult:
    return get_registry().invoke("weather", payload)


@router.post("/accommodation/search", response_model=ToolResult)
def accommodation_search(
    payload: ToolRequest,
    current_user: User = Depends(get_current_user),
) -> ToolResult:
    return get_registry().invoke("accommodation_search", payload)
